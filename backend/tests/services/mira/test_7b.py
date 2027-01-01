"""Review corrections, using invented data and stored prices only."""
import asyncio
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import delete, event, select

from app.models.enums import TransactionType as T, SchemePlanType
from app.models.mira import MiraOutgoing, MiraSuggestion
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.models.transaction import Transaction
from app.services.mira.skills.base import MemberIn
from test_money_map import money_family, offline, TODAY
from test_trial_skills import family
from test_detective_recipes import falling
from test_briefing import away, make, saved, NOW
from test_second_you import replay, tx, price, calculate
from test_family_clash import opposite, find


def test_sector():
    from app.services.mira.suggest_buy import _breaks_own_limit
    from app.services.mira.own_limits import Limit
    assert _breaks_own_limit(NS(scheme_id='new', name='Invented Share Fund'), D('100000'),
        D('100000'), {}, {}, [Limit('sector', 'energy', D('30'))],
        {'Power': D('45'), 'Oil Gas & Consumable Fuels': D('45')})


@pytest.mark.parametrize('question', [
    'I earn ₹2 lakh a month, where should I invest ₹10,000?',
    'I already have ₹50 lakh in funds. Where should my next ₹10,000 go?',
    'मैं ₹2 लाख महीने कमाता हूँ, ₹10,000 कहाँ निवेश करूँ?',
    'Main ₹2 lakh mahine kamata hoon, ₹10,000 kahan invest karun?',
])
def test_amounts(question):
    from app.services.mira.advise import _amount
    assert _amount(question) is None


def test_same_amount_twice():
    from app.services.mira.advise import _amount
    assert _amount('Invest ₹10,000, yes ₹10,000') == D('10000')


def test_lives_sip(family):
    from app.services.dashboard.sip import compute_active_sips
    from app.services.mira.lives import _active_sip_monthly
    ctx, folios = family
    for folio, imported in folios:
        folio.last_seen_as_of = ctx.today
        for month in (10, 11, 12):
            for occurrence in (1, 2):
                ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=T.PURCHASE_SIP,
                    date=date(2026, month, 5), amount=D('5000'), units=D('100'), nav=D('50'), occurrence=occurrence))
    ctx.db.flush()
    for ids in ([ctx.member_ids[0]], ctx.member_ids):
        page = compute_active_sips(ctx.db, ids, today=ctx.today)
        expected = sum((D(s.sip_amount) * s.series_count for s in page), D('0'))
        assert expected == D('10000') * len(ids)
        assert _active_sip_monthly(ctx.db, ids, ctx.today) == expected


@pytest.mark.parametrize('twin', [True, False])
def test_stop_idcw(money_family, twin):
    from app.services.mira.suggest_stop import _fund_3y_return
    ctx, funds, _ = money_family
    payout = funds[0]
    payout.option_kind = 'idcw_payout'
    ctx.db.add(ExploreFundMetrics(scheme_id=payout.id, name=payout.name, ret_3y=D('0.04'),
        computed_at=NOW, formula_version='v1', amc_name='Invented AMC', category_key='flexi_cap', plan_type=SchemePlanType.DIRECT, option_kind='idcw_payout', is_live=True, eligibility='ok'))
    if twin:
        growth = Scheme(amc_name='Invented AMC', name='Invented Growth', sebi_category='Equity Scheme - Flexi Cap Fund', family_key=payout.family_key, plan_type=SchemePlanType.DIRECT, option_kind='growth')
        ctx.db.add(growth); ctx.db.flush()
        ctx.db.add(ExploreFundMetrics(scheme_id=growth.id, name=growth.name, ret_3y=D('10'),
            computed_at=NOW, formula_version='v1', amc_name='Invented AMC', category_key='flexi_cap', plan_type=SchemePlanType.DIRECT, option_kind='idcw_payout', is_live=True, eligibility='ok'))
    ctx.db.flush()
    assert _fund_3y_return(ctx.db, payout, ctx.today) == (D('10') if twin else None)


@pytest.mark.parametrize('twin', [True, False])
def test_payout_day(falling, twin):
    from test_detective_recipes import run, prices
    ctx, funds, _ = falling
    payout = funds[0]; payout.option_kind = 'idcw_payout'
    ctx.db.get(NavHistory, (payout.id, TODAY)).nav = D('91')
    if twin:
        growth = Scheme(amc_name='Invented AMC', name='Invented Twin Growth', family_key=payout.family_key,
            sebi_category=payout.sebi_category, plan_type=SchemePlanType.DIRECT, option_kind='growth')
        ctx.db.add(growth); ctx.db.flush(); prices(ctx.db, growth, last='96.9')
    ctx.db.flush()
    result = run(falling)
    if twin:
        assert result.facts['moved'] == D('-3.1')
        assert result.guesses[0].verdict == 'x'
    else:
        assert not result.guesses and not result.facts


def test_outgoing(family, monkeypatch):
    from app.services.mira import outgoings as module
    ctx, _ = family
    now = NOW
    monkeypatch.setattr(module, '_now', lambda: now)
    body = module.OutgoingIn(label='Invented rent', amount='25000', frequency='monthly',
        next_date=date(2027, 1, 1), confirmed=True)
    first = module.add(ctx.db, ctx.user, body)
    ctx.db.commit()
    if hasattr(module, '_RECENT_ADDS'):
        module._RECENT_ADDS.clear()
    second = module.add(ctx.db, ctx.user, body)
    assert second.id == first.id
    assert module.month(ctx.db, ctx.user, '2027-01', None).total == D('25000')
    now += timedelta(seconds=61)
    assert module.add(ctx.db, ctx.user, body).id != first.id


def test_second_you_price_lookups(replay, monkeypatch):
    from app.services.mira import second_you as module
    start = date(2011, 12, 5)
    for year in range(2011, 2027):
        for month in range(1, 13):
            on = date(year, month, 5)
            if on < start: continue
            tx(replay, T.PURCHASE_SIP, on, '5000', '50')
            price(replay, on, '100')
    price(replay, TODAY, '110')
    calls = 0
    original = module._at
    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)
    monkeypatch.setattr(module, '_at', counted)
    result = calculate(replay)
    assert result.you == result.other == D('995500')
    assert calls <= 400


def test_four_people_sixty_funds_fifteen_years(replay, monkeypatch):
    from app.models.user import HouseholdMember
    from app.models.folio import Folio
    from app.models.imports import Import
    from app.models.enums import ImportStatus
    from app.services.mira import second_you as module
    from time import perf_counter
    ctx, funds, folios = replay
    extra = [HouseholdMember(user_id=ctx.user.id, name=f'Invented Adult {i}', created_at=NOW) for i in (2,3)]
    ctx.db.add_all(extra); ctx.db.flush()
    ids = [*ctx.member_ids, *(m.id for m in extra)]
    ctx = replace(ctx, member_ids=ids)
    dates = [date(year,month,5) for year in range(2011,2027) for month in range(1,13)
             if date(year,month,5) >= date(2011,12,5)]
    rows = []
    for n in range(60):
        person = n // 15
        if n in (0,15):
            fund = funds[person]; folio, imported = folios[person]
        else:
            fund = Scheme(name=f'Invented Replay Fund {n}', amc_name='Invented AMC',
                sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.DIRECT, option_kind='growth')
            ctx.db.add(fund); ctx.db.flush()
            folio = Folio(household_member_id=ids[person], scheme_id=fund.id,
                folio_number=f'SYN-REPLAY-{n}', last_seen_as_of=TODAY)
            imported = Import(household_member_id=ids[person], status=ImportStatus.CONFIRMED, uploaded_at=NOW)
            ctx.db.add_all([folio, imported]); ctx.db.flush()
        rows.extend(Transaction(folio_id=folio.id, import_id=imported.id, type=T.PURCHASE_SIP,
            date=on, amount=D('5000'), units=D('50'), nav=D('100')) for on in dates)
        rows.extend(NavHistory(scheme_id=fund.id, date=on, nav=D('100')) for on in dates)
        rows.append(NavHistory(scheme_id=fund.id, date=TODAY, nav=D('110')))
    ctx.db.add_all(rows); ctx.db.flush()
    calls = 0
    original = module._at
    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return original(*args, **kwargs)
    monkeypatch.setattr(module, '_at', counted)
    start = perf_counter()
    result = module.second_you(ctx, None)
    elapsed = perf_counter() - start
    assert result.you == result.other == D('59730000')
    assert calls <= 24000
    print(f'Four-person replay: {elapsed:.3f}s, {calls} price lookups')


def test_no_price_fund(away):
    from app.models.folio import Folio
    ctx, _, folios, _ = away
    expected = make(away)
    fund = Scheme(amc_name='Invented AMC', name='Invented Sold Fund', sebi_category='Equity Scheme - Flexi Cap Fund', plan_type=SchemePlanType.DIRECT, option_kind='growth')
    ctx.db.add(fund); ctx.db.flush()
    folio = Folio(household_member_id=ctx.member_ids[0], scheme_id=fund.id, folio_number='SYN-NOPRICE')
    ctx.db.add(folio); ctx.db.flush()
    imported = folios[0][1]
    for kind, on in ((T.PURCHASE, date(2026,12,27)), (T.REDEMPTION, date(2026,12,28))):
        ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=kind,
            date=on, amount=D('1000'), units=D('10'), nav=D('100')))
    ctx.db.flush()
    assert make(away).facts['figures'] == expected.facts['figures']


def test_clash_old_and_reversed(opposite):
    ctx, _, folios = opposite
    sale = ctx.db.scalar(select(Transaction).where(Transaction.type == T.REDEMPTION))
    sale.date = date(2026,12,20)
    buyer, imported = folios[1]
    old = ctx.db.scalar(select(Transaction).where(Transaction.folio_id == buyer.id))
    old.date = date(2026,11,5); old.amount = D('5000')
    buy = Transaction(folio_id=buyer.id, import_id=imported.id, type=T.PURCHASE_SIP,
        date=date(2026,12,24), amount=D('100000'), units=D('1000'), nav=D('100'))
    ctx.db.add(buy); ctx.db.flush()
    result = find(opposite)[0]
    assert (result.bought_on, result.bought) == (buy.date, D('100000'))
    ctx.db.add(Transaction(folio_id=buyer.id, import_id=imported.id, type=T.REVERSAL,
        date=date(2026,12,25), amount=D('-100000'), units=D('-1000'), nav=D('100')))
    ctx.db.flush()
    assert find(opposite)[0].bought_on == old.date


def test_stale(away):
    ctx, _, _, module = away
    row = saved(away)
    ctx.db.execute(delete(Transaction)); ctx.db.flush()
    assert module.current(ctx.db, ctx.user, NOW) is None
    assert row.text_encrypted is not None and row.facts_json.get('stale') is True
    assert not module.clash_waits(ctx.db, ctx.user, row.facts_json)


def test_stale_before_next_job(away):
    ctx, _, _, module = away
    row = saved(away)
    tx = ctx.db.scalar(select(Transaction).limit(1))
    tx.amount += D('1'); ctx.db.flush()
    module.make_briefing(ctx.db, ctx.user, NOW-timedelta(days=2), NOW)
    assert row.text_encrypted is not None and row.facts_json.get('stale') is True


def test_holdings_change_between_make_and_save(away):
    ctx, _, _, module = away
    value = make(away)
    ctx.db.execute(delete(Transaction)); ctx.db.flush()
    row = module.save_briefing(ctx.db, ctx.user, value)
    assert row is None or module.current(ctx.db, ctx.user, NOW) is None


def test_holdings_mark_survives_another_session_read(away):
    from app.models.user import User
    ctx, _, _, module = away
    row = saved(away)
    uid = ctx.user.id
    ctx.db.commit(); ctx.db.expunge_all()
    user = ctx.db.get(User, uid)
    assert module.current(ctx.db, user, NOW) is not None


def test_holdings_mark_ignores_decimal_storage_scale(away):
    from app.models.user import User
    ctx, _, folios, module = away
    folio, imported = folios[0]
    row = Transaction(folio_id=folio.id, import_id=imported.id, type=T.PURCHASE,
        date=TODAY, amount=D('1'), units=D('0.01'), nav=D('100'))
    ctx.db.add(row); ctx.db.flush()
    mark = module.holdings_mark(ctx.db, ctx.user, ctx.member_ids)
    uid = ctx.user.id
    ctx.db.commit(); ctx.db.expunge_all()
    assert module.holdings_mark(ctx.db, ctx.db.get(User, uid), ctx.member_ids) == mark


def test_lives_sip_includes_stamp_duty(family):
    from app.services.mira.lives import _active_sip_monthly
    from app.services.mira.skills.sips import SipsIn, active_list
    ctx, folios = family
    folio, imported = folios[0]
    folio.last_seen_as_of = ctx.today
    for month in (10,11,12):
        ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=T.PURCHASE_SIP,
            date=date(2026,month,5), amount=D('4999.75'), stamp_duty=D('0.25'), units=D('100'), nav=D('49.9975')))
    ctx.db.flush()
    page = active_list(ctx, SipsIn(member_id=ctx.member_ids[0]))
    expected = next(f.value for f in page.figures if f.key == 'sip_monthly')
    assert expected == D('5000')
    assert _active_sip_monthly(ctx.db, [ctx.member_ids[0]], ctx.today) == expected


def test_debt_includes_hybrid(money_family, monkeypatch):
    from app.models.enums import AssetType
    from app.models.reference import SchemeHolding
    from app.services.home.allocation import load_allocation
    from app.services.mira.skills.assets import debt
    ctx, funds, _ = money_family
    funds[0].sebi_category = 'Hybrid Scheme - Aggressive Hybrid Fund'
    row = ctx.db.scalar(select(SchemeHolding).where(SchemeHolding.instrument_name == 'Unread'))
    row.asset_type = AssetType.DEBT; ctx.db.flush()
    from app.services.home import allocation
    mix = allocation.StoredMix(D('7000'), D('3000'), D('0'), D('0'), D('10000'), D('10000'), ctx.today, NOW,
        funds={'equity': tuple(allocation.ClassFund(str(f.id), f.name, D('3500'), D('50')) for f in funds),
               'debt': tuple(allocation.ClassFund(str(f.id), f.name, D('1500'), D('50')) for f in funds)})
    monkeypatch.setattr(allocation, 'load_fresh_sections', lambda *a, **kw: {'asset_allocation': NS(payload={}, computed_at=NOW)})
    monkeypatch.setattr(allocation, 'parse_stored_allocation', lambda *a: mix)
    page = asyncio.run(load_allocation(ctx.db, ctx.user.id, scope='aggregate',
        household_member_ids=ctx.member_ids, members=[], on=ctx.today))
    expected = next(c for c in page.classes if c.key == 'debt')
    assert expected.value > 0
    result = debt(ctx, MemberIn())
    assert [f.value for f in result.figures] == [expected.value, expected.percentage]


def test_same_indian_day(money_family):
    from app.services.mira.suggest_record import record_suggestion
    ctx, funds, _ = money_family
    args = dict(kind='buy', scheme_id=funds[0].id, amount=D('10000'), reasons=[], risks=[])
    first = record_suggestion(ctx.db, ctx.user.id, **args, created_at=datetime(2026,12,28,20,tzinfo=timezone.utc))
    second = record_suggestion(ctx.db, ctx.user.id, **args, created_at=datetime(2026,12,29,12,tzinfo=timezone.utc))
    assert first.id == second.id
    third = record_suggestion(ctx.db, ctx.user.id, **args, created_at=datetime(2026,12,29,20,tzinfo=timezone.utc))
    assert third.id != first.id


def test_check_later_indian_day(money_family):
    from app.services.mira.suggest_record import record_suggestion, check_later
    ctx, funds, _ = money_family
    row = record_suggestion(ctx.db, ctx.user.id, kind='buy', scheme_id=funds[0].id,
        amount=D('10000'), reasons=[], risks=[], created_at=datetime(2026,11,1,20,tzinfo=timezone.utc))
    ctx.db.add_all([NavHistory(scheme_id=funds[0].id, date=date(2026,11,1), nav=D('50')),
        NavHistory(scheme_id=funds[0].id, date=date(2026,11,2), nav=D('100'))])
    ctx.db.flush()
    check_later(ctx.db, datetime(2026,12,29,20,tzinfo=timezone.utc))
    assert row.later_result_json['checked_on'] == '2026-12-30'
    assert row.later_result_json['fund_return_pct'] == '0.00'


def test_outgoing_0110_creation_time_upgrade_and_downgrade(monkeypatch):
    import importlib.util
    from pathlib import Path
    from sqlalchemy import create_engine, inspect
    from app.db.base import Base
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0110_mira_outgoings.py'
    spec = importlib.util.spec_from_file_location('mira_outgoing_7b', path)
    migration = importlib.util.module_from_spec(spec); spec.loader.exec_module(migration)
    with engine.begin() as conn:
        MiraOutgoing.__table__.drop(conn)
        monkeypatch.setattr(migration, 'op', Operations(MigrationContext.configure(conn)))
        migration.upgrade()
        created = next(c for c in inspect(conn).get_columns('mira_outgoings') if c['name'] == 'created_at')
        assert not created['nullable'] and created['default']
        migration.downgrade()
        assert 'mira_outgoings' not in inspect(conn).get_table_names()
        migration.upgrade()
    engine.dispose()


def test_goal_retry_replaces_once(family):
    from app.services.mira.goals import save_goals, list_goals
    from app.services.mira.schemas import Goal
    ctx, _ = family
    goals = [Goal(id='new-car', kind='car', name='Invented Car', amount_today='100000',
        target_date='2028-01-01', movable=True, on=True)]
    first = save_goals(ctx.db, ctx.user, goals)
    second = save_goals(ctx.db, ctx.user, goals)
    assert first[0].id == second[0].id
    assert len(list_goals(ctx.db, ctx.user)) == 1


@pytest.fixture
def buy_case(db_session, monkeypatch):
    from test_suggest_buy import _enable_flags, _make_family, _add_fund, TODAY as ON
    from app.services.mira import suggest_buy as module
    from app.services.mira.skills.base import SkillContext
    _enable_flags(db_session, scores_on=False)
    user, member = _make_family(db_session)
    fund = _add_fund(db_session, code='777001', name='Invented Heavy Direct Growth', score=None)
    fund.family_key = 'heavy'
    regular = Scheme(amc_name='Invented AMC', name='Invented Heavy Regular IDCW', sebi_category='Equity Scheme - Flexi Cap Fund', family_key='heavy', plan_type=SchemePlanType.REGULAR, option_kind='idcw_payout')
    other = Scheme(amc_name='Invented AMC', name='Invented Debt Growth', sebi_category='Debt Scheme - Short Duration Fund', family_key='other', plan_type=SchemePlanType.DIRECT, option_kind='growth')
    db_session.add_all([regular, other]); db_session.flush()
    holdings = [NS(scheme_id=str(s.id), current_value=v, nav_unavailable=False) for s, v in ((regular, '60000'), (other, '40000'))]
    monkeypatch.setattr(module, 'stored_holdings', lambda *a: holdings)
    ctx = SkillContext(db_session, user, [member.id], 'Invented Member', ON, 'en')
    return ctx, fund, module


def test_plan(buy_case, monkeypatch):
    ctx, fund, module = buy_case
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [('limit', 'No fund above 20%')])
    result, counts = module.pick_three_with_counts(ctx, D('10000'))
    assert fund.id not in {p.scheme_id for p in result.picks}
    assert counts['own_limit'] == 1


@pytest.mark.parametrize('weights', [{'Power': D('10')}, {'Banks': D('100')}])
def test_existing_unknown_sector(buy_case, monkeypatch, weights):
    from app.services.mira.scope_money import ScopeMoney
    ctx, fund, module = buy_case
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [('limit', 'No more than 30% in energy')])
    monkeypatch.setattr(module, 'scope_money', lambda *a: ScopeMoney(D('100000'), {}, {}, D('60')))
    monkeypatch.setattr(module, '_load_sector_weights_with_dates', lambda *a: {fund.id: (date(2026,12,1), weights)})
    result, counts = module.pick_three_with_counts(ctx, D('10000'))
    assert fund.id not in {p.scheme_id for p in result.picks}
    assert counts['limit_unknown'] == 1


def test_loan_balance(buy_case):
    from app.models.assets import Asset, AssetOwner, AssetLiability, LiabilityBalance
    ctx, _, module = buy_case
    asset = Asset(user_id=ctx.user.id, asset_class='real_estate', subtype='flat', name='Invented Flat',
        status='active', acquired_on_precision='year', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add(asset); ctx.db.flush()
    ctx.db.add(AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=D('100')))
    loan = AssetLiability(asset_id=asset.id, borrower_share_pct=D('100'), rate_pct=D('10'), kind='home_loan')
    ctx.db.add(loan); ctx.db.flush()
    ctx.db.add(LiabilityBalance(liability_id=loan.id, as_on=ctx.today, outstanding=D('100000'), source='manual'))
    ctx.db.flush()
    result = module.pick_three(ctx, D('1000000'))
    assert not any(p.kind == 'repay_loan' for p in result.picks)


def test_stop_groups_plans(money_family, monkeypatch):
    import importlib
    module = importlib.import_module('app.services.mira.suggest_stop')
    from app.services.mira.scope_money import ScopeMoney, Holding
    from app.services.mira.skills.base import SkillContext
    ctx, funds, _ = money_family
    for f in funds: f.plan_type = SchemePlanType.DIRECT
    funds[1].family_key = funds[0].family_key; ctx.db.flush()
    monkeypatch.setattr(module, 'flag_enabled', lambda *a, **kw: True)
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [('limit', 'No fund above 95%')])
    monkeypatch.setattr(module, 'scope_money', lambda *a: ScopeMoney(D('10000'), {},
        {str(funds[0].id): Holding(funds[0].name, D('9100'), D('91')),
         str(funds[1].id): Holding(funds[1].name, D('900'), D('9'))}, D('0')))
    monkeypatch.setattr(module, '_tax_and_exit_load', lambda *a: (D('0'), D('0')))
    monkeypatch.setattr(module, 'holds_shares', lambda *a: True)
    monkeypatch.setattr(module, 'goals_for_scope', lambda *a: [NS(on=True, target_date='2027-01-01', name='Invented Car', id='car')])
    monkeypatch.setattr(module, 'journal_note_for_scheme', lambda *a: None)
    monkeypatch.setattr(module, 'score_card', lambda *a, **kw: None)
    result = module.should_stop(ctx, funds[0].id)
    assert result.picks and any(r.key == 'suggest.reason.own_limit' and r.slots['share'] == '100.0%' for r in result.picks[0].reasons)


def test_worth_query_count_5_and_40(money_family, monkeypatch):
    from app.services.mira import worth_a_look as module
    from app.services.mira.skills.portfolio import pack_scope
    from app.services.mira.scope_money import scope_money
    ctx, funds, folios = money_family
    for f in funds: f.plan_type = SchemePlanType.DIRECT
    start = date(2024,1,1)
    for txrow in ctx.db.scalars(select(Transaction)):
        txrow.date = start
    for fund in funds:
        ctx.db.add(NavHistory(scheme_id=fund.id, date=start, nav=D('100')))
    monkeypatch.setattr(module, 'flag_enabled', lambda *a, **kw: True)
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [])
    async def overlap(*a): return NS(hide_headlines=True, pairs_above_low=[])
    monkeypatch.setattr(module, 'compute_overlap', overlap)
    from app.models.folio import Folio
    def add_funds(begin, end):
        for i in range(begin, end):
            fund = Scheme(amc_name='Invented AMC', name=f'Invented Test {i} Growth', family_key=f'query-{i}', plan_type=SchemePlanType.DIRECT,
                option_kind='growth', sebi_category=funds[0].sebi_category)
            ctx.db.add(fund); ctx.db.flush()
            folio = Folio(household_member_id=ctx.member_ids[0], scheme_id=fund.id, folio_number=f'SYN-Q{i}')
            ctx.db.add(folio); ctx.db.flush()
            ctx.db.add(Transaction(folio_id=folio.id, import_id=folios[0][1].id, type=T.PURCHASE,
                date=start, amount=D('1000'), units=D('10'), nav=D('100')))
            ctx.db.add_all([NavHistory(scheme_id=fund.id, date=on, nav=D('100')) for on in (start,TODAY)])
        ctx.db.flush()
    def count(call):
        statements = []
        def capture(conn, cursor, statement, *a): statements.append(statement)
        event.listen(ctx.db.bind, 'before_cursor_execute', capture)
        try: call()
        finally: event.remove(ctx.db.bind, 'before_cursor_execute', capture)
        return len(statements)
    from app.services.mira import scope_money as money_module
    from app.services.mira.money_map import build_map
    ready_maps = {mid: build_map(ctx.db, ctx.user, mid, ctx.today) for mid in ctx.member_ids}
    monkeypatch.setattr(money_module, 'build_map', lambda db, user, mid, on: ready_maps[mid])
    def ready_holdings(*args):
        return [NS(scheme_id=str(sid), current_value='1000', nav_unavailable=False)
                for sid in ctx.db.scalars(select(Scheme.id).join(Folio, Folio.scheme_id == Scheme.id))]
    monkeypatch.setattr(module, 'stored_holdings', ready_holdings)
    add_funds(2,5)
    q5 = count(lambda: module.worth_a_look(ctx))
    s5 = count(lambda: scope_money(ctx, pack_scope(ctx, MemberIn())))
    add_funds(5,40)
    q40 = count(lambda: module.worth_a_look(ctx))
    s40 = count(lambda: scope_money(ctx, pack_scope(ctx, MemberIn())))
    assert (q40, s40) == (q5, s5)


@pytest.mark.parametrize('twin', [True, False])
def test_idcw(money_family, monkeypatch, twin):
    from app.services.mira import worth_a_look as module
    ctx, funds, _ = money_family
    payout = funds[0]; payout.option_kind = 'idcw_payout'
    for fund in funds: fund.plan_type = SchemePlanType.DIRECT
    start = date(2023,12,29)
    for row in ctx.db.scalars(select(Transaction)): row.date = start
    ctx.db.add(NavHistory(scheme_id=payout.id, date=start, nav=D('100')))
    for i in range(3):
        fund = Scheme(name=f'Invented Peer Growth {i}', amc_name='Invented AMC',
            sebi_category=payout.sebi_category, family_key=payout.family_key if i == 0 and twin else f'peer-{i}',
            plan_type=SchemePlanType.DIRECT, option_kind='growth')
        ctx.db.add(fund); ctx.db.flush()
        ctx.db.add_all([NavHistory(scheme_id=fund.id, date=start, nav=D('100')),
            NavHistory(scheme_id=fund.id, date=ctx.today, nav=D('133.1'))])
    ctx.db.flush()
    monkeypatch.setattr(module, 'flag_enabled', lambda *a, **kw: True)
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [])
    async def overlap(*a): return NS(hide_headlines=True, pairs_above_low=[])
    monkeypatch.setattr(module, 'compute_overlap', overlap)
    looks = module.worth_a_look(ctx)
    assert not any(item.key == 'look.behind' and item.slots['fund'] == payout.name for item in looks)
    if not twin:
        assert any(item.key == 'error.figure_check' for item in looks)


def test_stop_no_growth_gives_no_verdict(money_family, monkeypatch):
    import importlib
    module = importlib.import_module('app.services.mira.suggest_stop')
    from app.services.mira.scope_money import ScopeMoney, Holding
    ctx, funds, _ = money_family
    fund = funds[0]; fund.option_kind = 'idcw_payout'; fund.plan_type = SchemePlanType.DIRECT
    monkeypatch.setattr(module, 'flag_enabled', lambda *a, **kw: True)
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [('limit', 'No fund above 20%')])
    monkeypatch.setattr(module, 'scope_money', lambda *a: ScopeMoney(D('10000'), {},
        {str(fund.id): Holding(fund.name, D('9100'), D('91'))}, D('0')))
    monkeypatch.setattr(module, '_tax_and_exit_load', lambda *a: (D('0'), D('0')))
    monkeypatch.setattr(module, 'holds_shares', lambda *a: True)
    monkeypatch.setattr(module, 'goals_for_scope', lambda *a: [NS(on=True, target_date='2027-01-01', name='Invented Car', id='car')])
    monkeypatch.setattr(module, 'journal_note_for_scheme', lambda *a: None)
    monkeypatch.setattr(module, 'score_card', lambda *a, **kw: None)
    result = module.should_stop(ctx, fund.id)
    assert result.picks == ()
    from app.services.mira.templates import say
    assert any(b.plain == say('error.figure_check', ctx.language) for b in result.blocks)
