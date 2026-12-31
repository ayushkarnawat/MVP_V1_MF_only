from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import select

from app.models.enums import TransactionType as T
from app.models.mira import MiraBriefing, MiraMemory, MiraPreference, MiraWorldEvent
from app.models.transaction import Transaction
from test_briefing import away, NOW, SINCE, make, saved
from test_detective_recipes import falling, run
from test_money_map import money_family, offline, TODAY
from test_second_you import replay, tx, price, calculate, balance
from test_family_clash import opposite, find


def test_first_visit_without_text_is_retained(away):
    ctx, _, _, module = away
    assert module.current(ctx.db, ctx.user, NOW) is None
    assert module.utc(ctx.db.get(MiraPreference, ctx.user.id).last_seen_at) == NOW
    markers = list(ctx.db.scalars(select(MiraBriefing)))
    assert len(markers) == 1 and markers[0].text_encrypted is None
    assert module.briefing_since(ctx.db, ctx.user, NOW + timedelta(hours=1)) == SINCE


def test_window_never_repeats_shown_briefing(away):
    ctx, _, _, module = away
    row = saved(away)
    module.current(ctx.db, ctx.user, NOW)
    assert module.briefing_since(ctx.db, ctx.user, NOW + timedelta(hours=1)) >= module.utc(row.until)


def test_newest_text_replaces_older_unseen_text(away):
    ctx, _, _, module = away
    older = saved(away)
    newer = MiraBriefing(user_id=ctx.user.id,since=SINCE,until=NOW+timedelta(minutes=1),
        text_encrypted=older.text_encrypted,facts_json=older.facts_json,shown_at=NOW-timedelta(days=1))
    ctx.db.add(newer)
    ctx.db.flush()
    assert module.current(ctx.db, ctx.user, NOW + timedelta(minutes=2)) is None
    assert older.shown_at is None


@pytest.mark.parametrize('late,opposite', [(True, False), (False, True)])
def test_briefing_never_names_an_impossible_cause(away, late, opposite):
    ctx, _, _, _ = away
    event = ctx.db.scalar(select(MiraWorldEvent))
    if late:
        event.starts_at = NOW - timedelta(hours=1)
    if opposite:
        event.moves_json = [{**event.moves_json[0], 'change_pct': '4'}]
    ctx.db.flush()
    result = make(away)
    assert (result is not None and result.facts['pending'] and 'change' not in result.facts['figures']) if late else result is None


def test_daily_visit_uses_price_known_at_visit(away):
    ctx, _, _, module = away
    # A visit before today's close knew yesterday's NAV, even on today's calendar day.
    morning = datetime(2026, 12, 29, 2, tzinfo=timezone.utc)
    result = module.make_briefing(ctx.db, ctx.user, morning, NOW)
    assert result is not None and result.facts['figures']['change'] == '-27300.00'


def test_same_prices_do_not_make_second_morning_briefing(away):
    ctx, _, _, module = away
    first = saved(away)
    assert module.save_briefing(ctx.db, ctx.user, make(away)) is None
    assert ctx.db.query(MiraBriefing).filter(MiraBriefing.text_encrypted.is_not(None)).count() == 1
    assert first.shown_at is None


def test_job_checks_consent_before_scoring(away, monkeypatch):
    from contextlib import contextmanager
    from app.scripts import mira_briefings as job
    ctx, _, _, _ = away
    @contextmanager
    def session():
        yield ctx.db
    monkeypatch.setattr(job, 'SessionLocal', session)
    monkeypatch.setattr('app.services.mira.briefing.load_status', lambda *a: NS(enabled=False, consent={'mira': None}, popup=True))
    def forbidden(*a, **kw):
        pytest.fail('Disabled person was scored')
    monkeypatch.setattr(job, 'score_yesterday', forbidden)
    monkeypatch.setattr(job, 'make_briefing', forbidden)
    monkeypatch.setattr(ctx.db, 'commit', lambda: None)
    job.main(now=NOW)


@pytest.mark.parametrize('sip', [False, True])
def test_duty_is_paid_equally_in_both_worlds(replay, sip):
    for month in ((10, 11, 12) if sip else (12,)):
        tx(replay, T.PURCHASE_SIP if sip else T.PURCHASE, date(2026, month, 5), '99995', '999.95')
        price(replay, date(2026, month, 5), '100')
    for row in replay[0].db.scalars(select(Transaction)):
        row.stamp_duty = D('5')
    replay[0].db.flush()
    price(replay, TODAY, '110')
    result = calculate(replay)
    assert result.you is not None and result.difference == 0
    balance(result)


def test_dividend_uses_other_world_units(replay):
    tx(replay, T.PURCHASE, date(2026,12,1), '10000', '100')
    tx(replay, T.REDEMPTION, date(2026,12,5), '5000', '50')
    tx(replay, T.DIVIDEND_PAYOUT, date(2026,12,10), '100', '0.0001')
    for day in (1,5,10):
        price(replay, date(2026,12,day), '100')
    price(replay, TODAY, '110')
    result = calculate(replay)
    assert result.you == D('10600') and result.other == D('11200')
    assert result.difference == D('-600')
    balance(result)


def test_switch_with_load_is_one_decision(replay):
    replay[2][1][0].household_member_id = replay[0].member_ids[0]
    replay[0].db.flush()
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    tx(replay,T.SWITCH_OUT,date(2026,12,10),'10000','100')
    tx(replay,T.SWITCH_IN,date(2026,12,11),'9960','99.6',1)
    for index in (0,1):
        price(replay,date(2026,12,1),'100',index)
        price(replay,TODAY,'110',index)
    result=calculate(replay)
    assert result.you == D('10956') and result.other == D('11000')
    assert result.decisions[0].kind == 'switch' and result.difference == D('-44')
    balance(result)


def test_withdrawal_cash_keeps_both_lines_nonnegative(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    tx(replay,T.REDEMPTION,date(2026,12,10),'20000','100')
    price(replay,date(2026,12,1),'100'); price(replay,date(2026,12,10),'200'); price(replay,TODAY,'50')
    result=calculate(replay)
    assert result.you == D('20000') and result.other == D('5000')
    assert all(D(p.y) >= 0 and D(p.y2) >= 0 for p in result.points)
    balance(result)


def test_statement_cutoff_and_empty_family_member(replay):
    from app.services.mira.second_you import second_you
    replay[2][0][0].last_seen_as_of = date(2026,12,8)
    replay[0].db.flush()
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    price(replay,date(2026,12,1),'100');price(replay,date(2026,12,8),'105');price(replay,TODAY,'110')
    result=second_you(replay[0],None)
    assert result.you == D('10500') and result.as_of == date(2026,12,8)


def test_stopped_sip_continues_but_internal_gap_does_not(replay):
    for month in (1,2,4):
        tx(replay,T.PURCHASE_SIP,date(2026,month,5),'1000','10')
    for month in range(1,13):
        price(replay,date(2026,month,5),'100')
    price(replay,TODAY,'110')
    result=calculate(replay)
    assert result.you == D('11300') and result.other_paid_in == D('11000')
    assert any(d.kind == 'stopped' for d in result.decisions)
    balance(result)


def test_unanswered_material_sector_prevents_ruled_out_bonus():
    from app.services.mira.detective.confidence import confidence
    from app.services.mira.detective.models import Guess
    guesses=[Guess('guess.fund','ok',{}),Guess('guess.sector','x',{'weight':D('40')}),
             Guess('guess.sector','q',{'weight':D('20')})]
    assert confidence(guesses) == 30


def test_news_date_is_indian(falling):
    ctx,_,_=falling
    ctx.db.scalar(select(MiraWorldEvent)).starts_at=datetime(2026,12,28,20,tzinfo=timezone.utc)
    ctx.db.flush()
    assert run(falling).news_as_of == TODAY


def test_indian_market_cannot_explain_foreign_fund(falling,monkeypatch):
    from app.services.mira.detective import recipes
    monkeypatch.setattr(recipes,'foreign_sector_weights',lambda *a:{'it_tech':D('70')})
    result=run(falling)
    assert next(g for g in result.guesses if g.text=='guess.market').verdict=='q'


@pytest.mark.parametrize('value', ['change','forget','no'])
def test_memory_edit_and_permanent_delete(away,value):
    from app.api.mira.reactions import react,ReactionIn
    ctx,_,_,_=away
    memory=MiraMemory(user_id=ctx.user.id,text_encrypted='invented',kind='style')
    ctx.db.add(memory);ctx.db.flush()
    before=ctx.db.query(MiraBriefing).count()
    react(ctx.db,ctx.user,ReactionIn(target='memory',id=memory.id,value=value),NOW)
    assert (ctx.db.get(MiraMemory,memory.id) is not None) == (value=='change')
    assert ctx.db.query(MiraBriefing).count()==before


def test_hybrid_class_exposure_uses_only_that_class(money_family,monkeypatch):
    from app.services.mira.money_map import _amounts
    ctx,funds,_=money_family
    holdings=[NS(scheme_id=str(f.id),scheme_name=f.name,current_value='1000',
        amc_name=f.amc_name,sebi_category=f.sebi_category) for f in funds]
    allocation=NS(total_value=D('2000'),classes=[NS(key=key,value=D(total),percentage=D(pct),funds=[
        NS(scheme_id=funds[0].id,name=funds[0].name,value=D(first)),
        NS(scheme_id=funds[1].id,name=funds[1].name,value=D(second))])
        for key,total,pct,first,second in [('debt','500','25','200','300'),('gold','100','5','100','0')]])
    monkeypatch.setattr('app.services.mira.money_map.load_sector_weights',lambda *a:{})
    amounts=_amounts(ctx.db,holdings,NS(rows=[],hide_headlines=False),allocation,TODAY)
    debt=amounts[('rates_macro','rates')][5]
    gold=amounts[('asset_class','gold_silver')][5]
    assert sum((p.amount for p in debt if p.fund==str(funds[0].id)),D('0'))==D('200')
    assert sum((p.amount for p in debt if p.fund==str(funds[1].id)),D('0'))==D('300')
    assert sum((p.amount for p in gold if p.fund==str(funds[0].id)),D('0'))==D('100')
    assert sum((p.amount for p in gold if p.fund==str(funds[1].id)),D('0'))==D('0')


def test_family_sums_daily_lines_before_sampling(replay):
    from app.services.mira.second_you import second_you
    for index, offset in ((0,0),(1,1)):
        tx(replay,T.PURCHASE,date(2026,9,1),'10000','100',index)
        for n in range(120):
            on = date(2026,9,1)+timedelta(days=n)
            if n % 2 == offset or n == 119:
                price(replay,on,str(100+n+index),index)
    result=second_you(replay[0],None)
    assert result.you == D('43900') and len(result.points)==60
    assert result.points[0].x=='2026-09-01' and result.points[-1].x==TODAY.isoformat()
    for point in result.points:
        n=(date.fromisoformat(point.x)-date(2026,9,1)).days
        nav0=100+(n if n%2==0 or n==119 else n-1)
        nav1=0 if n==0 else 101+(n if n%2==1 else n-1)
        assert D(point.y)==D(100*(nav0+nav1))


def test_job_stores_and_shows_clash(opposite,monkeypatch):
    from app.services.mira import briefing
    ctx,_,_=opposite
    ctx.db.add(MiraPreference(user_id=ctx.user.id,last_seen_at=SINCE));ctx.db.flush()
    monkeypatch.setattr(briefing,'load_status',lambda *a:NS(enabled=True,consent={'mira':'given'},popup=True,language='en'))
    facts=briefing.make_briefing(ctx.db,ctx.user,SINCE,NOW)
    assert facts is not None and facts.facts.get('clash')
    row=briefing.save_briefing(ctx.db,ctx.user,facts)
    result=briefing.current(ctx.db,ctx.user,NOW)
    assert result.id==str(row.id) and result.rows
    assert any(i.do.kind=='draft' for i in result.items)
    assert any(i.do.kind=='react' and i.do.value=='both_right' for i in result.items)


@pytest.mark.parametrize('after_days',[0,90])
def test_turn_both_right_silences_displayed_pair_forever(opposite,after_days):
    from app.models.mira import MiraThread,MiraTurn
    from app.api.mira.reactions import react,ReactionIn
    from app.services.mira.family_clash import _silenced
    ctx,_,_=opposite
    clash=find(opposite)[0]
    thread=MiraThread(user_id=ctx.user.id);ctx.db.add(thread);ctx.db.flush()
    turn=MiraTurn(user_id=ctx.user.id,thread_id=thread.id,question_encrypted='invented',language='en',route_step='pattern',created_at=NOW,
        blocks=[b.model_dump(mode='json') for b in clash.blocks('en')])
    ctx.db.add(turn);ctx.db.flush()
    react(ctx.db,ctx.user,ReactionIn(target='turn',id=turn.id,value='both_right'),NOW+timedelta(days=after_days))
    assert find(opposite)==[]
    assert _silenced(ctx.db,ctx.user,TODAY+timedelta(days=730))


def test_six_year_history_matches_portfolio_holdings_and_balances(replay,monkeypatch):
    from app.models.reference import NavHistory
    from app.services.mira.skills.portfolio import total_value, TotalValueIn
    ctx,funds,folios=replay
    failures=[]
    monkeypatch.setattr('app.services.mira.second_you.record_degraded',lambda *a:failures.append(a[1]))
    folios[1][0].household_member_id=ctx.member_ids[0]
    end=date(2026,12,8)
    for folio,_ in folios:
        folio.last_seen_as_of=end
    ctx.db.flush()
    for year in range(2021,2027):
        for month in range(1,13):
            for index,day in ((0,5),(1,7)):
                on=date(year,month,day)
                if index==0 and on>=date(2026,7,1):
                    continue
                tx(replay,T.PURCHASE_SIP,on,'999.95','9.999',index)
    for row in ctx.db.scalars(select(Transaction)):
        row.stamp_duty=D('.05')
    tx(replay,T.REDEMPTION,date(2024,8,10),'2000','20')
    tx(replay,T.SWITCH_OUT,date(2024,6,10),'3000','30')
    tx(replay,T.SWITCH_IN,date(2024,6,11),'2988','29.88',1)
    held=D('519.943')  # 57 persisted instalments, less the 50 units sold/switched.
    tx(replay,T.DIVIDEND_PAYOUT,date(2025,10,1),str(held*2),'.0001')
    start=date(2021,1,5)
    ctx.db.add_all(NavHistory(scheme_id=fund.id,date=start+timedelta(days=n),nav=D('100')+D(n)/100)
        for fund in funds for n in range((end-start).days+1))
    ctx.db.flush()
    result=calculate(replay)
    assert result.you is not None and result.as_of==end, failures
    assert result.you==D('174425') and result.cash==D('9039.89')      # 6,000 less paid in than the other you: still in hand
    assert result.paid_in==D('138000') and result.other_paid_in==D('144000')
    page=total_value(replace(ctx,today=end),TotalValueIn(member_id=ctx.member_ids[0]))
    assert (result.you-result.cash).quantize(D('1'))==page.figures[0].value.quantize(D('1'))
    assert sum(d.count for d in result.decisions)==3
    balance(result)


def test_family_rounds_only_after_adding(replay):
    from app.services.mira.second_you import second_you
    for index in (0,1):
        tx(replay,T.PURCHASE,date(2026,12,1),'100','1',index)
        price(replay,date(2026,12,1),'100',index);price(replay,TODAY,'100.4',index)
    result=second_you(replay[0],None)
    assert result.you==result.other==D('201') and result.points[-1].y=='201'


def test_visit_keeps_the_price_date_actually_known(away):
    from app.models.reference import NavHistory
    ctx,funds,_,module=away
    old=ctx.db.get(MiraPreference,ctx.user.id)
    old.last_seen_at=NOW-timedelta(days=10)
    ctx.db.flush()
    visit=NOW-timedelta(hours=2)
    # Stored prices have not yet reached today's close.
    for fund in funds:
        ctx.db.delete(ctx.db.get(NavHistory,(fund.id,TODAY)))
    ctx.db.flush()
    module.current(ctx.db,ctx.user,visit)
    # Prices arrive afterwards; they must not rewrite what that visit knew.
    ctx.db.add_all(NavHistory(scheme_id=f.id,date=TODAY,nav=D('97') if i==0 else D('100')) for i,f in enumerate(funds))
    ctx.db.flush()
    module.current(ctx.db,ctx.user,visit+timedelta(hours=5))
    result=module.make_briefing(ctx.db,ctx.user,visit,NOW+timedelta(hours=4))
    assert result is not None and result.facts['figures']['change']=='-27300.00'


def test_new_price_in_another_fund_allows_refresh(away):
    from app.models.reference import NavHistory
    ctx,funds,_,module=away
    ctx.db.delete(ctx.db.get(NavHistory,(funds[1].id,TODAY)));ctx.db.flush()
    assert saved(away) is not None
    ctx.db.add(NavHistory(scheme_id=funds[1].id,date=TODAY,nav=D('100')));ctx.db.flush()
    result=module.save_briefing(ctx.db,ctx.user,make(away))
    assert result is not None


def test_foreign_fund_with_unknown_sectors_keeps_indian_market_open(falling):
    from app.models.enums import AssetType
    from app.models.reference import SchemeHolding,StockMaster
    ctx,_,_=falling
    for row in ctx.db.scalars(select(SchemeHolding).where(SchemeHolding.isin.is_not(None))):
        row.asset_type=AssetType.EQUITY_INTERNATIONAL
    for stock in ctx.db.scalars(select(StockMaster)):
        stock.sector=None
    ctx.db.flush()
    result=run(falling)
    assert next(g for g in result.guesses if g.text=='guess.market').verdict=='q'


def test_turn_silences_the_displayed_seller_not_another_seller(opposite):
    from app.models.folio import Folio
    from app.models.user import HouseholdMember
    from app.models.mira import MiraThread,MiraTurn
    from app.api.mira.reactions import react,ReactionIn
    from app.services.mira.family_clash import _pair,_silenced
    ctx,funds,folios=opposite
    shown=find(opposite)[0]
    person=HouseholdMember(user_id=ctx.user.id,name='Invented Third Adult',created_at=NOW)
    ctx.db.add(person);ctx.db.flush()
    folio=Folio(household_member_id=person.id,scheme_id=funds[0].id,folio_number='SYN-THIRD',last_seen_as_of=TODAY)
    ctx.db.add(folio);ctx.db.flush()
    for kind,on,amount,units in ((T.PURCHASE,date(2026,12,1),'10000','100'),(T.REDEMPTION,date(2026,12,20),'5000','50')):
        ctx.db.add(Transaction(folio_id=folio.id,import_id=folios[0][1].id,type=kind,date=on,amount=D(amount),units=D(units),nav=D('100')))
    thread=MiraThread(user_id=ctx.user.id);ctx.db.add(thread);ctx.db.flush()
    turn=MiraTurn(user_id=ctx.user.id,thread_id=thread.id,question_encrypted='invented',language='en',route_step='pattern',
        blocks=[b.model_dump(mode='json') for b in shown.blocks('en')])
    ctx.db.add(turn);ctx.db.flush()
    react(ctx.db,ctx.user,ReactionIn(target='turn',id=turn.id,value='both_right'),NOW)
    assert _silenced(ctx.db,ctx.user,TODAY)=={_pair(shown.facts)}
