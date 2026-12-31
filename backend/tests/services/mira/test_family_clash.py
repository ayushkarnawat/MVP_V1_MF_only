from datetime import date,datetime,timedelta,timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import select

from app.models.enums import TransactionType as T,Relationship
from app.models.mira import MiraBriefing
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember,User
from test_money_map import money_family,offline,TODAY


@pytest.fixture
def opposite(money_family,monkeypatch):
    ctx,funds,folios=money_family
    funds[1].family_key=funds[0].family_key
    folio,imported=folios[0]
    ctx.db.add(Transaction(folio_id=folio.id,import_id=imported.id,type=T.REDEMPTION,date=TODAY-timedelta(days=1),
        amount=D('5000'),units=D('50'),nav=D('100')))
    ctx.db.flush()
    async def forbidden(*a,**kw): raise AssertionError('Fetcher forbidden')
    monkeypatch.setattr('app.services.dashboard.nav._fetch_nav_history_uncached',forbidden)
    return ctx,funds,folios


def find(family):
    from app.services.mira.family_clash import find_clashes
    ctx,_,_=family
    return find_clashes(ctx.db,ctx.user,TODAY)


def test_clash_needs_both_members_visible(opposite):
    ctx,_,_=opposite
    assert len(find(opposite))==1
    other=User(phone_number='+919000000071',created_at=datetime.now(timezone.utc));ctx.db.add(other);ctx.db.flush()
    ctx.db.get(HouseholdMember,ctx.member_ids[1]).user_id=other.id;ctx.db.flush()
    assert find(opposite)==[]


def test_child_folio_is_never_in_a_clash(opposite):
    opposite[0].db.get(HouseholdMember,opposite[0].member_ids[1]).relationship=Relationship.CHILD
    opposite[0].db.flush()
    assert find(opposite)==[]


def test_clash_cost_is_whatif_tax_plus_exit_load(opposite,monkeypatch):
    from app.services.mira import family_clash as module
    from app.services.tax.whatif_exit_load import ExitLoadRule
    monkeypatch.setattr(module,'run_whatif',lambda db,request:NS(withheld=None,costs=NS(tax_total='3744',exit_load='1500')))
    monkeypatch.setattr(module,'exit_load_for',lambda *a:ExitLoadRule(D('1'),365))
    result=find(opposite)[0]
    assert result.tax==D('3744') and result.exit_load==D('1500') and result.cost==D('5244')


def test_unknown_clash_cost_is_not_zero(opposite):
    result=find(opposite)[0]
    assert result.cost is None and result.missing


def test_regular_and_direct_of_one_fund_count_as_the_same_fund(opposite):
    opposite[1][1].plan_type='regular';opposite[1][1].option_kind='idcw_payout';opposite[0].db.flush()
    assert len(find(opposite))==1


def test_same_person_buy_and_sale_is_no_clash(opposite):
    ctx,_,folios=opposite
    folios[1][0].household_member_id=ctx.member_ids[0];ctx.db.flush()
    assert find(opposite)==[]


def test_clash_outside_60_days_is_ignored(opposite):
    ctx,_,_=opposite
    tx=ctx.db.scalar(select(Transaction).where(Transaction.type==T.REDEMPTION))
    tx.date=TODAY-timedelta(days=61);ctx.db.flush()
    assert find(opposite)==[]


def test_both_right_silences_the_pair(opposite):
    from app.api.mira.reactions import react,ReactionIn
    ctx,_,_=opposite
    found=find(opposite)[0]
    now=datetime.combine(TODAY,datetime.min.time(),timezone.utc)
    row=MiraBriefing(user_id=ctx.user.id,since=now,until=now,facts_json=found.facts)
    ctx.db.add(row);ctx.db.flush()
    react(ctx.db,ctx.user,ReactionIn(target='briefing',id=row.id,value='both_right'),now)
    assert find(opposite)==[]
    reversed_pair={**row.facts_json['clash'],'members':list(reversed(row.facts_json['clash']['members']))}
    row.facts_json={'clash':reversed_pair};ctx.db.flush()
    assert find(opposite)==[]
    react(ctx.db,ctx.user,ReactionIn(target='briefing',id=row.id,value='undo'),now)
    assert len(find(opposite))==1


def test_both_right_expires_after_a_year(opposite):
    ctx,_,_=opposite
    found=find(opposite)[0]
    now=datetime.combine(TODAY-timedelta(days=367),datetime.min.time(),timezone.utc)
    ctx.db.add(MiraBriefing(user_id=ctx.user.id,since=now,until=now,reaction='both_right',facts_json=found.facts));ctx.db.flush()
    assert len(find(opposite))==1


def test_sale_is_excluded_from_its_own_whatif(opposite,monkeypatch):
    from app.services.mira import family_clash as module
    monkeypatch.setattr(module,'exit_load_for',lambda *a:'none')
    def page(db,request):
        # The historical sale must not deplete the lots being costed a second time.
        rows=db.scalars(select(Transaction).where(Transaction.folio_id==opposite[2][0][0].id)).all()
        assert all(t.type!=T.REDEMPTION for t in rows)
        return NS(withheld=None,costs=NS(tax_total='10',exit_load='0'))
    monkeypatch.setattr(module,'run_whatif',page)
    assert find(opposite)[0].cost==D('10')
    assert opposite[0].db.scalar(select(Transaction).where(Transaction.type==T.REDEMPTION)) is not None
