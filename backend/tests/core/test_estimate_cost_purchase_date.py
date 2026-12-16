from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.metals import MetalRate
from app.services.gold.estimate_cost import estimate
from app.models.assets import Asset, GoldDetail
from app.models.user import User
from app.api.gold import holding_view


def _rates(db):
    for day, price in [(date(2020, 1, 1), '4000'), (date(2020, 7, 1), '6000'),
                       (date(2020, 12, 1), '10000')]:
        db.add(MetalRate(rate_date=day, price_per_g=Decimal(price), metal='gold',
                        purity_code='24k', method='etf_nav_derived', inputs_count=3,
                        spread_pct=Decimal('0')))
    db.flush()


def test_uses_rate_on_purchase_date(db_session):
    _rates(db_session)
    result = estimate(db_session, fine_grams=Decimal('10'), form='bar',
                      on=date(2020, 7, 2), precision='day')
    assert result.rate_per_g == Decimal('6000')
    assert result.amount == Decimal('60600')


def test_year_only_uses_1_july(db_session):
    _rates(db_session)
    result = estimate(db_session, fine_grams=Decimal('10'), form='bar',
                      on=date(2020, 1, 1), precision='year')
    assert result.rate_per_g == Decimal('6000')
    assert result.amount == Decimal('60600')


def test_payload_has_making_charge_pct(db_session):
    _rates(db_session)
    user = User(phone_number='test-estimate-payload', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    asset = Asset(user_id=user.id, asset_class='gold', subtype='physical', name='Test ornament', status='active',
                  acquired_on=date(2020, 7, 1), acquired_on_precision='day',
                  cost_basis_kind='estimated_from_rate', entry_precision='exact', source='manual')
    db_session.add(asset)
    db_session.flush()
    db_session.add(GoldDetail(asset_id=asset.id, gold_type='physical', form='jewellery',
                             gross_weight_g=Decimal('10'), fine_weight_g=Decimal('10')))
    db_session.flush()
    result = holding_view(db_session, asset, Decimal('100'), [], None, date(2020, 7, 2))
    assert result.model_dump(mode='json')['making_charge_pct'] == '12'


@pytest.mark.parametrize(('precision', 'label'), [
    ('day', 'daily rate'), ('month', 'monthly average'), ('year', 'annual average'),
])
def test_label_matches_precision(db_session, precision, label):
    _rates(db_session)
    result = estimate(db_session, fine_grams=Decimal('10'), form='bar',
                      on=date(2020, 7, 2), precision=precision)
    assert result.label == label


def test_old_rate_beyond_15_days_is_unavailable(db_session):
    _rates(db_session)
    assert estimate(db_session, fine_grams=Decimal('10'), form='bar',
                    on=date(2020, 7, 16), precision='day').rate_per_g == Decimal('6000')
    with pytest.raises(ValueError, match='No gold rate for this period'):
        estimate(db_session, fine_grams=Decimal('10'), form='bar',
                 on=date(2020, 7, 17), precision='day')
