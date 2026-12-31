import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import event

from app.models.enums import AssetType, DisclosureBatchStatus, ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeHolding, StockMaster
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError
from app.services.mira.skills.base import SkillContext

TODAY = date(2026, 12, 29)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    import socket
    connect = socket.socket.connect
    def local_only(sock, address):
        if isinstance(address, tuple) and address[0] in {'127.0.0.1', '::1'}:
            return connect(sock, address)  # asyncio's Windows socketpair
        pytest.fail('Network forbidden')
    monkeypatch.setattr(socket.socket, 'connect', local_only)
    monkeypatch.setattr('app.services.admin.degraded.record_degraded', lambda *a: None)


@pytest.fixture
def money_family(db_session):
    db = db_session
    user = User(phone_number='+919000000011', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    members = [HouseholdMember(user_id=user.id, name=f'Invented Member {i}', created_at=datetime.now(timezone.utc)) for i in range(2)]
    funds = [Scheme(name=f'Invented Fund {i} Growth', amc_name='Invented AMC',
                    sebi_category='Equity Scheme - Flexi Cap Fund' if i == 0 else 'Equity Scheme - Large Cap Fund',
                    plan_type='direct', option_kind='growth',
                    family_key=f'invented-{i}') for i in range(2)]
    db.add_all([*members, *funds])
    db.flush()
    folios = []
    for i, (member, fund, units) in enumerate(zip(members, funds, ('91', '9'))):
        folio = Folio(household_member_id=member.id, scheme_id=fund.id, folio_number=f'SYN-{i}', last_seen_as_of=TODAY)
        imported = Import(household_member_id=member.id, status=ImportStatus.IMPORT_SUCCESSFUL, uploaded_at=datetime.now(timezone.utc))
        db.add_all([folio, imported])
        db.flush()
        db.add(Transaction(folio_id=folio.id, import_id=imported.id, date=date(2026, 12, 27),
                           type=TransactionType.PURCHASE, amount=Decimal(units)*100,
                           units=Decimal(units), nav=Decimal('100')))
        folios.append((folio, imported))
        db.add_all([NavHistory(scheme_id=fund.id, date=date(2026, 12, d), nav=Decimal('100')) for d in (28, 29)])
    batch = DisclosureBatch(scheme_id=funds[0].id, amc_name=funds[0].amc_name,
                            as_of_date=date(2026, 11, 30), status=DisclosureBatchStatus.WRITTEN)
    db.add(batch)
    db.flush()
    for i in range(7):
        isin = f'SYN{i:09d}'
        db.add(StockMaster(isin=isin, name=f'Invented Company {i}', sector='Information Technology',
                           source='synthetic', as_of_date=TODAY))
        db.add(SchemeHolding(batch_id=batch.id, instrument_name=f'Invented Company {i}', isin=isin,
                             asset_type=AssetType.EQUITY_DOMESTIC, market_value=Decimal('1'),
                             pct_to_nav=Decimal('9.123') if i == 0 else Decimal('10')))
    db.add(SchemeHolding(batch_id=batch.id, instrument_name='Unread', asset_type=AssetType.OTHER,
                         market_value=Decimal('1'), pct_to_nav=Decimal('30.877')))
    db.flush()
    return SkillContext(db, user, [m.id for m in members], 'Family', TODAY, 'en'), funds, folios


def build(family, member_id=None):
    from app.services.mira.money_map import build_map
    ctx, _, _ = family
    return build_map(ctx.db, ctx.user, member_id, ctx.today)


def test_shares_equal_home_news_for_every_entity_it_keeps(money_family):
    from app.services.dashboard.holdings import compute_holdings
    from app.services.home.allocation import load_allocation
    from app.services.home.context import resolve_scope
    from app.services.home.stored import StoredSection
    from app.services.analytics.lookthrough import build_lookthrough_table, compute_disclosure_scope
    from app.services.news.match import build_watchlist
    ctx, _, _ = money_family
    mapped = build(money_family)
    holdings = asyncio.run(compute_holdings(ctx.db, ctx.member_ids, stored_only=True))
    table = build_lookthrough_table(asyncio.run(compute_disclosure_scope(ctx.db, ctx.member_ids, holdings=holdings)))
    allocation = asyncio.run(load_allocation(ctx.db, ctx.user.id, scope='aggregate',
        household_member_ids=ctx.member_ids, members=[], on=TODAY))
    payload = {'rows': [dict(isin=r.isin, instrument_name=r.instrument_name, asset_type=r.asset_type.value,
                           exposure_pct=str(r.exposure_pct), contributing_funds=[]) for r in table.rows],
               'coverage': {'covered_value_pct': '91'}}
    watch = build_watchlist(ctx.db, ctx.user, resolve_scope(ctx.db, ctx.user, None), holdings,
                            allocation, {'stock_holdings': StoredSection('stock_holdings', payload, datetime.now(timezone.utc))}, today=TODAY)
    shares = {(e.kind, e.key): e.share_pct for e in mapped.entities}
    assert watch.entities
    assert all(shares[(e.kind, e.key)] == e.exposure_pct for e in watch.entities)
    assert len(mapped.companies) == 7  # no top-five truncation
    assert mapped.sectors[0].amount == Decimal('6290.193')


def test_company_amount_is_fund_value_times_its_weight(money_family):
    company = next(c for c in build(money_family).companies if c.key == 'SYN000000000')
    assert company.amount == Decimal('830.193')
    assert company.owners == ('Invented Member 0',)


def test_share_that_could_not_be_read_is_reported(money_family):
    mapped = build(money_family)
    assert mapped.coverage.covered_value_pct == Decimal('91')
    assert mapped.excluded_share == Decimal('28.09807')


def test_event_that_touches_nothing_is_none(money_family):
    from app.services.mira.money_map import touches
    from app.services.mira.world.events import WorldEvent
    tag = {'kind': 'asset_class', 'key': 'gold_silver', 'main': True}
    item = WorldEvent(uuid4(), 'commodity', 'Invented silver report', datetime.now(timezone.utc), (), (tag,), ())
    assert touches(item, build(money_family)) is None


def test_member_hidden_from_viewer_is_not_in_the_map(money_family):
    ctx, _, _ = money_family
    other = User(phone_number='+919000000022', created_at=datetime.now(timezone.utc))
    ctx.db.add(other)
    ctx.db.flush()
    hidden = HouseholdMember(user_id=other.id, name='Invented Hidden', created_at=datetime.now(timezone.utc))
    ctx.db.add(hidden)
    ctx.db.flush()
    messages = []
    for member_id in (hidden.id, uuid4()):
        with pytest.raises(MiraError) as error:
            build(money_family, member_id)
        messages.append(error.value.message)
    assert messages[0] == messages[1]
    assert build(money_family, ctx.member_ids[1]).companies == ()


def test_sold_out_fund_is_not_in_the_map(money_family):
    ctx, funds, folios = money_family
    folio, imported = folios[0]
    ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, date=TODAY,
                           type=TransactionType.REDEMPTION, amount=Decimal('9100'), units=Decimal('91'), nav=Decimal('100')))
    ctx.db.flush()
    assert str(funds[0].id) not in {e.key for e in build(money_family).funds if e.kind == 'fund'}


def test_map_is_read_only_and_touch_uses_main_tags(money_family):
    from app.services.mira.money_map import touches
    from app.services.mira.world.events import WorldEvent
    from app.services.mira.world.moves import Move
    ctx, _, _ = money_family
    writes = []
    def capture(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().split()[0].upper() in {'INSERT', 'UPDATE', 'DELETE'}:
            writes.append(statement)
    event.listen(ctx.db.bind, 'before_cursor_execute', capture)
    try:
        mapped = build(money_family)
    finally:
        event.remove(ctx.db.bind, 'before_cursor_execute', capture)
    assert not writes and not ctx.db.dirty and not ctx.db.new and not ctx.db.deleted
    tags = ({'kind': 'stock', 'key': 'SYN000000000', 'main': True},
            {'kind': 'sector', 'key': 'it_tech'})
    item = WorldEvent(uuid4(), 'sector', 'Invented report', datetime.now(timezone.utc),
                      (Move('Invented index fund', Decimal('-2'), TODAY, 'stock:SYN000000000'),), tags, ())
    touch = touches(item, mapped)
    assert touch.amount == Decimal('830.193')
    assert touch.change_rupees == Decimal('-16.60386')
    assert touch.coverage == mapped.coverage and touch.excluded_share == mapped.excluded_share
    foreign = WorldEvent(uuid4(), 'sector', 'Invented foreign report', item.starts_at, (),
                         ({**tags[0], 'foreign': True},), ())
    assert touches(foreign, mapped) is None


def test_goals_and_property_loans_are_scoped(money_family):
    from app.models.assets import Asset, AssetLiability, AssetOwner, LiabilityBalance
    from app.models.mira import MiraGoalProfile
    ctx, _, _ = money_family
    goal = MiraGoalProfile(user_id=ctx.user.id, member_id=ctx.member_ids[0], goal='home', name='Invented goal',
                           amount=Decimal('5000'), target_date=date(2030, 1, 1))
    asset = Asset(user_id=ctx.user.id, asset_class='real_estate', subtype='flat', name='Invented flat',
                  status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add_all([goal, asset])
    ctx.db.flush()
    ctx.db.add_all([AssetOwner(asset_id=asset.id, household_member_id=mid, share_pct=Decimal('50')) for mid in ctx.member_ids])
    loan = AssetLiability(asset_id=asset.id, kind='home_loan', borrower_share_pct=Decimal('80'))
    ctx.db.add(loan)
    ctx.db.flush()
    ctx.db.add(LiabilityBalance(liability_id=loan.id, as_on=TODAY, outstanding=Decimal('1000'), source='manual'))
    ctx.db.flush()
    mapped = build(money_family, ctx.member_ids[0])
    assert mapped.goals[0].amount == Decimal('5000')
    assert mapped.dates[0].on == date(2030, 1, 1)
    assert mapped.loans[0].amount == Decimal('400')
    assert mapped.loans[0].owners == ('Invented Member 0',)
    assert build(money_family, ctx.member_ids[1]).goals == ()


def test_family_goal_is_visible_in_single_person_family_scope(money_family):
    from app.models.mira import MiraGoalProfile
    ctx, _, _ = money_family
    user = User(phone_number='+919000000022', created_at=datetime.now(timezone.utc))
    ctx.db.add(user)
    ctx.db.flush()
    member = HouseholdMember(user_id=user.id, name='Invented Solo', created_at=datetime.now(timezone.utc))
    ctx.db.add(member)
    ctx.db.add(MiraGoalProfile(user_id=user.id, goal='home', name='Invented family goal'))
    ctx.db.flush()
    from app.services.mira.money_map import build_map
    assert any(g.name == 'Invented family goal' for g in build_map(ctx.db, user, None, TODAY).goals)
    assert not build_map(ctx.db, user, member.id, TODAY).goals


def test_foreign_touch_counts_only_foreign_rupees(money_family):
    from app.services.mira.money_map import touches
    from app.services.mira.world.events import WorldEvent
    from app.services.mira.world.moves import Move
    ctx, _, _ = money_family
    stock = ctx.db.query(SchemeHolding).filter(SchemeHolding.isin == 'SYN000000001').one()
    stock.asset_type = AssetType.EQUITY_INTERNATIONAL
    ctx.db.flush()
    item = WorldEvent(uuid4(), 'sector', 'Invented foreign report', datetime.now(timezone.utc),
        (Move('US index funds', Decimal('-2'), TODAY, 'sector:it_tech'),),
        ({'kind': 'sector', 'key': 'it_tech', 'foreign': True, 'main': True},), ())
    touch = touches(item, build(money_family))
    assert touch.amount == Decimal('910')
    assert touch.change_rupees == Decimal('-18.2')


def test_scope_money_counts_only_the_people_of_the_answer(money_family):
    from types import SimpleNamespace
    from app.services.mira.scope_money import scope_money
    ctx, funds, _ = money_family
    both = scope_money(ctx, SimpleNamespace(member_ids=tuple(ctx.member_ids)))
    page = build(money_family)
    assert both.total == page.total_value == Decimal('10000')
    assert {k: h.amount for k, h in both.sectors.items()} == {e.key: e.amount for e in page.sectors}
    assert both.funds[str(funds[0].id)].share_pct == Decimal('91')
    one = scope_money(ctx, SimpleNamespace(member_ids=(ctx.member_ids[1],)))
    assert one.total == Decimal('900') and set(one.funds) == {str(funds[1].id)} and not one.sectors
    assert scope_money(ctx, SimpleNamespace(member_ids=())).total == 0
