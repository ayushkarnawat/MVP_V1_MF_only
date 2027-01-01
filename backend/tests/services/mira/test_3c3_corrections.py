from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import select

from app.models.enums import TransactionType as T
from app.models.folio import Folio
from app.models.mira import MiraBriefing, MiraPreference, MiraWorldEvent
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from test_briefing import away, NOW, SINCE, make, saved
from test_detective_recipes import falling, run
from test_family_clash import opposite, find
from test_money_map import money_family, offline, TODAY
from test_second_you import replay, tx, price, calculate


def dead_folio(family):
    ctx, _, folios = family[:3]
    fund = Scheme(name='Invented Closed Fund', amc_name='Invented AMC', is_active=False,
                  sebi_category='Equity Scheme - Flexi Cap Fund', plan_type='direct', option_kind='growth')
    ctx.db.add(fund); ctx.db.flush()
    folio = Folio(household_member_id=ctx.member_ids[0], scheme_id=fund.id, folio_number='SYN-DEAD', last_seen_as_of=TODAY)
    ctx.db.add(folio); ctx.db.flush()
    for kind, on in ((T.PURCHASE, date(2024,1,5)), (T.REDEMPTION, date(2024,2,5))):
        ctx.db.add(Transaction(folio_id=folio.id, import_id=folios[0][1].id, type=kind, date=on,
                               amount=D('10000'), units=D('100'), nav=D('100')))
    ctx.db.add(NavHistory(scheme_id=fund.id, date=date(2024,2,5), nav=D('100')))
    ctx.db.flush()
    return fund


def test_sold_fund_does_not_stretch_visit_window(away):
    ctx, funds, _, module = away
    dead = dead_folio(away)
    # A 2025 price must not replace yesterday's 100 NAV on the held fund.
    ctx.db.add(NavHistory(scheme_id=funds[0].id, date=date(2025,1,5), nav=D('150')))
    ctx.db.flush()
    prices = module._known_prices(ctx.db, ctx.member_ids, TODAY)
    assert str(dead.id) not in prices
    result = make(away)
    assert result.facts['figures']['change'] == '-27300.00'
    assert result.facts['figures']['total_change'] == '-27300.00'
    assert result.facts['nav_as_of'] == TODAY.isoformat()


def test_known_fallback_ignores_a_long_sold_fund(away, monkeypatch):
    from app.services.home.movers import FundInput
    ctx, _, _, module = away
    for tx in ctx.db.scalars(select(Transaction)):
        tx.date = date(2025,1,5)
        tx.amount *= D('1.5'); tx.nav = D('150')
    ctx.db.add_all(NavHistory(scheme_id=f.id,date=date(2025,1,5),nav=D('150')) for f in away[1])
    ctx.db.flush()
    original = module.load_home_inputs
    async def with_old_fund(*a, **kw):
        inputs = await original(*a, **kw)
        old = FundInput(scheme_id=Scheme().id, name='Invented Old Fund', category='',
            units_timeline=[(date(2024,1,1),D('100')),(date(2024,2,5),D('0'))],
            navs=[(date(2024,2,5),D('100'))])
        return replace(inputs, funds=(*inputs.funds, old))
    monkeypatch.setattr(module, 'load_home_inputs', with_old_fund)
    result = make(away)
    assert result.facts['figures']['change'] == '-27300.00'
    assert result.since >= SINCE - timedelta(days=10)


def test_stale_visit_snapshot_cannot_expand_window_over_ten_days(away):
    ctx, funds, _, module = away
    for tx in ctx.db.scalars(select(Transaction)):
        tx.date = date(2025,1,5)
        tx.amount *= D('1.5'); tx.nav = D('150')
    ctx.db.add_all([NavHistory(scheme_id=f.id,date=date(2024,2,5),nav=D('150')) for f in funds])
    ctx.db.add(MiraBriefing(user_id=ctx.user.id,since=SINCE,until=SINCE,
        facts_json={'visit':{'at':SINCE.isoformat(),'since':SINCE.isoformat(),'known_price_date':'2024-02-05'}}))
    ctx.db.flush()
    result = make(away)
    assert result.facts['figures']['change'] == '-27300.00'
    assert result.facts['figures']['total_change'] == '-27300.00'


def enable_clash(family, monkeypatch):
    from app.services.mira import briefing
    ctx = family[0]
    ctx.db.add(MiraPreference(user_id=ctx.user.id,last_seen_at=SINCE)); ctx.db.flush()
    monkeypatch.setattr(briefing,'load_status',lambda *a:NS(enabled=True,consent={'mira':'given'},popup=True,language='en'))
    return briefing


def test_clash_pair_shown_once_then_market_can_follow(away):
    ctx, funds, folios, module = away
    funds[1].family_key = funds[0].family_key
    ctx.db.add(Transaction(folio_id=folios[0][0].id,import_id=folios[0][1].id,type=T.REDEMPTION,
        date=TODAY-timedelta(days=1),amount=D('5000'),units=D('50'),nav=D('100')))
    ctx.db.flush()
    first = saved(away)
    assert module.current(ctx.db,ctx.user,NOW)
    for n in (1,2):
        for fund in funds:
            ctx.db.add(NavHistory(scheme_id=fund.id,date=TODAY+timedelta(days=n),nav=D('96')))
        ctx.db.flush()
        later = module.make_briefing(ctx.db,ctx.user,SINCE,NOW+timedelta(days=n))
        assert later is None or not later.facts.get('clash')
    assert first.facts_json.get('sale_id')


def test_clash_uses_its_own_fund_date(opposite, monkeypatch):
    module = enable_clash(opposite,monkeypatch)
    dead_folio(opposite)
    result = module.make_briefing(opposite[0].db,opposite[0].user,SINCE,NOW)
    assert result.facts['nav_as_of'] == TODAY.isoformat()
    assert result.facts['scheme_ids'] == [str(opposite[1][0].id)]


def _clash(away):
    ctx, funds, folios, _ = away
    funds[1].family_key = funds[0].family_key
    ctx.db.add(Transaction(folio_id=folios[0][0].id,import_id=folios[0][1].id,type=T.REDEMPTION,
        date=TODAY-timedelta(days=1),amount=D('5000'),units=D('50'),nav=D('100')))
    ctx.db.flush()


@pytest.mark.parametrize('new_price', [False, True])
def test_nothing_takes_the_place_of_a_clash_nobody_has_seen(away, new_price):
    ctx, funds, _, module = away
    _clash(away)
    clash = saved(away)
    if new_price:
        ctx.db.add(NavHistory(scheme_id=funds[1].id,date=TODAY+timedelta(days=1),nav=D('99')))
        ctx.db.flush()
    assert module.make_briefing(ctx.db,ctx.user,SINCE,NOW+timedelta(hours=8)) is None
    assert module.current(ctx.db,ctx.user,NOW+timedelta(hours=9)).id == str(clash.id)


def test_the_move_behind_a_clash_is_told_after_it(away):
    ctx, _, _, module = away
    _clash(away)
    clash = saved(away)
    assert module.current(ctx.db,ctx.user,NOW)
    later = NOW+timedelta(hours=8)
    since = module.briefing_since(ctx.db,ctx.user,later)
    result = module.make_briefing(ctx.db,ctx.user,since,later)
    assert result is not None and not result.facts.get('clash')
    assert D(result.facts['figures']['change']) < -20000 and module.save_briefing(ctx.db,ctx.user,result) is not None


def test_the_next_instalment_of_the_buyer_is_not_a_new_clash(away):
    ctx, funds, folios, module = away
    _clash(away)
    saved(away)
    assert module.current(ctx.db,ctx.user,NOW)
    row = ctx.db.scalars(select(MiraBriefing).where(MiraBriefing.text_encrypted.is_not(None))).one()
    row.facts_json = {**row.facts_json, 'buy_id': 'an earlier instalment, by now out of the 60 days'}
    ctx.db.flush()
    result = module.make_briefing(ctx.db,ctx.user,SINCE,NOW+timedelta(days=1))
    assert result is None or not result.facts.get('clash')


def test_pending_event_has_exposure_without_a_price_move_claim(away):
    ctx, _, _, module = away
    event = ctx.db.scalar(select(MiraWorldEvent)); event.starts_at = NOW-timedelta(hours=1)
    ctx.db.flush()
    row = saved(away)
    assert row is not None and row.facts_json['pending']
    assert 'change' not in row.facts_json['figures']
    result = module.current(ctx.db,ctx.user,NOW)
    assert event.title in result.sentence
    assert not any(word in result.sentence.lower() for word in ('down','up','because','fell','rose'))
    assert len(result.rows) == 2 and 'Not in your prices yet' in result.rows[1].label


def test_normal_briefing_precedes_pending_event(away):
    ctx, _, _, _ = away
    original = ctx.db.scalar(select(MiraWorldEvent))
    ctx.db.add(MiraWorldEvent(kind=original.kind,title='Invented later report',starts_at=NOW-timedelta(hours=1),
        tags=original.tags,source_urls=[],moves_json=[])); ctx.db.flush()
    result = make(away)
    assert result.facts['event_id'] == str(original.id) and not result.facts['pending']


@pytest.mark.parametrize('registration',[False,True])
def test_sip_matches_month_when_debit_day_changes(replay, registration, monkeypatch):
    failures=[]
    monkeypatch.setattr('app.services.mira.second_you.record_degraded',lambda *a:failures.append(a[1]))
    for month in range(1,13):
        amount = '1000' if registration or month <= 3 else '2000'
        day = 22 if registration and month == 1 else 5 if registration or month <= 3 else 20
        tx(replay,T.PURCHASE_SIP,date(2026,month,day),amount,str(D(amount)/100))
        price(replay,date(2026,month,day),'100')
    price(replay,TODAY,'200')
    result = calculate(replay)
    assert result.you == D('24000' if registration else '42000'), failures
    assert result.other == D('24000' if registration else '33000')
    assert result.difference == D('0' if registration else '9000')
    assert result.other_paid_in == D('12000')
    if not registration:
        assert [(d.kind,d.amount) for d in result.decisions] == [('amount',D('9000'))]


def test_restarted_sip_is_only_one_continued_schedule(replay):
    for month in (1,2,3,8,9,10,11,12):
        tx(replay,T.PURCHASE_SIP,date(2026,month,5 if month < 4 else 20),'1000','10')
    for month in range(1,13):
        price(replay,date(2026,month,5),'100')
    price(replay,TODAY,'200')
    result = calculate(replay)
    assert (result.you,result.other,result.difference) == (D('20000'),D('24000'),D('-4000'))      # 4,000 kept in hand
    assert result.other_paid_in == D('12000')
    assert [(d.kind,d.amount) for d in result.decisions] == [('stopped',D('-4000'))]


@pytest.mark.parametrize('sale',[False,True])
def test_payout_tds_uses_other_world_units_too(replay,sale):
    tx(replay,T.PURCHASE,date(2026,1,5),'10000','100')
    price(replay,date(2026,1,5),'100')
    if sale:
        tx(replay,T.REDEMPTION,date(2026,2,5),'6000','50')
        price(replay,date(2026,2,5),'120')
    tx(replay,T.DIVIDEND_PAYOUT,date(2026,3,5),'20000','.0001')
    tx(replay,T.TDS,date(2026,3,5),'2000','.0001')
    price(replay,date(2026,3,5),'100'); price(replay,TODAY,'150')
    result = calculate(replay)
    assert (result.you,result.other,result.difference) == ((D('31500'),D('51000'),D('-19500')) if sale else (D('33000'),D('33000'),D('0')))
    if sale:
        assert result.decisions[0].amount == D('-19500')


def test_bounced_sip_is_removed_on_both_sides(replay):
    for month in range(1,13):
        tx(replay,T.PURCHASE_SIP,date(2026,month,5),'1000','10')
        price(replay,date(2026,month,5),'100')
    tx(replay,T.REVERSAL,date(2026,6,6),'1000','10')
    price(replay,TODAY,'200')
    result = calculate(replay)
    assert (result.you,result.other,result.difference) == (D('22000'),D('22000'),D('0'))
    assert result.paid_in == result.other_paid_in == D('11000')


def test_stopped_sip_in_a_fall_keeps_both_lines_above_zero(replay):
    for month in (1,2,3):
        tx(replay,T.PURCHASE_SIP,date(2026,month,5),'1000','10')
    for month in range(1,13):
        price(replay,date(2026,month,5),'100')
    price(replay,TODAY,'20')
    result = calculate(replay)
    assert (result.you,result.other,result.difference) == (D('9600'),D('2400'),D('7200'))      # 600 in the fund, 9,000 never paid in
    assert result.decisions[0].amount == D('7200')
    assert all(D(p.y) >= 0 and D(p.y2) >= 0 for p in result.points)


def test_six_year_family_works_out_only_sixty_shared_dates(replay,monkeypatch):
    from app.models.user import HouseholdMember
    from app.models.imports import Import
    from app.models.enums import ImportStatus
    from app.services.mira import second_you as module
    ctx,funds,folios = replay
    start = date(2021,1,5)
    # Four people, different first transaction dates, moving prices.
    for i in (2,3):
        member = HouseholdMember(user_id=ctx.user.id,name=f'Invented Adult {i}',created_at=NOW)
        ctx.db.add(member);ctx.db.flush()
        folio = Folio(household_member_id=member.id,scheme_id=funds[i%2].id,folio_number=f'SYN-{i}',last_seen_as_of=TODAY)
        imported = Import(household_member_id=member.id,status=ImportStatus.IMPORT_SUCCESSFUL,uploaded_at=NOW)
        ctx.db.add_all([folio,imported]);ctx.db.flush()
        folios.append((folio,imported));ctx.member_ids.append(member.id)
    for i in range(4):
        tx(replay,T.PURCHASE,start+timedelta(days=i),'10000','100',i)
    for index in (0,1):
        for n in range((TODAY-start).days+1):
            price(replay,start+timedelta(days=n),str(100+n),index)
    calls = []
    original = module.apply_lot_rules
    def counted(*args):
        calls.append(1)
        return original(*args)
    monkeypatch.setattr(module,'apply_lot_rules',counted)
    result = module.second_you(ctx,None)
    # Each payment is read once per side, however many dates are valued.
    assert 4 <= len(calls) <= 8, len(calls)
    assert len(result.points) == 60
    assert result.you == result.other == D('913600')
    assert result.points[0].x == start.isoformat()


def test_clash_cost_is_only_the_rebought_fraction(opposite,monkeypatch):
    from app.services.mira import family_clash as module
    ctx,_,folios=opposite
    buy=ctx.db.scalar(select(Transaction).where(Transaction.folio_id==folios[1][0].id))
    buy.amount=D('1000');ctx.db.flush()
    monkeypatch.setattr(module,'_cost',lambda *a:(D('3744'),D('1500')))
    result=find(opposite)[0]
    assert (result.tax,result.exit_load,result.cost) == (D('748.8'),D('300'),D('1048.8'))
    assert result.facts['figures']['cost'] == '1048.8'


@pytest.mark.parametrize('category',['Fund of Funds (Overseas)','FoFs Overseas',
    'Overseas Fund of Funds - Fund of Funds investing overseas',
    'Exchange Traded Funds (ETFs) - ETFs investing overseas'])
def test_overseas_category_without_stocks_keeps_market_unknown(falling,category):
    from app.models.reference import SchemeHolding
    ctx,funds,_=falling
    funds[0].sebi_category=category
    ctx.db.query(SchemeHolding).delete();ctx.db.flush()
    result=run(falling)
    assert next(g for g in result.guesses if g.text=='guess.market').verdict == 'q'


def test_hybrid_amounts_carry_each_funds_class_share(money_family,monkeypatch):
    import asyncio
    from app.services.dashboard.holdings import compute_holdings
    from app.services.mira import money_map as module
    ctx,funds,_=money_family
    holdings=asyncio.run(compute_holdings(ctx.db,ctx.member_ids,stored_only=True))
    # Both funds hold debt: allocating the aggregate in proportion to fund
    # size would wrongly give 455 debt to the first instead of 200.
    classes=[NS(key=key,value=D(value),percentage=D(pct),funds=[
        NS(scheme_id=funds[0].id,name=funds[0].name,value=D(first)),
        NS(scheme_id=funds[1].id,name=funds[1].name,value=D(second))])
        for key,value,pct,first,second in [('debt','500','5','200','300'),('gold','100','1','100','0')]]
    monkeypatch.setattr(module,'load_sector_weights',lambda *a:{})
    amounts=module._amounts(ctx.db,holdings,NS(rows=[],hide_headlines=False),NS(total_value=D('10000'),classes=classes),TODAY)
    parts=amounts[('rates_macro','rates')][5]
    assert sum((p.amount for p in parts if p.fund==str(funds[0].id)),D('0'))==D('200')
    assert sum((p.amount for p in parts if p.fund==str(funds[1].id)),D('0'))==D('300')


def test_split_payout_deducts_tds_once_on_both_sides(replay):
    tx(replay,T.PURCHASE,date(2026,1,5),'10000','100')
    price(replay,date(2026,1,5),'100')
    for amount in ('8000','12000'):
        tx(replay,T.DIVIDEND_PAYOUT,date(2026,3,5),amount,'.0001')
    tx(replay,T.TDS,date(2026,3,5),'2000','.0001')
    price(replay,date(2026,3,5),'100');price(replay,TODAY,'150')
    result=calculate(replay)
    assert result.you == result.other == D('33000')


def test_pending_event_after_normal_briefing_needs_no_new_price(away):
    ctx,_,_,module=away
    row=saved(away)
    assert module.current(ctx.db,ctx.user,NOW)
    event=ctx.db.scalar(select(MiraWorldEvent))
    ctx.db.add(MiraWorldEvent(kind=event.kind,title='Invented unpriced report',starts_at=NOW+timedelta(hours=1),
        tags=event.tags,source_urls=[],moves_json=[]));ctx.db.flush()
    value=module.make_briefing(ctx.db,ctx.user,module.briefing_since(ctx.db,ctx.user,NOW+timedelta(hours=5)),NOW+timedelta(hours=5))
    assert value is not None and value.facts['pending']
    assert module.save_briefing(ctx.db,ctx.user,value) is not None
    assert module.save_briefing(ctx.db,ctx.user,value) is None
    assert row.shown_at is not None


@pytest.mark.parametrize('hours,sector,expected',[(49,'it_tech',False),(1,'energy',False),(1,'it_tech',True)])
def test_pending_event_must_be_recent_and_touch_owned_sector(away,hours,sector,expected):
    ctx,_,_,_=away
    event=ctx.db.scalar(select(MiraWorldEvent)); event.starts_at=NOW-timedelta(hours=hours)
    event.tags=[dict(kind='sector',key=sector,main=True,foreign=False)]
    event.moves_json=[];ctx.db.flush()
    result=make(away)
    assert bool(result and result.facts.get('pending')) is expected


def test_the_clash_of_a_competing_job_stays_on_screen(away,monkeypatch):
    from contextlib import contextmanager
    from app.scripts import mira_briefings as job
    ctx,funds,folios,module=away
    funds[1].family_key=funds[0].family_key
    ctx.db.add(Transaction(folio_id=folios[0][0].id,import_id=folios[0][1].id,type=T.REDEMPTION,
        date=TODAY-timedelta(days=1),amount=D('5000'),units=D('50'),nav=D('100')))
    ctx.db.flush()
    original=module.save_briefing
    @contextmanager
    def session():
        yield ctx.db
    def racing_save(db,user,value):
        if value is not None and value.facts.get('clash'):
            # A competing job saved the same clash one minute ago.
            original(db,user,replace(value,until=NOW-timedelta(minutes=1)))
        return original(db,user,value)
    monkeypatch.setattr(job,'SessionLocal',session)
    monkeypatch.setattr(job,'score_yesterday',lambda *a,**kw:0)
    monkeypatch.setattr(job,'save_briefing',racing_save)
    monkeypatch.setattr(ctx.db,'commit',lambda:None)
    job.main(now=NOW)
    result=module.current(ctx.db,ctx.user,NOW)
    assert result is not None
    shown=next(r for r in ctx.db.scalars(select(MiraBriefing)) if str(r.id)==result.id)
    assert shown.facts_json.get('clash')
    assert len([r for r in ctx.db.scalars(select(MiraBriefing)) if r.text_encrypted])==1


def test_unmatched_reversal_is_not_silently_discarded(replay):
    tx(replay,T.PURCHASE,date(2026,1,5),'10000','100')
    tx(replay,T.REVERSAL,date(2026,1,6),'1000','10')
    price(replay,date(2026,1,5),'100');price(replay,TODAY,'200')
    result=calculate(replay)
    assert result.you is None and result.missing


def test_pending_news_already_in_affected_fund_price_is_not_shown(away):
    ctx,funds,folios,module=away
    tx=ctx.db.scalar(select(Transaction).where(Transaction.folio_id==folios[1][0].id))
    tx.amount*=100;tx.units*=100
    ctx.db.add(NavHistory(scheme_id=funds[0].id,date=TODAY+timedelta(days=1),nav=D('100')))
    event=ctx.db.scalar(select(MiraWorldEvent));event.starts_at=NOW-timedelta(hours=1)
    ctx.db.flush()
    # The much larger unrelated fund still has yesterday's price.
    result=module.make_briefing(ctx.db,ctx.user,SINCE,NOW+timedelta(days=1))
    assert result is None


def test_seen_pending_event_does_not_hide_a_new_one(away):
    from uuid import UUID
    ctx,_,_,module=away
    old=ctx.db.scalar(select(MiraWorldEvent));old.starts_at=NOW-timedelta(hours=1)
    ctx.db.flush()
    assert saved(away) is not None
    new=MiraWorldEvent(id=UUID(int=1),kind=old.kind,title='Invented second pending event',
        starts_at=NOW+timedelta(hours=1),tags=old.tags,source_urls=[],moves_json=[])
    ctx.db.add(new);ctx.db.flush()
    result=module.make_briefing(ctx.db,ctx.user,SINCE,NOW+timedelta(hours=2))
    assert result is not None and result.facts['event_id']==str(new.id)
    assert module.save_briefing(ctx.db,ctx.user,result) is not None


def test_shown_cutoff_also_clamps_the_ten_day_window(away):
    ctx,_,_,module=away
    row=saved(away)
    row.until=SINCE;row.shown_at=SINCE
    row.facts_json={**row.facts_json,'nav_as_of':'2026-12-01'}
    ctx.db.scalar(select(MiraWorldEvent)).starts_at=datetime(2026,12,10,11,tzinfo=timezone.utc)
    ctx.db.flush()
    # Since is advanced to 28 December by the shown row. A 10 December
    # event must not re-enter through the caller's older start date.
    assert module.make_briefing(ctx.db,ctx.user,NOW-timedelta(days=30),NOW) is None


def test_a_debit_that_slips_into_the_next_month_is_still_its_own_instalment(replay):
    days=[date(2026,1,30),date(2026,3,2),*(date(2026,m,30) for m in range(3,12))]
    for n,on in enumerate(days):
        tx(replay,T.PURCHASE_SIP,on,'1000','10'); price(replay,on,'100')
    price(replay,TODAY,'200')
    result=calculate(replay)
    assert (result.you,result.other,result.difference)==(D('22000'),D('22000'),D('0'))


def test_a_slipped_debit_and_a_raised_amount(replay):
    for on in [date(2026,1,30),date(2026,3,2),*(date(2026,m,30) for m in range(3,12))]:
        raised=on>=date(2026,7,1)
        tx(replay,T.PURCHASE_SIP,on,'2000' if raised else '1000','20' if raised else '10'); price(replay,on,'100')
    price(replay,TODAY,'200')
    result=calculate(replay)                  # 5 instalments of 1,000 more, doubled in value
    assert result.other_paid_in==D('11000') and result.paid_in==D('16000')
    assert (result.you,result.other,result.difference)==(D('32000'),D('27000'),D('5000'))


def test_a_two_month_pause_with_a_new_day_is_one_sip(replay):
    for month in (1,2,3,5,6,7,8,9,10,11,12):
        on=date(2026,month,5 if month<4 else 20)
        tx(replay,T.PURCHASE_SIP,on,'1000','10'); price(replay,on,'100')
    price(replay,TODAY,'200')
    result=calculate(replay)
    assert result.paid_in==result.other_paid_in==D('11000') and result.difference==0


@pytest.mark.parametrize('days,every,expected,extra',[
    ([(1,30),(3,2),(3,30)],1,[0,1,2],0), ([(1,22),(2,5),(3,5)],1,[0,1,2],0), ([(1,5),(1,28),(2,28)],1,[0,1],1),
    ([(1,30),(5,2),(7,30)],3,[0,3,6],0), ([(1,5),(3,5)],1,[0,2],0)])
def test_which_instalment_a_payment_is(days,every,expected,extra):
    from app.services.mira.second_you import _by_slot
    payments=[NS(date=date(2026,m,d)) for m,d in days]
    slots,rest=_by_slot(payments,payments[0].date,every)
    assert sorted(slots)==expected and len(rest)==extra


def test_foreign_share_counts_a_fund_two_people_hold(monkeypatch):
    from app.models.enums import AssetType
    from app.services.mira.detective import recipes
    async def scope(*a,**k): return None
    monkeypatch.setattr(recipes,'compute_disclosure_scope',scope)
    monkeypatch.setattr(recipes,'build_lookthrough_table',lambda _:NS(rows=[NS(asset_type=AssetType.EQUITY_INTERNATIONAL,exposure_pct=D('60'),
        contributing_funds=[NS(scheme_id='a',stock_weight_pct=D('60'))])]))
    monkeypatch.setattr(recipes,'group_for',lambda category,name:'international' if category=='fof' else 'equity')
    def row(sid,value,category='flexi'): return NS(scheme_id=sid,current_value=value,sebi_category=category,scheme_name=sid)
    share=recipes._foreign_share(NS(db=None),NS(member_ids=()),[row('a','500000'),row('a','500000'),row('b','100','fof')])
    assert D('59.9')<share<D('60.1')


def test_everything_bought_after_the_newest_price_is_said_not_a_crash(replay):
    ctx,funds,folios=replay[:3]
    for index in (0,1):
        tx(replay,T.PURCHASE,TODAY,'1000','10',index)
        price(replay,TODAY-timedelta(days=1),'100',index)
    from app.services.mira.second_you import second_you
    result=second_you(ctx,None)
    assert result.you is None and result.missing


@pytest.mark.parametrize('days,stops',[((5,5),False),((5,20),False),((5,5),True)])
def test_two_equal_sips_are_two_sips(replay,days,stops):
    ctx,funds,folios=replay
    folio,imported=folios[0]
    price_days=set()
    for month in (1,2,3,4):
        for n,day in enumerate(days):
            if stops and n and month>1:
                continue                      # the second one was paid only once
            on=date(2026,month,day);price_days.add(on)
            ctx.db.add(Transaction(folio_id=folio.id,import_id=imported.id,type=T.PURCHASE_SIP,date=on,amount=D('1000'),units=D('10'),nav=D('100'),occurrence=n+1 if days[0]==days[1] else 1))
    ctx.db.flush()
    for on in sorted(price_days): price(replay,on,'100')
    price(replay,date(2026,4,30),'110')
    result=calculate((replace(ctx,today=date(2026,4,30)),funds,folios))
    if stops:
        assert (result.you, result.cash, result.other) == (D('8500'), D('3000'), D('8800'))      # 50 units and 3,000 kept, against 80 units
    else:
        assert (result.you,result.other,result.paid_in,result.other_paid_in)==(D('8800'),D('8800'),D('8000'),D('8000'))


def test_a_new_clash_does_not_bury_one_that_waits(away,monkeypatch):
    ctx,funds,_,module=away
    _clash(away)
    first=saved(away)
    from app.services.mira import family_clash
    found=family_clash.find_clashes(ctx.db,ctx.user,TODAY)[0]
    other=replace(found,facts={**found.facts,'sale_id':'another sale'})
    monkeypatch.setattr(family_clash,'find_clashes',lambda *a:[other,found])
    assert module.make_briefing(ctx.db,ctx.user,SINCE,NOW+timedelta(hours=8)) is None
    assert module.current(ctx.db,ctx.user,NOW+timedelta(hours=9)).id==str(first.id)
