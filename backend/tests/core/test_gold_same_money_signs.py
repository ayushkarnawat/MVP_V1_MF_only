from datetime import date, timedelta
from decimal import Decimal as D

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.metals import MetalRate
from app.services.gold import benchmark, same_money

ON = date(2026, 12, 15)


@pytest.fixture
def rates():
    engine = create_engine('sqlite://')
    MetalRate.__table__.create(engine)
    with Session(engine) as db:
        yield db
    engine.dispose()


def add_rate(db, day, price='10000'):
    db.add(MetalRate(rate_date=day, metal='gold', purity_code='24k',
        method='etf_nav_derived', price_per_g=D(price), inputs_count=3, spread_pct=D('0')))
    db.flush()


def falling_month():
    return same_money.this_month(opening_value=D('10000'), closing_value=D('8019'),
        net_contributions=D('0'), opening_rate=D('10000'), closing_rate=D('8430'))


def test_direction_down_when_value_falls():
    assert falling_month().direction == 'down'


@pytest.mark.parametrize('closing,contributions,amount,direction', [
    ('8019', '0', '1981', 'down'), ('11981', '0', '1981', 'up'),
    ('10000', '0', '0', 'flat'), ('11981', '3000', '1019', 'down'),
])
def test_amount_is_absolute(closing, contributions, amount, direction):
    change = same_money.this_month(opening_value=D('10000'), closing_value=D(closing),
        net_contributions=D(contributions), opening_rate=D('10000'), closing_rate=D('8430'))
    assert change.amount == D(amount)
    assert change.direction == direction


@pytest.mark.parametrize('age,expected', [(0, D('10000')), (7, D('10000')), (8, None), (90, None)])
def test_rate_lookup_respects_freshness_window(rates, age, expected):
    add_rate(rates, ON - timedelta(days=age))
    add_rate(rates, ON + timedelta(days=1), '20000')
    assert benchmark._rate(rates, ON) == expected


def test_one_year_pct_null_under_365_days(rates):
    first = ON - timedelta(days=218)
    add_rate(rates, first)
    add_rate(rates, ON, '8430')
    payload = same_money.gold_payload(rates, on=ON, change=falling_month())
    assert payload.one_year_pct is None
    assert payload.history_days == 218


@pytest.mark.parametrize('age,expected', [(365, D('-15.70')), (372, D('-15.70')), (373, None)])
def test_one_year_pct_requires_fresh_anniversary(rates, age, expected):
    add_rate(rates, ON - timedelta(days=age))
    add_rate(rates, ON, '8430')
    payload = same_money.gold_payload(rates, on=ON, change=falling_month())
    assert (D(str(payload.one_year_pct)) if payload.one_year_pct is not None else None) == expected


def test_history_since_is_first_rate_date(rates):
    add_rate(rates, date(2026, 5, 11))
    add_rate(rates, ON, '8430')
    rates.add(MetalRate(rate_date=date(2010, 1, 1), metal='gold', purity_code='22k',
        method='etf_nav_derived', price_per_g=D('1'), inputs_count=1, spread_pct=D('0')))
    payload = same_money.gold_payload(rates, on=ON, change=falling_month())
    assert payload.history_since == date(2026, 5, 11)
    assert payload.direction == payload.rate_direction == 'down'
    assert payload.amount_rupees == 1981
    assert D(str(payload.rate_change_pct)) == D('-15.70')
