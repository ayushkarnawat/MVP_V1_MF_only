from datetime import date
from decimal import Decimal as D
from uuid import uuid4

from sqlalchemy import select

from app.models.assets import AssetCashFlow, AssetLiability, AssetValuation, LiabilityBalance
from app.services.real_estate import growth, one_tap
from test_property_services import db, property_, indices


def test_one_tap_compares_with_last_typed_value_not_estimate(db):
    indices(db)
    asset = property_(db, mode='follow_index')
    db.add(AssetValuation(asset_id=asset.id, as_of=date(2025, 5, 15), value=D(1200000), source='index_estimate_accepted'))
    db.flush()
    check = one_tap.check(db, asset, date(2025, 8, 15))
    assert check.typed_value == D(1000000)
    assert check.estimate_value == D(1400000)
    assert check.difference_pct == D(40)
    assert '1400000' in check.model_dump_json()


def test_keep_resets_staleness_and_use_estimate_writes_index_estimate_accepted(db):
    indices(db)
    asset = property_(db, mode='follow_index')
    on = date(2025, 5, 15)
    kept = one_tap.keep(db, asset, on)
    assert kept.as_of == on and kept.value == D(1000000) and kept.source == 'self'
    assert one_tap.check(db, asset, on).last_confirmed_on == on
    accepted = one_tap.use_estimate(db, asset, date(2025, 8, 15))
    assert accepted.source == 'index_estimate_accepted'
    assert accepted.value == (D(1000000) * D(140) / D(120)).quantize(D('0.01'))  # stored to paise
    assert len(list(db.scalars(select(AssetValuation)))) == 3


def test_growth_series_includes_net_value_over_time_from_balances(db):
    AssetLiability.__table__.create(db.get_bind())
    LiabilityBalance.__table__.create(db.get_bind())
    asset = property_(db)
    loan = AssetLiability(id=uuid4(), asset_id=asset.id, original_amount=D(500000), start_date=date(2025, 1, 1), kind='home_loan', closed_on=date(2025, 7, 1))
    db.add(loan)
    db.add_all([AssetCashFlow(asset_id=asset.id, flow_date=date(2025, 2, 15), kind='purchase', amount=D(800000), source='manual'),
                AssetCashFlow(asset_id=asset.id, flow_date=date(2025, 6, 1), kind='capital_cost', amount=D(10000), source='manual')])
    db.flush()
    db.add_all([LiabilityBalance(liability_id=loan.id, as_on=date(2025, 3, 1), outstanding=D(400000), source='manual'),
                LiabilityBalance(liability_id=loan.id, as_on=date(2025, 6, 1), outstanding=D(300000), source='certificate')])
    db.flush()
    points = growth.series(db, asset, [date(2025, 2, 15), date(2025, 3, 1), date(2025, 6, 1), date(2025, 7, 1)])
    assert [p.net_value for p in points] == [D(500000), D(600000), D(700000), D(1000000)]
    assert [p.outstanding for p in points] == [D(500000), D(400000), D(300000), D(0)]
    assert all(p.value == D(1000000) for p in points)
    assert [p.invested for p in points] == [D(800000), D(800000), D(810000), D(810000)]


def test_one_tap_without_estimate_does_not_write(db):
    import pytest
    asset = property_(db)
    with pytest.raises(ValueError, match='estimate'):
        one_tap.use_estimate(db, asset, date(2025, 8, 15))
    assert len(list(db.scalars(select(AssetValuation)))) == 1
