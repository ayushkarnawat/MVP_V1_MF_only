import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest

from app.api.real_estate import build_dashboard
from app.models.assets import (Asset, AssetOwner, AssetValuation, AssetLiability,
                              LiabilityBalance, GoldDetail, PropertyDetail)
from app.models.user import User, HouseholdMember
from app.services.home.context import resolve_scope
from app.services.metals.provider import EtfDerivedProvider, RateQuote

ON = date(2026, 12, 15)


@pytest.fixture
def household(db_session, monkeypatch):
    db = db_session
    user = User(phone_number='test-re-wealth', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Test owner', created_at=datetime.now(timezone.utc))
    db.add(member)
    db.flush()
    properties = []
    for kind, amount, day in [('real_estate', '1000', date(2026, 10, 1)),
                              ('real_estate', '400', date(2026, 9, 1)),
                              ('gold', '1000', ON)]:
        asset = Asset(user_id=user.id, asset_class=kind, subtype='flat' if kind == 'real_estate' else 'physical',
            name='Test ' + kind, status='active', acquired_on_precision='day',
            cost_basis_kind='unknown', entry_precision='exact', source='manual')
        db.add(asset)
        db.flush()
        db.add(AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=D('100')))
        if kind == 'real_estate':
            db.add(PropertyDetail(asset_id=asset.id, group='residential', type='flat', value_mode='fixed'))
            db.add(AssetValuation(asset_id=asset.id, as_of=day, value=D(amount), source='self'))
            properties.append(asset)
        else:
            db.add(GoldDetail(asset_id=asset.id, gold_type='physical', form='bar',
                               gross_weight_g=D('10'), fine_weight_g=D('10')))
    db.flush()
    loan = AssetLiability(asset_id=properties[0].id, kind='home_loan')
    db.add(loan)
    db.flush()
    db.add(LiabilityBalance(liability_id=loan.id, as_on=ON, outstanding=D('400'), source='manual'))
    db.flush()
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda *args: RateQuote(D('100'), ON,
        'etf_nav_derived', 'Test', False, 0))
    return db, user, properties


def test_share_of_tracked_wealth_pct_uses_net(household):
    db, user, _ = household
    tiles = build_dashboard(db, user.id, 'combined', ON).tiles
    assert tiles.net_value == D('1000')
    assert tiles.share_of_tracked_wealth_pct == D('50.00')


def test_share_of_tracked_wealth_uses_net(household):
    db, user, _ = household
    assert build_dashboard(db, user.id, 'combined', ON).tiles.share_of_tracked_wealth_pct == D('50.00')


def test_oldest_valuation_date(household):
    db, user, properties = household
    assert build_dashboard(db, user.id, 'combined', ON).tiles.oldest_valuation_date == date(2026, 9, 1)
    db.query(AssetValuation).filter(AssetValuation.asset_id.in_([a.id for a in properties])).delete()
    db.flush()
    assert build_dashboard(db, user.id, 'combined', ON).tiles.oldest_valuation_date is None


def test_dashboard_net_equals_household_class(household):
    from app.services.dashboard.household_wealth import household_wealth
    db, user, _ = household
    wealth = asyncio.run(household_wealth(db, user.id, resolve_scope(db, user, None), on=ON))
    prop = next(c for c in wealth.classes if c.key == 'real_estate_net')
    assert build_dashboard(db, user.id, 'combined', ON).tiles.net_value == D(prop.value_rupees) == D('1000')
