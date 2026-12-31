from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS
from uuid import uuid4

import pytest
from sqlalchemy import event, select

from app.models.enums import TransactionType, AssetType
from app.models.mira import MiraWorldEvent
from app.models.reference import NavHistory, Scheme, SchemeHolding
from app.models.transaction import Transaction
from app.services.mira.detective.checks import event_precedes_move, fund_verdict
from app.services.mira.detective.confidence import confidence
from app.services.mira.detective.models import Guess, Subject
from app.services.mira.detective.recipes import investigate
from test_detective_recipes import falling, run, prices, save_investigation
from test_money_map import money_family, offline, TODAY, build


@pytest.mark.parametrize('moved,similar,want', [('-3', '-4', 'x'), ('-3','-2.5','ok'), ('3','2.5','ok'), ('0','2','x')])
def test_fund_direction(moved, similar, want):
    assert fund_verdict(D(moved), D(similar)) == want


def test_confidence_groups_sectors_and_ignores_money():
    guesses = [Guess('guess.sector','x',{})] * 5 + [Guess('guess.money','x',{})]
    assert confidence(guesses, event_before=True) == 50
    assert confidence(guesses + [Guess('guess.fund','ok',{})]) == 50


@pytest.mark.parametrize('day,hour,foreign,want', [(28,9,False,False),(28,10,False,False),(28,11,False,True),
    (29,5,False,True),(29,10,False,True),(29,11,False,False),(29,2,True,True),(29,5,True,False)])
def test_event_window_is_after_start_close_through_end_close(day,hour,foreign,want):
    item = NS(starts_at=datetime(2026,12,day,hour,tzinfo=timezone.utc),main_tags=({'foreign':foreign},))
    assert event_precedes_move(item, TODAY, since=TODAY-timedelta(days=1)) is want


def test_weekend_news_qualifies_on_next_price_day():
    item=NS(starts_at=datetime(2026,12,27,8,tzinfo=timezone.utc),main_tags=())
    assert event_precedes_move(item,date(2026,12,28),since=date(2026,12,24))


def test_reports_require_own_matching_move(falling):
    ctx,_,_=falling
    row=ctx.db.scalar(select(MiraWorldEvent))
    row.moves_json=[{**row.moves_json[0], 'change_pct':'4'}]
    ctx.db.flush()
    result=run(falling)
    assert result.guesses[2].evidence['reports']==0
    assert not result.event_before and result.sure_pct==70


def test_no_ok_guess_never_fairly_sure(falling):
    ctx,funds,_=falling
    ctx.db.get(NavHistory,(funds[0].id,TODAY)).nav=D('100')
    ctx.db.flush()
    result=run(falling)
    assert result.noticed=='sure.none' and result.sure_pct<=50
    assert not any(g.text=='guess.money' for g in result.guesses)


def test_unusual_requires_half_point_gap(falling):
    ctx,funds,_=falling
    ctx.db.get(NavHistory,(funds[1].id,TODAY)).nav=D('97.4')
    ctx.db.flush()
    assert run(falling).noticed=='explain.why_moved.together'


def test_sector_question_skips_weight_rule(falling,monkeypatch):
    for row in falling[0].db.scalars(select(SchemeHolding).where(SchemeHolding.isin.is_not(None))):
        row.pct_to_nav = D('2')
    falling[0].db.flush()
    result=investigate(falling[0],Subject(kind='sector',sector='it_tech'))
    assert next(g for g in result.guesses if g.text=='guess.sector').verdict=='ok'


def test_market_hours_news_is_in_prices(falling):
    ctx,_,_=falling
    ctx.db.scalar(select(MiraWorldEvent)).starts_at=datetime(2026,12,29,6,tzinfo=timezone.utc)
    ctx.db.flush()
    result=run(falling)
    assert result.guesses[2].evidence['reports']==9
    assert 'open.not_in_prices' not in result.open_points


def test_old_news_is_not_mislabeled_as_pending(falling):
    ctx,_,_=falling
    ctx.db.scalar(select(MiraWorldEvent)).starts_at=datetime(2026,12,27,6,tzinfo=timezone.utc)
    ctx.db.flush()
    result=run(falling)
    assert result.guesses[2].evidence['reports']==0
    assert 'open.not_in_prices' not in result.open_points


def test_switch_money_matches_change_explained(falling):
    from app.services.mira.skills.portfolio import change_explained, ChangeExplainedIn
    ctx,_,folios=falling
    folio,imported=folios[0]
    ctx.db.add(Transaction(folio_id=folio.id,import_id=imported.id,type=TransactionType.SWITCH_OUT,
        date=TODAY,amount=D('194'),units=D('2'),nav=D('97')))
    ctx.db.flush()
    page=change_explained(ctx,ChangeExplainedIn())
    assert investigate(ctx,Subject(kind='total')).facts['new_money']==next(f.value for f in page.figures if f.key=='new_money')==0


def test_one_time_purchase_does_not_prove_sip(money_family):
    ctx,funds,_=money_family
    result=investigate(ctx,Subject(kind='sip',scheme_id=funds[0].id,usual_date=date(2026,12,27),member_id=ctx.member_ids[0]))
    assert result.guesses[0].verdict=='q'


def test_sip_family_with_two_owners_stays_open(money_family):
    ctx,funds,folios=money_family
    folio,_=folios[1]
    folio.scheme_id=funds[0].id
    ctx.db.scalar(select(Transaction).where(Transaction.folio_id==folios[0][0].id)).type=TransactionType.PURCHASE_SIP
    ctx.db.flush()
    result=investigate(ctx,Subject(kind='sip',scheme_id=funds[0].id,usual_date=date(2026,12,27)))
    assert result.guesses[0].verdict=='q'
    assert 'ask.which_person' in result.open_points
    assert investigate(ctx,Subject(kind='sip',scheme_id=funds[0].id,usual_date=date(2026,12,27),member_id=ctx.member_ids[1])).guesses[0].verdict=='q'


def test_peer_price_query_count_is_constant(falling):
    from app.services.mira.detective.prices import similar_move
    ctx,funds,_=falling
    def count():
        statements=[]
        def capture(conn,cursor,statement,*args):
            if 'nav_history.nav' in statement: statements.append(statement)
        event.listen(ctx.db.bind,'before_cursor_execute',capture)
        try: similar_move(ctx.db,funds[0],TODAY-timedelta(days=1),TODAY)
        finally: event.remove(ctx.db.bind,'before_cursor_execute',capture)
        return len(statements)
    five=count()
    for i in range(5,50):
        scheme=Scheme(name=f'Invented Peer {i} Growth',amc_name='Invented AMC',sebi_category=funds[0].sebi_category,
            plan_type='direct',option_kind='growth',family_key=f'peer-{i}')
        ctx.db.add(scheme); ctx.db.flush(); prices(ctx.db,scheme)
    ctx.db.flush()
    assert count()==five==1


def test_money_map_sums_repeated_foreign_names(money_family):
    ctx,_,_=money_family
    row=ctx.db.scalar(select(SchemeHolding).where(SchemeHolding.isin=='SYN000000000'))
    row.isin=None; row.asset_type=AssetType.EQUITY_INTERNATIONAL
    ctx.db.add(SchemeHolding(batch_id=row.batch_id,instrument_name=row.instrument_name,asset_type=row.asset_type,
        market_value=D('1'),pct_to_nav=D('2')))
    ctx.db.flush()
    mapped=build(money_family)
    stock=next(e for e in mapped.companies if e.name==row.instrument_name)
    assert stock.amount==D('1012.193')
    assert stock.share_pct==D('10.12193')
    assert stock.parts[0].foreign_amount==D('1012.193')
    import asyncio
    from app.services.analytics.lookthrough import build_lookthrough_table,compute_disclosure_scope
    from app.services.dashboard.holdings import compute_holdings
    holdings=asyncio.run(compute_holdings(ctx.db,ctx.member_ids,stored_only=True))
    page=build_lookthrough_table(asyncio.run(compute_disclosure_scope(ctx.db,ctx.member_ids,holdings=holdings)))
    assert stock.amount==sum((r.exposure_value for r in page.rows if r.instrument_name==stock.name),D('0'))


@pytest.mark.parametrize('category',[False,True])
def test_overlapping_tags_never_double_count(money_family,category):
    from app.services.mira.money_map import touches
    from app.services.mira.world.events import WorldEvent
    mapped=build(money_family)
    sector=mapped.sectors[0]
    other=next(e for e in mapped.funds if e.kind=='fund_category' and money_family[1][0].name in e.through) if category else mapped.companies[0]
    tags=tuple(dict(kind=e.kind,key=e.key,main=True) for e in (sector,other))
    touch=touches(WorldEvent(uuid4(),'sector','Invented',datetime.now(timezone.utc),(),tags,()),mapped)
    assert touch.amount==(D('9100') if category else sector.amount)
    assert touch.share_pct<=100


def test_foreign_and_indian_moves_do_not_cross(money_family):
    from app.services.mira.money_map import touches
    from app.services.mira.world.events import WorldEvent
    from app.services.mira.world.moves import Move
    ctx,_,_=money_family
    ctx.db.scalar(select(SchemeHolding).where(SchemeHolding.isin=='SYN000000001')).asset_type=AssetType.EQUITY_INTERNATIONAL
    ctx.db.flush()
    tags=tuple(dict(kind='sector',key='it_tech',foreign=f,main=True) for f in (False,True))
    moves=(Move('Invented Indian',D('-1'),TODAY,'sector:it_tech'),Move('US index funds',D('-3'),TODAY,'sector:it_tech'))
    touch=touches(WorldEvent(uuid4(),'sector','Invented',datetime.now(timezone.utc),moves,tags,()),build(money_family))
    assert touch.amount==D('6290.193')
    assert touch.change_rupees==D('-81.10193')


def test_world_price_queries_are_batched(falling):
    from app.services.mira.world.moves import moves_for, IndexFund
    ctx,funds,_=falling
    indexes=tuple(IndexFund(f.id,f.name,False,frozenset({('sector','it_tech')})) for f in ctx.db.scalars(select(Scheme)))
    statements=[]
    def capture(conn,cursor,statement,*args):
        if 'nav_history.nav' in statement: statements.append(statement)
    event.listen(ctx.db.bind,'before_cursor_execute',capture)
    try:
        moves=moves_for(ctx.db,[dict(kind='sector',key='it_tech'),dict(kind='rates_macro',key='rates')],TODAY,funds=indexes)
    finally: event.remove(ctx.db.bind,'before_cursor_execute',capture)
    assert moves and len(statements)==1


def test_fund_recipe_reads_all_required_prices_together(falling):
    ctx,_,_=falling
    statements=[]
    def capture(conn,cursor,statement,*args):
        if 'nav_history.nav' in statement and 'nav_history.date IN' in statement: statements.append(statement)
    event.listen(ctx.db.bind,'before_cursor_execute',capture)
    try: result=run(falling)
    finally: event.remove(ctx.db.bind,'before_cursor_execute',capture)
    assert result.as_of==TODAY and len(statements)==1


def test_gold_allocation_keeps_direct_gold_beside_funds():
    from app.services.mira.money_map import _positions
    sid=uuid4()
    row=NS(scheme_id=str(sid),scheme_name='Invented Gold Fund')
    amounts={('fund',str(sid)):('Invented Gold Fund',D('1000'),D('66.67'),('Invented Gold Fund',),D('0')),
        ('asset_class','gold_silver'):('Gold',D('1500'),D('100'),('Invented Gold Fund',),D('0'))}
    positions=_positions([(row,D('1000'))],NS(rows=[]),{}, {},amounts)
    assert sum((p.amount for p in positions if ('asset_class','gold_silver') in p.tags),D('0'))==D('1500')


def test_fund_touch_includes_foreign_holdings_at_the_funds_own_move(money_family):
    from app.services.mira.money_map import touches
    from app.services.mira.world.events import WorldEvent
    from app.services.mira.world.moves import Move
    ctx,funds,_=money_family
    for row in ctx.db.scalars(select(SchemeHolding).where(SchemeHolding.isin.is_not(None))):
        row.asset_type=AssetType.EQUITY_INTERNATIONAL
    ctx.db.flush()
    tag=dict(kind='fund',key=str(funds[0].id),main=True)
    item=WorldEvent(uuid4(),'market','Invented',datetime.now(timezone.utc),
        (Move(funds[0].name,D('-2'),TODAY,f'fund:{funds[0].id}'),),(tag,),())
    touch=touches(item,build(money_family))
    assert touch.amount==D('9100') and touch.change_rupees==D('-182')
