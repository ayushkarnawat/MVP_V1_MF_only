from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete

from app.models.enums import ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.mira.skills.base import SkillContext
from app.services.mira.skills.portfolio import ChangeExplainedIn, ReturnsIn, change_explained, returns
from app.services.dashboard.xirr import calculate_dashboard_xirr
from app.services.dashboard.holdings import compute_holdings


@pytest.fixture
def family(db_session, monkeypatch):
    monkeypatch.setattr('app.services.mira.skills.portfolio.record_degraded', lambda *args: None)
    from test_status import make_user
    db = db_session
    user = make_user(db)
    members = [HouseholdMember(user_id=user.id, name=f'Invented Member {i}', created_at=datetime.now(timezone.utc)) for i in range(2)]
    scheme = Scheme(name='Invented Trial Fund', amc_name='Invented AMC', sebi_category='Equity')
    db.add_all([*members, scheme])
    db.flush()
    folios = []
    for index, member in enumerate(members):
        folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number=f'SYN-{index}', last_seen_as_of=date(2026, 12, 29))
        imported = Import(household_member_id=member.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=datetime.now(timezone.utc))
        db.add_all([folio, imported])
        db.flush()
        db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.PURCHASE,
                           date=date(2026, 12, 27), amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10')))
        folios.append((folio, imported))
    db.add_all([NavHistory(scheme_id=scheme.id, date=date(2026, 12, day), nav=Decimal(price))
                for day, price in ((27, '10'), (28, '11'), (29, '12'))])
    db.flush()
    return SkillContext(db, user, [m.id for m in members], 'Family', date(2026, 12, 29), 'en'), folios


def figures(result):
    return {figure.key: figure.value for figure in result.figures}


def test_change_adds_up(family):
    ctx, folios = family
    folio, imported = folios[0]
    ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.PURCHASE,
                           date=ctx.today, amount=Decimal('24'), units=Decimal('2'), nav=Decimal('12')))
    ctx.db.flush()
    values = figures(change_explained(ctx, ChangeExplainedIn()))
    assert values['new_money'] == Decimal('24')
    assert values['market'] == Decimal('20')
    assert values['new_money'] + values['market'] == values['total_change']


@pytest.mark.parametrize('types', [(TransactionType.GIFT_OUT, TransactionType.GIFT_IN), (TransactionType.SWITCH_OUT, TransactionType.SWITCH_IN)])
def test_transfer_between_own_members_is_not_new_money(family, types):
    ctx, folios = family
    for (folio, imported), kind in zip(folios, types):
        ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=kind,
                               date=ctx.today, amount=Decimal('24'), units=Decimal('2'), nav=Decimal('12')))
    ctx.db.flush()
    assert figures(change_explained(ctx, ChangeExplainedIn()))['new_money'] == Decimal('0')


def test_day_without_prices_uses_last_priced_day(family):
    from dataclasses import replace
    ctx, _ = family
    result = change_explained(replace(ctx, today=date(2026, 12, 30)), ChangeExplainedIn())
    assert figures(result)['market'] == Decimal('20')
    assert result.data_dates['nav'] == date(2026, 12, 29)


def test_no_comparable_prices_is_missing_not_zero(family, monkeypatch):
    import app.services.mira.skills.portfolio as portfolio
    ctx, _ = family
    ctx.db.execute(delete(NavHistory))
    recorded = []
    monkeypatch.setattr(portfolio, 'record_degraded', lambda *args: recorded.append(args))
    result = change_explained(ctx, ChangeExplainedIn())
    assert not result.figures
    assert result.missing
    assert recorded and recorded[0][0] == 'mira'


def test_missing_says_folio_and_date(family):
    ctx, folios = family
    folios[0][0].last_seen_as_of = date(2026, 10, 1)
    folios[0][0].has_coverage_gap = True
    ctx.db.flush()
    result = returns(ctx, ReturnsIn())
    assert 'SYN-0' in result.missing[0] and '1 October' in result.missing[0]


def test_returns_equals_dashboard(family):
    import asyncio
    ctx, _ = family
    holdings = asyncio.run(compute_holdings(ctx.db, ctx.member_ids, allow_stale_today=True, stored_only=True))
    expected = calculate_dashboard_xirr(ctx.db, ctx.member_ids, holdings)
    result = figures(returns(ctx, ReturnsIn()))
    if expected.lifetime_xirr is None:
        assert 'lifetime_xirr' not in result
    else:
        assert result['lifetime_xirr'] == Decimal(expected.lifetime_xirr)
    if expected.current_holdings_xirr is not None:
        assert result['current_holdings_xirr'] == Decimal(expected.current_holdings_xirr)


@pytest.mark.xfail(strict=True, reason='Packet requires WorthFacts.total, but the existing service has no total field; Claude must resolve the source contract.')
def test_total_equals_home_page():
    from dataclasses import fields
    from app.services.home.worth import WorthFacts
    assert 'total' in {field.name for field in fields(WorthFacts)}
