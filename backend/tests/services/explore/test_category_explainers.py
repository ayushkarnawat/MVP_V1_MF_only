import logging
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from sqlalchemy import event, select

from app.models.admin import AdminAuditLog, AdminUser
from app.models.admin_modules import ContentVersion
from app.models.reference import ExploreFundMetrics, Scheme
from app.services.admin import content
from app.services.explore import category_explainers as explainers, lists
from app.services.explore.category_groups import CATEGORY_GROUPS

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
USER = UUID(int=900)
CORE = set('large-cap large-and-mid-cap mid-cap small-cap multi-cap flexi-cap dividend-yield value contra focused sectoral-thematic elss overnight liquid ultra-short-duration low-duration money-market short-duration medium-duration medium-to-long-duration long-duration dynamic-bond corporate-bond credit-risk banking-and-psu gilt gilt-10-year-constant-duration floater conservative-hybrid balanced-hybrid aggressive-hybrid balanced-advantage multi-asset-allocation arbitrage equity-savings retirement childrens'.split())
EXTRAS = {'index-funds', 'other-etfs', 'gold-etf', 'fof-domestic', 'fof-overseas'}


def test_all_37_present_and_nonempty():
    entries = explainers.seed_entries()
    assert len(entries) == len({e['key'] for e in entries}) == 42
    assert {e['key'] for e in entries if e['core']} == CORE
    assert {e['key'] for e in entries if not e['core']} <= EXTRAS
    for entry in entries:
        assert re.fullmatch(r'[a-z0-9-]+', entry['key'])
        assert entry['group'] in {g.name for g in CATEGORY_GROUPS}
        assert isinstance(entry['version'], int) and entry['version'] >= 1
        date.fromisoformat(entry['reviewed_on'])
        for key in ('key', 'title', 'invests', 'drivers', 'risks', 'horizon', 'costs', 'body'):
            assert isinstance(entry[key], str) and entry[key].strip()
        assert explainers.Explainer.model_validate(entry)


def test_no_banned_words():
    for entry in explainers.seed_entries():
        for value in entry.values():
            if isinstance(value, str):
                assert not re.search(r'\b(best|recommended|invest now|guaranteed)\b', value, re.I)


def test_slug_resolves_for_every_group_category():
    resolved = [explainers.explainer_slug(None, name) for group in CATEGORY_GROUPS
                if group.key in {"equity", "hybrid", "debt"} for name in group.categories]
    assert len(resolved) == len(set(resolved)) == 37
    assert set(resolved) == CORE


@pytest.mark.parametrize('key,raw,expected', [
    ('flexi_cap', 'Flexi Cap', 'flexi-cap'),
    (None, 'Equity Scheme - Large Cap Fund', 'large-cap'),
    (None, 'Equity Scheme - ELSS', 'elss'),
    (None, 'Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage', 'balanced-advantage'),
    (None, "Solution Oriented Scheme - Children's Fund", 'childrens'),
    (None, 'Debt Scheme - Banking and PSU Fund', 'banking-and-psu'),
    (None, 'Debt Scheme - Gilt Fund with 10 year Constant Duration', 'gilt-10-year-constant-duration'),
    (None, 'Other Scheme - Index Funds', 'index-funds'),
    (None, 'Other Scheme - Gold ETF', 'gold-etf'),
    (None, 'Other Scheme - FoF Domestic', 'fof-domestic'),
    (None, 'Other Scheme - FoF Overseas', 'fof-overseas'),
    (None, 'Silver ETFs', None), (None, 'Unknown Category', None),
    (None, "Children's Fund - Childrens' Fund", 'childrens'),
    (None, 'Exchange Traded Funds (ETFs) - Gold ETF', 'gold-etf'),
    (None, 'Exchange Traded Funds (ETFs) - Silver ETF', None),
    (None, 'Exchange Traded Funds (ETFs) - Debt ETF', 'other-etfs'),
    (None, 'Fund of Funds Scheme (Domestic) - Fund of Funds Scheme (Domestic)', 'fof-domestic'),
    (None, 'Overseas Fund of Funds - Fund of Funds investing overseas', 'fof-overseas'),
    (None, 'Large Cap Surprise', None), (None, None, None),
])
def test_slug_aliases(key, raw, expected):
    assert explainers.explainer_slug(key, raw) == expected


@pytest.fixture
def owner(db_session):
    row = AdminUser(name='Owner', email='owner@example.test', role='owner', status='active')
    db_session.add(row)
    db_session.flush()
    return row


def edited(db, owner, *, effective=None, invalid=False):
    body = dict(explainers.seed_entries()[0], body='Edited explanation', version=999)
    if invalid:
        del body['risks']
    row = content.draft(db, owner, kind='tutorial', key='explore_category:large-cap', body=body,
                        effective_from=effective or NOW.date(), reason='Edit explainer')
    content.publish(db, owner, row.id, reason='Publish edit')
    return row


def test_seed_creates_published_rows_once(db_session, owner):
    keys = explainers.seed_category_explainers(db_session, now=NOW)
    assert len(keys) == 42
    assert explainers.seed_category_explainers(db_session, now=NOW) == []
    rows = db_session.scalars(select(ContentVersion)).all()
    assert len(rows) == 42
    entries = {f"explore_category:{e['key']}": e for e in explainers.seed_entries()}
    for row in rows:
        assert row.kind == 'tutorial' and row.version == 1 and row.status == 'published'
        assert row.approved_by == row.created_by == owner.id and not row.needs_legal_ok
        assert row.body == entries[row.key]
        assert row.effective_from == NOW.date()
        assert row.published_at.replace(tzinfo=timezone.utc) == NOW
    audits = db_session.scalars(select(AdminAuditLog).where(AdminAuditLog.action == 'content.publish')).all()
    assert len(audits) == 42
    assert {a.target for a in audits} == {str(row.id) for row in rows}
    assert all(a.actor_id is None for a in audits)


def test_seed_never_overwrites_an_admin_edit(db_session, owner):
    explainers.seed_category_explainers(db_session, now=NOW)
    row = edited(db_session, owner)
    assert explainers.seed_category_explainers(db_session, now=NOW) == []
    assert [r.version for r in db_session.scalars(select(ContentVersion).where(ContentVersion.key == row.key).order_by(ContentVersion.version))] == [1, 2]
    assert row.body['body'] == 'Edited explanation'


def test_seed_skips_existing_draft(db_session, owner):
    row = content.draft(db_session, owner, kind='tutorial', key='explore_category:large-cap', body={}, effective_from=NOW.date(), reason='Existing draft')
    assert len(explainers.seed_category_explainers(db_session, now=NOW)) == 41
    assert row.status == 'draft' and row.body == {}


def test_seed_without_owner_creates_nothing_and_endpoint_still_serves_the_file(db_session):
    assert explainers.seed_category_explainers(db_session, now=NOW) == []
    result = explainers.explainer_for(db_session, 'large_cap', None, on=NOW.date())
    assert result == explainers.Explainer.model_validate(explainers.seed_entries()[0])


@pytest.mark.parametrize('future', [False, True])
def test_published_admin_version_wins(db_session, owner, future):
    explainers.seed_category_explainers(db_session, now=NOW)
    edited(db_session, owner, effective=NOW.date() + timedelta(days=int(future)))
    result = explainers.explainer_for(db_session, 'large_cap', None, on=NOW.date())
    assert result.version == (1 if future else 2)
    assert (result.body == 'Edited explanation') is not future


def test_invalid_admin_body_falls_back_to_the_file(db_session, owner, caplog):
    explainers.seed_category_explainers(db_session, now=NOW)
    edited(db_session, owner, invalid=True)
    with caplog.at_level(logging.WARNING):
        result = explainers.explainer_for(db_session, 'large_cap', None, on=NOW.date())
    assert result == explainers.Explainer.model_validate(explainers.seed_entries()[0])
    assert len(caplog.records) == 1
    assert 'explore_category:large-cap' in caplog.text and 'ValidationError' in caplog.text
    assert 'Edited explanation' not in caplog.text and 'risks' not in caplog.text


def test_admin_body_version_is_not_required(db_session, owner):
    row = edited(db_session, owner)
    row.body = {key: value for key, value in row.body.items() if key != 'version'}
    db_session.flush()
    result = explainers.explainer_for(db_session, 'large_cap', None, on=NOW.date())
    assert result.version == row.version and result.body == 'Edited explanation'


@pytest.mark.parametrize('field', ['key', 'title', 'invests', 'drivers', 'risks', 'horizon', 'costs', 'body'])
def test_explainer_rejects_blank_text(field):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        explainers.Explainer.model_validate(dict(explainers.seed_entries()[0], **{field: '   '}))


def add(db, number, **changes):
    values = dict(scheme_id=UUID(int=number), name=f'Example Fund {number}',
                  amc_name='Example Mutual Fund', category_key='flexi_cap', category_raw='Flexi Cap',
                  plan_type='direct', option_kind='growth', is_live=True, eligibility='ok',
                  nav=Decimal('10'), nav_date=NOW.date(), source_nav_date=NOW.date(),
                  first_nav_date=date(2020, 1, 1), history_days=2500,
                  ret_1y=Decimal('8'), ret_3y=Decimal('12'), ret_5y=Decimal('10'),
                  aum=Decimal('100'), ter=Decimal('0.5'), sharpe_3y=Decimal('1'),
                  cat_rank=number, cat_size=10, score=Decimal('75'), peer_flag='none',
                  computed_at=NOW, formula_version='synthetic-v1')
    values.update(changes)
    db.add(Scheme(id=values['scheme_id'], name=values['name'], amc_name=values['amc_name'], sebi_category=values['category_raw'] or 'Unknown'))
    db.flush()
    db.add(ExploreFundMetrics(**values))
    db.flush()


def test_endpoint_includes_explainer(db_session):
    add(db_session, 1)
    add(db_session, 2, category_key='unknown_cat', category_raw='Unknown Category')
    result = lists.category_funds(db_session, USER, 'flexi_cap', now=NOW)
    assert result.explainer.key == 'flexi-cap' and result.total == 1
    unknown = lists.category_funds(db_session, USER, 'unknown_cat', now=NOW)
    assert unknown.explainer is None and unknown.total == 1


def test_explainer_added_after_the_cache(db_session, owner):
    add(db_session, 1, category_key='large_cap', category_raw='Large Cap')
    explainers.seed_category_explainers(db_session, now=NOW)
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    engine = db_session.get_bind()
    event.listen(engine, 'before_cursor_execute', record)
    try:
        first = lists.category_funds(db_session, USER, 'large_cap', now=NOW)
        edited(db_session, owner)
        second = lists.category_funds(db_session, USER, 'large_cap', now=NOW)
        assert first.explainer.version == 1 and second.explainer.version == 2
        assert second.explainer.body == 'Edited explanation'
        assert sum(s.startswith('SELECT explore_fund_metrics.scheme_id') for s in statements) == 1
    finally:
        event.remove(engine, 'before_cursor_execute', record)
def test_life_cycle_funds_have_their_own_group():
    from app.services.explore.category_groups import group_for
    assert group_for("Life Cycle Funds - Life Cycle Fund with Maturity of 20 Years") == "life_cycle"
    keys = [group.key for group in CATEGORY_GROUPS]
    assert keys[keys.index("hybrid") + 1] == "life_cycle"

