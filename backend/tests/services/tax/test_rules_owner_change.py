"""Tax D3: the admin Tax rules page reads the real rule table; the Owner changes a rule.

Every admin role can read the page; only the Owner can change a rule. A change needs a
reason, is audited, makes a new version (auto-approved: an Owner's change, as in Rules &
settings) that applies to sales from the chosen date, and retires the old version the day
before. The case suite must still pass (Docs/orchestration/2026-12-14-tax-engine-review.md).
"""
from datetime import date
from decimal import Decimal as D

import pytest
from sqlalchemy import select

from app.models.admin import AdminAuditLog, AdminUser
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.services.admin import tax_admin
from app.services.admin.audit import verify_chain
from app.services.tax.classes import TaxClass
from app.services.tax.rules import rule_for
from app.services.tax.rules_admin import OWNER_CHANGE_NOTE, TaxRulesAdminImpl
from tests.services.tax.test_tax_rules import seeded  # noqa: F401

ROLES = ('owner', 'ops', 'support', 'reviewer')
EQUITY = {'tax_class': 'equity_oriented', 'bought_from': None, 'bought_before': None}


@pytest.fixture
def admins(seeded, monkeypatch):
    monkeypatch.setattr(tax_admin, '_adapter', TaxRulesAdminImpl())
    rows = {role: AdminUser(name='Invented ' + role, email=role + '@example.test', role=role, status='active')
            for role in ROLES}
    seeded.add_all(rows.values())
    seeded.commit()
    return rows


def change(db, actor, changes, *, effective_from=date(2027, 1, 1), reason='Budget 2027 rate change', base=('2026-27', 1)):
    return tax_admin.change(db, actor, *base, changes, effective_from=effective_from, reason=reason)


@pytest.mark.parametrize('role', ROLES)
def test_every_admin_role_reads_the_real_rules_but_only_the_owner_can_change(seeded, admins, role):
    page = tax_admin.page(seeded, admins[role])
    assert page['can_edit'] is (role == 'owner')
    [version] = page['versions']
    assert (version['version_label'], version['status'], version['effective_from']) == ('v2026.1', 'active', date(2026, 4, 1))
    assert version['changed_by_owner'] is False and version['approval_note'].startswith('approved by the CA')
    equity = next(r for r in version['rows'] if r['tax_class'] == 'equity_oriented')
    assert (equity['label'], equity['stcg_rate'], equity['ltcg_rate'], equity['exemption_amount']) == (
        'Equity-oriented', '0.200000', '0.125000', '125000.00')
    assert [r['label'] for r in version['rows'] if r['tax_class'] == 'specified'] == [
        'Specified mutual fund (bought before 2023-04-01)', 'Specified mutual fund (bought from 2023-04-01)']
    assert page['earliest_effective_from'] == date(2026, 4, 2)
    assert 'ltcg_rate' in page['editable_fields'] and 'slab_choices' not in page['editable_fields']


def test_owner_change_is_a_new_active_version_from_its_date_and_is_audited(seeded, admins):
    owner = admins['owner']
    result = change(seeded, owner, [{**EQUITY, 'values': {'ltcg_rate': '0.15'}}])
    assert result == {'tax_year': '2026-27', 'version_no': 2, 'version_label': 'v2026.2'}
    assert rule_for(seeded, TaxClass.EQUITY_ORIENTED, date(2026, 12, 31)).ltcg_rate == D('0.125')
    new = rule_for(seeded, TaxClass.EQUITY_ORIENTED, date(2027, 1, 2))
    assert (new.version, new.ltcg_rate, new.stcg_rate) == ('v2026.2', D('0.15'), D('0.20'))
    old = seeded.scalars(select(TaxRuleRow).where(TaxRuleRow.version_no == 1)).all()
    assert all(r.status == TaxRuleStatus.RETIRED and r.effective_to == date(2026, 12, 31) for r in old)
    rows = seeded.scalars(select(TaxRuleRow).where(TaxRuleRow.version_no == 2)).all()
    assert len(rows) == 8 and all(r.status == TaxRuleStatus.ACTIVE for r in rows)
    assert all(r.drafted_by == r.approved_by == r.activated_by == owner.id for r in rows)
    assert {r.approval_note for r in rows} == {OWNER_CHANGE_NOTE}
    [entry] = seeded.scalars(select(AdminAuditLog)).all()
    assert (entry.action, entry.target, entry.reason) == ('tax_rules.change', '2026-27/2', 'Budget 2027 rate change')
    assert entry.before['rows'] == [{'label': 'Equity-oriented', 'ltcg_rate': '0.125000'}]
    assert entry.after['rows'] == [{'label': 'Equity-oriented', 'ltcg_rate': '0.15'}]
    assert (entry.before['version'], entry.after['version'], entry.after['effective_from']) == ('v2026.1', 'v2026.2', '2027-01-01')
    assert verify_chain(seeded).ok
    page = tax_admin.page(seeded, admins['support'])
    assert [(v['version_label'], v['status'], v['changed_by_owner']) for v in page['versions']] == [
        ('v2026.2', 'active', True), ('v2026.1', 'retired', False)]
    assert page['versions'][0]['change_reason'] == 'Budget 2027 rate change'
    assert page['versions'][0]['activated_by_name'] == 'Invented owner'
    assert page['versions'][1]['effective_to'] == date(2026, 12, 31)
    assert page['earliest_effective_from'] == date(2027, 1, 2)


def test_change_in_next_tax_year_files_under_that_year(seeded, admins):
    result = change(seeded, admins['owner'], [{**EQUITY, 'values': {'stt_rate': '0.00002'}}], effective_from=date(2027, 4, 1))
    assert result == {'tax_year': '2027-28', 'version_no': 1, 'version_label': 'v2027.1'}


@pytest.mark.parametrize('role', ('ops', 'support', 'reviewer'))
def test_other_roles_cannot_change(seeded, admins, role):
    with pytest.raises(tax_admin.TaxAdminError) as error:
        change(seeded, admins[role], [{**EQUITY, 'values': {'ltcg_rate': '0.15'}}])
    assert error.value.status_code == 403
    assert seeded.query(TaxRuleRow).count() == 8 and seeded.query(AdminAuditLog).count() == 0


@pytest.mark.parametrize('changes, kwargs, status, detail', [
    ([{**EQUITY, 'values': {'ltcg_rate': '0.15'}}], {'reason': '   '}, 422, 'reason_required'),
    ([{**EQUITY, 'values': {'ltcg_rate': '0.125'}}], {}, 422, 'no_change'),
    ([], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {'slab_choices': {'new': ['0']}}}], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {'tax_class': 'gold'}}], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {'ltcg_rate': 0.15}}], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {'ltcg_rate': '1.5'}}], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {'ltcg_rate': 'NaN'}}], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {}}], {}, 422, 'invalid_change'),
    ([{'tax_class': 'gold', 'bought_from': date(2020, 1, 1), 'bought_before': None, 'values': {'ltcg_rate': '0.1'}}], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {'ltcg_rate': '0.15'}}, {**EQUITY, 'values': {'stcg_rate': '0.25'}}], {}, 422, 'invalid_change'),
    ([{**EQUITY, 'values': {'ltcg_rate': '0.15'}}], {'effective_from': date(2026, 4, 1)}, 422, 'invalid_effective_from'),
    ([{**EQUITY, 'values': {'ltcg_rate': '0.15'}}], {'base': ('2026-27', 9)}, 404, 'not_found'),
    # Changing the equity holding period breaks the CA's boundary cases (L3, L4): refused.
    ([{**EQUITY, 'values': {'long_term_after_months': 24}}], {}, 422, 'case_suite_fails'),
])
def test_bad_changes_are_refused_with_nothing_written(seeded, admins, changes, kwargs, status, detail):
    with pytest.raises(tax_admin.TaxAdminError) as error:
        change(seeded, admins['owner'], changes, **kwargs)
    assert (error.value.status_code, error.value.detail) == (status, detail)
    assert seeded.query(TaxRuleRow).count() == 8 and seeded.query(AdminAuditLog).count() == 0
    assert {r.status for r in seeded.scalars(select(TaxRuleRow))} == {TaxRuleStatus.ACTIVE}


def test_a_change_must_start_from_the_active_version(seeded, admins):
    change(seeded, admins['owner'], [{**EQUITY, 'values': {'ltcg_rate': '0.15'}}])
    with pytest.raises(tax_admin.TaxAdminError) as error:
        change(seeded, admins['owner'], [{**EQUITY, 'values': {'stcg_rate': '0.25'}}],
               effective_from=date(2027, 2, 1), base=('2026-27', 1))
    assert (error.value.status_code, error.value.detail) == (409, 'stale_version')
    second = change(seeded, admins['owner'], [{**EQUITY, 'values': {'stcg_rate': '0.25'}}],
                    effective_from=date(2027, 2, 1), base=('2026-27', 2))
    assert second['version_label'] == 'v2026.3'
    assert rule_for(seeded, TaxClass.EQUITY_ORIENTED, date(2027, 2, 1)).ltcg_rate == D('0.15'), 'carries the earlier change'


def test_purchase_window_rows_and_nullable_values(seeded, admins):
    old_debt = {'tax_class': 'specified', 'bought_from': None, 'bought_before': date(2023, 4, 1)}
    change(seeded, admins['owner'], [{**old_debt, 'values': {'ltcg_section': '198', 'elss_lock_in_years': None}}])
    row = rule_for(seeded, TaxClass.SPECIFIED, date(2027, 1, 2), bought_on=date(2022, 1, 1))
    assert (row.version, row.ltcg_section, row.ltcg_rate) == ('v2026.2', '198', D('0.125'))


def test_a_changed_rate_changes_the_report_and_drops_the_ca_label(tax_book, rahul_x1, monkeypatch):
    from app.services.tax.report import tax_report
    monkeypatch.setattr(tax_admin, '_adapter', TaxRulesAdminImpl())
    owner = AdminUser(name='Invented owner', email='owner@example.test', role='owner', status='active')
    tax_book.db.add(owner)
    tax_book.db.commit()

    def report():
        return tax_report(tax_book.db, member_ids=[rahul_x1.id], tax_year='2026-27', today=date(2026, 11, 25))
    before = report()
    assert (before.estimated_tax, before.rules_ca_reviewed) == (D('16780.40'), True)
    # Applies to sales from 1 Sep 2026: only the 18 Sep short-term sale (gain 42,300) uses it.
    change(tax_book.db, owner, [{**EQUITY, 'values': {'stcg_rate': '0.25'}}], effective_from=date(2026, 9, 1))
    after = report()
    assert after.estimated_tax == D('18980.00')
    assert (after.rule_version, after.rules_ca_reviewed) == ('v2026.1, v2026.2', False)


def test_route_handlers_page_and_owner_change(seeded, admins):
    # Handlers called directly: this in-memory SQLite session cannot cross TestClient's threads.
    from fastapi import HTTPException
    from fastapi.encoders import jsonable_encoder
    from pydantic import ValidationError
    from app.api.admin import tax_rules
    from app.main import app
    paths = app.openapi()['paths']
    assert 'get' in paths['/admin/api/tax-rules/page']
    assert 'post' in paths['/admin/api/tax-rules/{tax_year}/{version_no}/change']
    body = {'changes': [{**EQUITY, 'values': {'ltcg_rate': '0.15'}}], 'effective_from': '2027-01-01',
            'reason': 'Budget 2027 rate change'}
    page = jsonable_encoder(tax_rules.page(admins['support'], seeded))
    assert page['can_edit'] is False and page['versions'][0]['rows'][0]['stcg_rate'] == '0.200000'
    # Even past the route's own permission check, the service guard refuses a non-Owner.
    with pytest.raises(HTTPException) as refused:
        tax_rules.change('2026-27', 1, tax_rules.Change(**body), admins['support'], seeded)
    assert (refused.value.status_code, refused.value.detail) == (403, 'permission_denied')
    for bad in ({**body, 'reason': ''}, {**body, 'reason': '  '}, {**body, 'changes': []},
                {**body, 'changes': [{**EQUITY, 'values': {'ltcg_rate': '0.15'}, 'extra': 1}]}):
        with pytest.raises(ValidationError):
            tax_rules.Change(**bad)
    made = tax_rules.change('2026-27', 1, tax_rules.Change(**body), admins['owner'], seeded)
    assert made['version_label'] == 'v2026.2'
    assert tax_rules.page(admins['owner'], seeded)['can_edit'] is True
