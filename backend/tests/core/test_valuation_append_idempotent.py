from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.assets import Asset, AssetValuation
from app.models.user import User
from app.services.assets.valuations import ValuationIn, append


@pytest.fixture
def asset(db_session):
    user = User(phone_number='+919000009103', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    row = Asset(user_id=user.id, asset_class='real_estate', subtype='residential', name='Test home',
                status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                entry_precision='exact', source='manual')
    db_session.add(row)
    db_session.flush()
    return row


def test_same_date_value_source_twice_stays_one_row(db_session, asset):
    value = ValuationIn(as_of=date(2026, 1, 1), value=Decimal('100'), source='self')
    first = append(db_session, asset.id, value)
    second = append(db_session, asset.id, value)
    assert second.id == first.id
    assert db_session.query(AssetValuation).filter_by(asset_id=asset.id).count() == 1


def test_same_date_different_value_adds_a_row(db_session, asset):
    for value in ('100', '101'):
        append(db_session, asset.id, ValuationIn(as_of=date(2026, 1, 1), value=Decimal(value), source='self'))
    assert db_session.query(AssetValuation).filter_by(asset_id=asset.id).count() == 2


def test_same_value_different_source_adds_a_row(db_session, asset):
    for source in ('self', 'broker'):
        append(db_session, asset.id, ValuationIn(as_of=date(2026, 1, 1), value=Decimal('100'), source=source))
    assert db_session.query(AssetValuation).filter_by(asset_id=asset.id).count() == 2


def test_a_correction_back_to_an_earlier_value_is_kept(db_session, asset):
    # 100, then 200, then 100 on the same date: the third is a real correction, not a repeat of the newest row.
    day = date(2026, 1, 1)
    for amount in ('100', '200', '100'):
        append(db_session, asset.id, ValuationIn(as_of=day, value=Decimal(amount), source='self'))
    rows = db_session.query(AssetValuation).filter_by(asset_id=asset.id, as_of=day).all()
    assert len(rows) == 3
