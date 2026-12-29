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
from app.services.mira.skills.portfolio import ChangeExplainedIn, ReturnsIn, TotalValueIn, change_explained, returns, total_value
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


def add_statement(ctx, folios, until):
    """A newer confirmed statement of the same registrar that no longer lists the first folio."""
    from app.models.enums import SourceCasType
    (folio, _), member_id = folios[0], ctx.member_ids[0]
    source = list(SourceCasType)[0]
    newer = Import(household_member_id=member_id, status=ImportStatus.CONFIRMED, source_cas_type=source,
                   uploaded_at=datetime.now(timezone.utc), statement_to_date=until)
    ctx.db.add(newer)
    folio.last_seen_source, folio.last_seen_as_of = source.value, date(2026, 12, 27)
    ctx.db.flush()


def test_missing_says_folio_and_date(family):
    from dataclasses import replace
    ctx, folios = family
    add_statement(ctx, folios, date(2026, 12, 29))
    for q, run in ((ReturnsIn(), returns), (TotalValueIn(), total_value), (ChangeExplainedIn(), change_explained)):
        assert 'SYN-0' in run(ctx, q).missing[0] and 'only up to 27 December.' in run(ctx, q).missing[0]
    assert '27 दिसंबर' in returns(replace(ctx, language='hi'), ReturnsIn()).missing[0]
    # The other person's answer does not mention this folio.
    assert not any('SYN-0' in line for line in returns(ctx, ReturnsIn(member_id=ctx.member_ids[1])).missing)


def test_missing_early_history_is_not_called_an_old_statement(family):
    ctx, folios = family
    folios[0][0].has_coverage_gap = True
    ctx.db.flush()
    line = returns(ctx, ReturnsIn()).missing[0]
    assert 'Older transactions of folio SYN-0' in line and 'only up to' not in line


def test_fund_without_a_price_is_named(family):
    ctx, folios = family
    unpriced = Scheme(name='Invented Silent Fund', amc_name='Invented AMC', sebi_category='Equity')
    ctx.db.add(unpriced)
    ctx.db.flush()
    folio = Folio(household_member_id=ctx.member_ids[0], scheme_id=unpriced.id, folio_number='SYN-9', last_seen_as_of=ctx.today)
    ctx.db.add(folio)
    ctx.db.flush()
    ctx.db.add(Transaction(folio_id=folio.id, import_id=folios[0][1].id, type=TransactionType.PURCHASE,
                           date=date(2026, 12, 27), amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10')))
    ctx.db.flush()
    assert 'Invented Silent Fund' in total_value(ctx, TotalValueIn()).missing[0]
    assert figures(total_value(ctx, TotalValueIn()))['total'] == Decimal('240')


def test_one_person_is_never_shown_as_the_family(family):
    ctx, _ = family
    for q, run in ((ReturnsIn, returns), (TotalValueIn, total_value), (ChangeExplainedIn, change_explained)):
        assert {f.owner for f in run(ctx, q()).figures} == {'Family'}
        assert {f.owner for f in run(ctx, q(member_id=ctx.member_ids[1])).figures} == {'Invented Member 1'}


def test_total_equals_home_page(family):
    import asyncio
    from app.api.home import _total_value
    from app.services.home.context import load_home_inputs
    from app.services.mira.skills.base import scope_for
    ctx, _ = family
    inputs = asyncio.run(load_home_inputs(ctx.db, scope_for(ctx, TotalValueIn()), ctx.today, nav_start=date(2026, 12, 14)))
    result = total_value(ctx, TotalValueIn())
    assert figures(result)['total'] == _total_value(inputs) == Decimal('240')
    assert result.data_dates['nav'] == date(2026, 12, 29)


def test_switch_across_two_days_is_neither_new_money_nor_market(family):
    ctx, folios = family
    for (folio, imported), kind, on in ((folios[0], TransactionType.SWITCH_OUT, date(2026, 12, 28)),
                                        (folios[1], TransactionType.SWITCH_IN, date(2026, 12, 29))):
        ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=kind, date=on,
                               amount=Decimal('22'), units=Decimal('2'), nav=Decimal('11')))
    ctx.db.flush()
    values = figures(change_explained(ctx, ChangeExplainedIn()))
    assert values['new_money'] == Decimal('0') and values['moving'] == Decimal('22')


def test_bonus_units_are_named_not_hidden(family):
    ctx, folios = family
    folio, imported = folios[0]
    ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.BONUS,
                           date=ctx.today, amount=Decimal('0'), units=Decimal('5'), nav=Decimal('0')))
    ctx.db.flush()
    values = figures(change_explained(ctx, ChangeExplainedIn()))
    assert values['new_money'] == Decimal('0') and values['other'] == Decimal('60')
    parts = sum(value for key, value in values.items() if key in ('new_money', 'market', 'moving', 'other'))
    assert parts == values['total_change']


@pytest.mark.parametrize('period', ['1D', '1W', '1M', '1Y'])
def test_change_equals_home_for_every_period(family, period):
    import asyncio
    from datetime import timedelta
    from app.services.home.context import load_home_inputs
    from app.services.home.wealth import build_wealth_series
    from app.services.mira.skills.base import scope_for
    ctx, _ = family
    q = ChangeExplainedIn(period=period)
    scope = scope_for(ctx, q)
    inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=ctx.today - timedelta(days=400)))
    page = build_wealth_series(ctx.db, scope, inputs, today=ctx.today, period=period)
    result = figures(change_explained(ctx, q))
    assert (result['market'], result['new_money']) == (page.change_amount, page.net_contributions)
    assert result['since'] == page.start_effective


def test_returns_are_percentages_with_the_pages_warnings(family, monkeypatch):
    import app.services.mira.skills.portfolio as portfolio
    from app.services.dashboard.xirr import DashboardXirrSummary, XirrDisclaimer
    ctx, _ = family
    monkeypatch.setattr(portfolio, 'calculate_dashboard_xirr', lambda *args: DashboardXirrSummary(
        lifetime_xirr='0.1534', current_holdings_xirr=None, lifetime_xirr_caution='young',
        lifetime_xirr_disclaimer=XirrDisclaimer(None, '0.4'), as_of=ctx.today))
    result = returns(ctx, ReturnsIn())
    assert figures(result)['lifetime_xirr'] == Decimal('15.34')
    assert figures(result)['since'] == date(2026, 12, 27)
    assert [line for line in result.missing if 'less than a year' in line] and [line for line in result.missing if 'before the first statement' in line]


def test_returns_equals_dashboard(family):
    import asyncio
    ctx, _ = family
    holdings = asyncio.run(compute_holdings(ctx.db, ctx.member_ids, allow_stale_today=True, stored_only=True))
    expected = calculate_dashboard_xirr(ctx.db, ctx.member_ids, holdings)
    result = figures(returns(ctx, ReturnsIn()))
    if expected.lifetime_xirr is None:
        assert 'lifetime_xirr' not in result
    else:
        assert result['lifetime_xirr'] == Decimal(expected.lifetime_xirr) * 100
    if expected.current_holdings_xirr is not None:
        assert result['current_holdings_xirr'] == Decimal(expected.current_holdings_xirr) * 100
