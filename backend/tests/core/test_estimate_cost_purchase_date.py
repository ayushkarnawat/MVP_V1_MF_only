from dataclasses import asdict
from datetime import date
from decimal import Decimal

from app.models.metals import MetalRate
from app.services.gold.estimate_cost import estimate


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
    result = estimate(db_session, fine_grams=Decimal('10'), form='jewellery',
                      on=date(2020, 7, 1), precision='day')
    assert asdict(result)['making_charge_pct'] == Decimal('12')
