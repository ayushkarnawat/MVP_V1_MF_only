from datetime import date, timedelta
from decimal import Decimal as D
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.admin import AdminAuditLog, AdminUser
from app.models.reference import Scheme
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.services.admin import reference, tax_admin
from app.services.admin.audit import verify_chain
from app.services.tax.classes import TaxClass, tax_class_for
from app.services.tax.rules import rule_for
from tests.services.tax.test_tax_rules import seeded  # noqa: F401
from app.services.tax.rules_admin import (
    CaseSuiteFails, OwnDraft, TaxClassAdminImpl, TaxRulesAdminImpl, VersionLocked, register,
)


@pytest.fixture
def actors(seeded):
    rows = [AdminUser(name='Invented ' + role, email=role + '@example.test', role=role, status='active')
            for role in ('ops', 'reviewer', 'owner')]
    seeded.add_all(rows)
    seeded.commit()
    return rows


def seed_rows(db):
    fields = ('tax_class', 'bought_from', 'bought_before', 'long_term_after_months',
              'stcg_rate', 'ltcg_rate', 'exemption_amount', 'grandfather_date',
              'surcharge_cap', 'cess', 'stt_rate', 'stamp_duty_rate', 'elss_lock_in_years',
              'stcg_section', 'ltcg_section', 'slab_choices', 'surcharge_bands')
    return [{key: getattr(row, key) for key in fields}
            for row in db.scalars(select(TaxRuleRow).where(TaxRuleRow.version_no == 1))]


def draft(db, actor, rows=None):
    return TaxRulesAdminImpl().draft(db, actor, '2026-27', rows or seed_rows(db),
                                    effective_from=date(2027, 1, 1), reason='CA review')


def test_startup_registers_real_tax_adapters(seeded, actors, monkeypatch):
    from app import main
    from contextlib import nullcontext
    monkeypatch.setattr(tax_admin, '_adapter', None)
    monkeypatch.setattr(reference, '_tax_class_admin', None)
    monkeypatch.setattr(main, 'SessionLocal', lambda: nullcontext(seeded))
    main._initialize_admin_registry()
    assert tax_admin.versions(seeded, actors[2], '2026-27')[0]['version_no'] == 1
    assert reference.rows(seeded, actors[2], 'tax_class_overrides') == []


def test_draft_approve_activate(seeded, actors):
    ops, reviewer, owner = actors
    impl = TaxRulesAdminImpl()
    v = draft(seeded, ops)
    assert v == 2 and impl.drafted_by(seeded, '2026-27', v) == ops.id
    results = impl.case_suite(seeded, '2026-27', v)
    assert sum(r.passed is True for r in results) == 24
    assert [r.passed for r in results if r.id.startswith('X')] == [None, None, None]
    impl.approve(seeded, reviewer, '2026-27', v, reason='CA checked')
    impl.activate(seeded, owner, '2026-27', v, reason='Publish')
    assert [rule_for(seeded, TaxClass.EQUITY_ORIENTED, d).version
            for d in (date(2026, 12, 31), date(2027, 1, 2))] == ['v2026.1', 'v2026.2']
    old = seeded.scalars(select(TaxRuleRow).where(TaxRuleRow.version_no == 1)).all()
    assert all(r.status == TaxRuleStatus.RETIRED and r.effective_to == date(2026, 12, 31) for r in old)
    assert [(v['version_no'], v['status']) for v in impl.versions(seeded, '2026-27')] == [(2, 'active'), (1, 'retired')]
    assert [a.action for a in seeded.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id))] == [
        'tax_rules.draft', 'tax_rules.approve', 'tax_rules.activate']
    assert verify_chain(seeded).ok


def test_drafter_cannot_approve_own_draft(seeded, actors):
    reviewer = actors[1]
    # Reviewer does not have draft permission; a prior drafter can later change roles.
    reviewer.role = 'ops'
    seeded.commit()
    v = draft(seeded, reviewer)
    reviewer.role = 'reviewer'
    seeded.commit()
    with pytest.raises(OwnDraft):
        TaxRulesAdminImpl().approve(seeded, reviewer, '2026-27', v, reason='Check')


@pytest.mark.parametrize('operation', ['send_back', 'approve', 'activate'])
@pytest.mark.parametrize('status', [TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED])
def test_active_version_is_read_only(seeded, actors, operation, status):
    for row in seeded.scalars(select(TaxRuleRow)):
        row.status = status
    seeded.commit()
    actor = actors[2] if operation == 'activate' else actors[1]
    with pytest.raises(VersionLocked):
        getattr(TaxRulesAdminImpl(), operation)(seeded, actor, '2026-27', 1,
            **({'note': 'Correction'} if operation == 'send_back' else {'reason': 'Correction'}))


def test_case_suite_blocks_changed_rules_and_send_back_reopens(seeded, actors):
    impl = TaxRulesAdminImpl()
    rows = seed_rows(seeded)
    next(r for r in rows if r['tax_class'] == 'equity_oriented')['long_term_after_months'] = 24
    v = draft(seeded, actors[0], rows)
    with pytest.raises(CaseSuiteFails):
        impl.approve(seeded, actors[1], '2026-27', v, reason='Review')
    good = draft(seeded, actors[0])
    impl.approve(seeded, actors[1], '2026-27', good, reason='Review')
    impl.send_back(seeded, actors[1], '2026-27', good, note='Recheck the dates')
    with pytest.raises(tax_admin.TaxAdminError, match='not_approved'):
        impl.activate(seeded, actors[2], '2026-27', good, reason='Publish')
    row = seeded.scalar(select(TaxRuleRow).where(TaxRuleRow.version_no == good))
    assert row.status == TaxRuleStatus.DRAFT and row.approved_by is None
    assert row.send_back_note == 'Recheck the dates'


def test_diff_includes_same_fields_and_purchase_variants(seeded, actors):
    rows = seed_rows(seeded)
    next(r for r in rows if r['tax_class'] == 'equity_oriented')['stcg_rate'] = D('.25')
    v = draft(seeded, actors[0], rows)
    diff = TaxRulesAdminImpl().diff(seeded, '2026-27', 1, v)
    changed = [r for r in diff if r.field == 'stcg_rate' and not r.same]
    assert [(D(r.old), D(r.new)) for r in changed] == [(D('.20'), D('.25'))]
    assert any(r.same for r in diff)
    assert len({r.label for r in diff if r.field == 'long_term_after_months'}) == 8


@pytest.mark.parametrize('rows', [[], [{'tax_class': 'nonsense'}], [{'tax_class': 'gold', 'ltcg_rate': 'NaN'}],
                                  [{'tax_class': 'gold', 'status': 'active'}]])
def test_invalid_draft_has_no_rows_or_audit(seeded, actors, rows):
    with pytest.raises(tax_admin.TaxAdminError) as exc:
        TaxRulesAdminImpl().draft(seeded, actors[0], '2026-27', rows,
                                 effective_from=date(2027, 1, 1), reason='Review')
    assert exc.value.status_code == 422
    assert seeded.query(TaxRuleRow).count() == 8
    assert seeded.query(AdminAuditLog).count() == 0


def test_adapter_permissions_and_registration(seeded, actors, monkeypatch):
    monkeypatch.setattr(tax_admin, '_adapter', None)
    monkeypatch.setattr(reference, '_tax_class_admin', None)
    register()
    with pytest.raises(tax_admin.TaxAdminError) as exc:
        tax_admin.draft(seeded, actors[1], '2026-27', seed_rows(seeded),
                        effective_from=date(2027, 1, 1), reason='Review')
    assert exc.value.status_code == 403
    assert tax_admin.versions(seeded, actors[0], '2026-27')[0]['version_no'] == 1
    assert reference.rows(seeded, actors[1], 'tax_class_overrides') == []


def test_override_set_clear_and_audit(seeded, actors, monkeypatch):
    monkeypatch.setattr(reference, '_tax_class_admin', TaxClassAdminImpl())
    scheme = Scheme(name='Alpha Equity', amc_name='Alpha', sebi_category='Equity Scheme - Flexi Cap Fund')
    seeded.add(scheme)
    seeded.commit()
    for value, expected in [({'tax_class': 'hybrid'}, 'hybrid'), ({'tax_class': None}, 'equity_oriented')]:
        result = reference.set_tax_class(seeded, actors[1], scheme.id, value=value,
                                        effective_from=date.today(), reason='CA classification')
        assert result['tax_class_override'] == value['tax_class']
        assert tax_class_for(scheme, date.today()) == expected
        assert len(reference.rows(seeded, actors[1], 'tax_class_overrides')) == (value['tax_class'] is not None)
    assert seeded.query(AdminAuditLog).count() == 2
    assert verify_chain(seeded).ok


@pytest.mark.parametrize('value, future', [({}, False), ({'tax_class': 'income'}, False),
    ({'tax_class': 1}, False), ({'tax_class': 'gold', 'extra': True}, False), ({'tax_class': 'gold'}, True)])
def test_override_rejects_invalid_or_future_without_mutation(seeded, actors, value, future):
    scheme = Scheme(name='Alpha', amc_name='Alpha', sebi_category='Debt', tax_class_override='hybrid')
    seeded.add(scheme)
    seeded.commit()
    with pytest.raises(reference.ReferenceError) as exc:
        TaxClassAdminImpl().set_override(seeded, actors[1], scheme.id, value=value,
            effective_from=date.today() + timedelta(days=int(future)), reason='Checked')
    assert exc.value.status_code == 422
    assert seeded.get(Scheme, scheme.id).tax_class_override == 'hybrid'


def test_override_missing_scheme(seeded, actors):
    with pytest.raises(reference.ReferenceError) as exc:
        TaxClassAdminImpl().set_override(seeded, actors[1], uuid4(), value={'tax_class': None},
                                        effective_from=date.today(), reason='Checked')
    assert exc.value.status_code == 404


def test_admin_rates_are_decimal_strings(seeded, actors):
    from fastapi.encoders import jsonable_encoder

    v = draft(seeded, actors[0])
    versions = jsonable_encoder(TaxRulesAdminImpl().versions(seeded, '2026-27'))
    equity = next(r for r in versions[0]['rows'] if r['tax_class'] == 'equity_oriented')
    assert isinstance(equity['stcg_rate'], str)
    diff = jsonable_encoder(TaxRulesAdminImpl().diff(seeded, '2026-27', 1, v))
    rate = next(r for r in diff if r['field'] == 'stcg_rate' and r['label'] == 'Equity-oriented')
    assert isinstance(rate['old'], str) and isinstance(rate['new'], str)


def test_override_route_future_is_422(seeded, actors, monkeypatch):
    from fastapi import HTTPException
    from app.api.admin.reference import OverrideRequest, tax_class

    monkeypatch.setattr(reference, '_tax_class_admin', TaxClassAdminImpl())
    body = OverrideRequest(value={'tax_class': 'gold'}, effective_from=date.today() + timedelta(days=1), reason='Check')
    with pytest.raises(HTTPException) as exc:
        tax_class(uuid4(), body, actors[1], seeded)
    assert (exc.value.status_code, exc.value.detail) == (422, 'future_effective_from')


def test_next_tax_year_runs_snapshot_cases(seeded, actors):
    impl = TaxRulesAdminImpl()
    v = impl.draft(seeded, actors[0], '2027-28', seed_rows(seeded),
                   effective_from=date(2027, 4, 1), reason='Next CA table')
    assert sum(r.passed is True for r in impl.case_suite(seeded, '2027-28', v)) == 24
    impl.approve(seeded, actors[1], '2027-28', v, reason='CA checked')
    impl.activate(seeded, actors[2], '2027-28', v, reason='Publish')
    assert rule_for(seeded, TaxClass.EQUITY_ORIENTED, date(2027, 4, 2)).version == 'v2027.1'
    old = seeded.scalars(select(TaxRuleRow).where(TaxRuleRow.tax_year == '2026-27')).all()
    assert all(r.status == TaxRuleStatus.RETIRED and r.effective_to == date(2027, 3, 31) for r in old)


@pytest.mark.parametrize('defect', ['missing_income', 'missing_fof', 'missing_variant', 'missing_choices', 'missing_band', 'float_rate'])
def test_incomplete_or_float_rules_rejected_before_draft(seeded, actors, defect):
    rows = seed_rows(seeded)
    income = next(r for r in rows if r['tax_class'] == 'income')
    if defect.startswith('missing_') and defect in ('missing_income', 'missing_fof'):
        rows = [r for r in rows if r['tax_class'] != defect.removeprefix('missing_')]
    elif defect == 'missing_variant':
        rows = [r for r in rows if not (r['tax_class'] == 'specified' and r['bought_before'])]
    elif defect == 'missing_choices':
        income['slab_choices'] = None
    elif defect == 'missing_band':
        income['surcharge_bands'] = {'above_5cr': ['0.25', '0.37']}
    else:
        rows[0]['stcg_rate'] = 0.2
    with pytest.raises(tax_admin.TaxAdminError) as exc:
        draft(seeded, actors[0], rows)
    assert exc.value.status_code == 422
    assert seeded.query(TaxRuleRow).count() == 8


def test_read_helpers_do_not_take_postgres_row_locks(seeded):
    from sqlalchemy import event
    from sqlalchemy.dialects import postgresql

    statements = []
    def record(state):
        statements.append(str(state.statement.compile(dialect=postgresql.dialect())))
    event.listen(seeded, 'do_orm_execute', record)
    impl = TaxRulesAdminImpl()
    impl.drafted_by(seeded, '2026-27', 1)
    impl.diff(seeded, '2026-27', 1, 1)
    impl.case_suite(seeded, '2026-27', 1)
    assert statements and all('FOR UPDATE' not in sql for sql in statements)
