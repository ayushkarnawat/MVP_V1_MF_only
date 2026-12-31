from datetime import date
from decimal import Decimal as D

import pytest
from sqlalchemy import delete, event, select

from app.models.enums import TransactionType as T
from app.models.reference import NavHistory
from app.models.transaction import Transaction
from app.services.mira.errors import MiraError
from test_money_map import money_family, offline, TODAY


@pytest.fixture
def replay(money_family,monkeypatch):
    ctx,funds,folios=money_family
    ctx.db.execute(delete(Transaction));ctx.db.execute(delete(NavHistory));ctx.db.flush()
    async def forbidden(*a,**kw): raise AssertionError('Fetcher forbidden')
    monkeypatch.setattr('app.services.dashboard.nav._fetch_nav_history_uncached',forbidden)
    return ctx,funds,folios


def tx(family,kind,on,amount,units,index=0):
    ctx,_,folios=family
    folio,imported=folios[index]
    ctx.db.add(Transaction(folio_id=folio.id,import_id=imported.id,type=kind,date=on,amount=D(amount),units=D(units),nav=D(amount)/D(units)))
    ctx.db.flush()


def price(family,on,value,index=0):
    ctx,funds,_=family
    ctx.db.add(NavHistory(scheme_id=funds[index].id,date=on,nav=D(value)));ctx.db.flush()


def calculate(family):
    from app.services.mira.second_you import second_you
    ctx,_,_=family
    return second_you(ctx,ctx.member_ids[0])


def balance(result):
    assert result.paid_in+result.cash==result.other_paid_in+result.other_cash
    assert sum((d.amount for d in result.decisions),D('0'))==result.difference


def test_no_decisions_gives_zero_and_a_kind_line(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    price(replay,date(2026,12,1),'100');price(replay,TODAY,'110')
    result=calculate(replay)
    assert result.you==result.other==D('11000') and result.difference==0
    assert result.message_key=='second_you.none'
    balance(result)


def test_good_decision_counts_as_plus(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    tx(replay,T.REDEMPTION,date(2026,12,10),'6000','50')
    price(replay,date(2026,12,1),'100');price(replay,date(2026,12,10),'120');price(replay,TODAY,'80')
    result=calculate(replay)
    assert result.you==D('10000') and result.other==D('8000') and result.difference==D('2000')
    assert result.decisions[0].amount==D('2000')
    balance(result)


def test_decisions_add_up_to_the_difference(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    price(replay,date(2026,12,1),'100')
    for day,nav in ((4,'90'),(8,'110'),(12,'120'),(16,'80')):
        tx(replay,T.REDEMPTION,date(2026,12,day),str(D(nav)*10),'10')
        price(replay,date(2026,12,day),nav)
    price(replay,TODAY,'105')
    result=calculate(replay)
    assert len(result.decisions)==3 and result.decisions[-1].kind=='others'
    assert result.difference==D('-200')
    assert [d.amount for d in result.decisions]==[D('-250'),D('-150'),D('200')]
    assert (result.you,result.other,result.cash)==(D('10300'),D('10500'),D('4000'))
    balance(result)


def test_sip_keeps_first_amount_and_balances_cash(replay):
    from dataclasses import replace
    ctx,_,_=replay
    ctx=replace(ctx,today=date(2026,3,31));replay=(ctx,replay[1],replay[2])
    for month,amount,units in ((1,'1000','10'),(2,'2000','20'),(3,'2000','20')):
        tx(replay,T.PURCHASE_SIP,date(2026,month,5),amount,units)
        price(replay,date(2026,month,5),'100')
    price(replay,date(2026,3,31),'110')
    result=calculate(replay)
    assert result.you==D('5500') and result.other==D('5300')
    assert result.other_paid_in==D('3000') and result.other_cash==D('2000')
    balance(result)


def test_sip_uses_next_price_day_if_closed(replay):
    from dataclasses import replace
    ctx,_,_=replay;ctx=replace(ctx,today=date(2026,3,31));replay=(ctx,replay[1],replay[2])
    for month in (1,2,3):
        tx(replay,T.PURCHASE_SIP,date(2026,month,5),'1000','10')
        price(replay,date(2026,month,6),'100')
    price(replay,date(2026,3,31),'110')
    result=calculate(replay)
    assert result.other_paid_in==D('3000') and result.difference==0
    balance(result)


def test_statement_gap_is_said(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    price(replay,date(2026,12,1),'100');price(replay,TODAY,'110')
    folio,_=replay[2][0];folio.has_coverage_gap=True;replay[0].db.flush()
    result=calculate(replay)
    assert result.you is None and result.missing


def test_closed_fund_without_successor_is_open(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    price(replay,date(2026,12,1),'100');price(replay,TODAY,'110')
    replay[1][0].is_active=False;replay[0].db.flush()
    assert calculate(replay).you is None


def test_second_you_never_appears_in_a_briefing(replay):
    from app.services.mira.registry import all_skills
    entry=next(s for s in all_skills() if s.key=='portfolio.second_you')
    assert 'only when asked' in entry.covers
    from app.services.mira.briefing import make_briefing
    from datetime import datetime,timezone
    from unittest.mock import patch
    from types import SimpleNamespace
    with patch('app.services.mira.briefing.load_status',return_value=SimpleNamespace(enabled=True,consent={'mira':'given'},popup=True,language='en')):
        assert make_briefing(replay[0].db,replay[0].user,datetime(2026,12,28,tzinfo=timezone.utc),datetime(2026,12,29,tzinfo=timezone.utc)) is None


def test_second_you_other_household_is_not_found(replay):
    from app.services.mira.second_you import second_you
    from uuid import uuid4
    with pytest.raises(MiraError) as error: second_you(replay[0],uuid4())
    assert error.value.status_code==404


def test_second_you_has_at_most_60_rupee_points_and_no_writes(replay):
    tx(replay,T.PURCHASE,date(2026,9,1),'10000','100')
    from datetime import timedelta
    for n in range(100): price(replay,date(2026,9,1)+timedelta(days=n),'110')
    writes=[]
    def capture(conn,cursor,statement,*args):
        if statement.lstrip().split()[0] in {'INSERT','UPDATE','DELETE'}: writes.append(statement)
    event.listen(replay[0].db.bind,'before_cursor_execute',capture)
    try: result=calculate(replay)
    finally: event.remove(replay[0].db.bind,'before_cursor_execute',capture)
    assert len(result.points)<=60 and D(result.points[-1].y)==D('11000')
    assert not writes and not replay[0].db.dirty
    balance(result)


def test_skill_returns_figures_and_sheet_action(replay):
    from app.services.mira.skills.second_you import compare
    from app.services.mira.skills.base import MemberIn
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    price(replay,date(2026,12,1),'100');price(replay,TODAY,'110')
    result=compare(replay[0],MemberIn(member_id=replay[0].member_ids[0]))
    assert {f.key:f.value for f in result.figures}=={'you':D('11000'),'other_you':D('11000'),'difference':D('0'),'gap_magnitude':D('0')}
    assert result.next[-1].items[0].do.sheet=='second_you'


def test_family_adds_up_only_visible_members(replay):
    from app.services.mira.second_you import second_you
    from app.models.enums import Relationship
    from app.models.user import HouseholdMember
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    price(replay,date(2026,12,1),'100');price(replay,TODAY,'110')
    tx(replay,T.PURCHASE,date(2026,12,1),'20000','200',1)
    price(replay,date(2026,12,1),'100',1);price(replay,TODAY,'120',1)
    result=second_you(replay[0],None)
    assert result.you==D('35000') and result.difference==0
    balance(result)
    replay[0].db.get(HouseholdMember,replay[0].member_ids[1]).relationship=Relationship.CHILD;replay[0].db.flush()
    assert second_you(replay[0],None).you==D('11000')


def test_unexplained_change_is_open_not_hidden_in_other_decisions(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    tx(replay,T.GIFT_OUT,date(2026,12,5),'2000','20')
    tx(replay,T.REDEMPTION,date(2026,12,10),'1000','10')
    for on,nav in ((date(2026,12,1),'100'),(date(2026,12,5),'100'),(date(2026,12,10),'100'),(TODAY,'110')):
        price(replay,on,nav)
    result=calculate(replay)
    assert result.you is None and result.missing


def test_family_keeps_largest_individual_decisions_and_correct_count(replay):
    from app.services.mira.second_you import second_you
    for index in (0,1):
        tx(replay,T.PURCHASE,date(2026,12,1),'10000','100',index)
        price(replay,date(2026,12,1),'100',index)
        for day,nav in ((4,'90'),(8,'110'),(12,'120'),(16,'80')):
            nav=nav if index==0 else '110'
            tx(replay,T.REDEMPTION,date(2026,12,day),str(D(nav)*10),'10',index)
            price(replay,date(2026,12,day),nav,index)
        price(replay,TODAY,'105',index)
    result=second_you(replay[0],None)
    assert [d.amount for d in result.decisions]==[D('-250'),D('-150'),D('400')]
    assert result.decisions[-1].count==6
    balance(result)


def test_switch_legs_are_one_decision(replay):
    replay[2][1][0].household_member_id=replay[0].member_ids[0]
    replay[0].db.flush()
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    tx(replay,T.SWITCH_OUT,date(2026,12,10),'10000','100')
    tx(replay,T.SWITCH_IN,date(2026,12,11),'10000','100',1)
    price(replay,date(2026,12,1),'100');price(replay,date(2026,12,10),'100');price(replay,TODAY,'80')
    price(replay,date(2026,12,11),'100',1);price(replay,TODAY,'120',1)
    result=calculate(replay)
    assert result.you==D('12000') and result.other==D('8000')
    assert len(result.decisions)==1 and result.decisions[0].kind=='switch' and result.decisions[0].amount==D('4000')
    balance(result)


def test_unpaired_switch_stays_open(replay):
    tx(replay,T.PURCHASE,date(2026,12,1),'10000','100')
    tx(replay,T.SWITCH_OUT,date(2026,12,10),'1000','10')
    price(replay,date(2026,12,1),'100');price(replay,date(2026,12,10),'100');price(replay,TODAY,'110')
    result=calculate(replay)
    assert result.you is None and result.missing
