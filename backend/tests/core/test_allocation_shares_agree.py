import asyncio
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from uuid import uuid4

from app.models.assets import Asset, AssetOwner, AssetCashFlow, AssetValuation, PropertyDetail
from app.models.user import User, HouseholdMember
from app.services.dashboard import household_wealth as service
from app.services.dashboard.instrument_allocation import compute_instrument_allocation
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.home.allocation import build_allocation

ON = date(2026, 12, 15)


def allocation():
    base = build_allocation(total_value=D('100000'), mix=None,
        buckets={'equity': D('35749'), 'gold': D('1851'), 'real_estate': D('62400')}, members=None)
    return replace(base, by_source={'real_estate': {'mutual_funds': D('200'), 'manual': D('62200')}},
                   real_estate_net=D('62400'))


def build(db, base, user_id=None, member_ids=()):
    ctx = SimpleNamespace(scope='aggregate', member_ids=member_ids)
    inputs = SimpleNamespace(movers=SimpleNamespace(net_change=D('0'), net_pct=D('0')))
    wealth = asyncio.run(service.household_wealth(db, user_id or uuid4(), ctx,
        on=ON, allocation=base, inputs=inputs))
    rows = compute_instrument_allocation([], DashboardXirrSummary(None, None), wealth=wealth, allocation=base)
    return wealth, {row.label: row for row in rows}


def test_instrument_shares_match_home_and_investments(db_session):
    wealth, rows = build(db_session, allocation())
    home = [D(str(c.share_pct)) for c in wealth.classes]
    investments = [rows[label].percentage for label in ('Mutual Funds', 'Gold', 'Real Estate')]
    assert home == investments == [D('35.9'), D('1.9'), D('62.2')]
    assert sum(investments) == D('100.0')


def test_shares_use_largest_remainder_rounding():
    assert hasattr(service, 'rounded_shares'), 'shared rounded_shares helper is missing'
    assert service.rounded_shares({'mf': D('1'), 'gold': D('1'), 'property': D('1')}) == {
        'mf': D('33.4'), 'gold': D('33.3'), 'property': D('33.3')}
    assert service.rounded_shares({'mf': D('0'), 'property': D('0')}) == {'mf': D('0'), 'property': D('0')}
    assert service.rounded_shares({'mf': D('3'), 'gold': D('1'), 'property': D('-1')}) == {
        'mf': D('75.0'), 'gold': D('25.0'), 'property': D('0')}


def test_real_estate_entry_has_invested_and_gain_when_properties_exist(db_session):
    db = db_session
    user = User(phone_number='test-allocation-shares', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Test investor', created_at=datetime.now(timezone.utc))
    db.add(member)
    db.flush()
    asset = Asset(user_id=user.id, asset_class='real_estate', subtype='flat', name='Test flat',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    db.add(asset)
    db.flush()
    db.add_all([AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=D('50')),
        PropertyDetail(asset_id=asset.id, group='residential', type='flat', value_mode='fixed'),
        AssetCashFlow(asset_id=asset.id, flow_date=ON, kind='purchase', source='manual', amount=D('18000')),
        AssetValuation(asset_id=asset.id, as_of=ON, value=D('124400'), source='self')])
    db.flush()
    wealth, rows = build(db, allocation(), user.id, (member.id,))
    prop = rows['Real Estate']
    assert prop.invested == D('9000.00')
    assert prop.gain_loss == D('53200.00')  # 9,000 + 53,200 is the 62,200 shown; when they do not add up the row shows a dash
    assert prop.xirr is None
    assert set(wealth.model_dump()) == {'total_rupees', 'classes', 'untracked', 'market_change'}


def test_asset_class_view_is_unchanged(db_session):
    base = allocation()
    before = base.classes
    build(db_session, base)
    assert base.classes == before
    prop = next(row for row in base.classes if row.key == 'real_estate')
    assert prop.value == D('62400') and prop.percentage == D('62.40')
