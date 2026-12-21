"""Synchronous comparisons with existing production helpers.

Intentional differences are not cross-checked: V1 scorer percentile ranking,
daily Sharpe (there is no library Sharpe), and the fund-page rolling helper's
per-window non-positive-price handling versus library-wide invalidation.
The remaining new metrics have no existing equivalent; section B supplies oracles.
"""
from datetime import date, timedelta
from decimal import Decimal, localcontext

import pytest

from app.services.analytics.risk_metrics import compute_downside_deviation, rolling_12m_returns
from app.services.fund_page import risk
from app.services.fund_page.peers import _rolling_value
from app.services.metrics import library as m
from .test_library import ds, month_series


def agrees(actual, expected):
    assert isinstance(actual, Decimal) and isinstance(expected, Decimal)
    assert abs(actual - expected) < Decimal("0.0000005"), (actual, expected)


def generated_prices(count, multiplier, modulus, offset, *, daily=False):
    values = [Decimal(100)]
    for i in range(count - 1):
        step = Decimal((i * multiplier) % modulus - offset) / Decimal(400)
        if daily and i < 20:
            step = -Decimal(1) / Decimal(100)
        elif daily and i < 60:
            step = Decimal(1) / Decimal(100)
        values.append(values[-1] * (Decimal(1) + step))
    if daily:
        rows = [(date(2019, 1, 1) + timedelta(days=i), p) for i, p in enumerate(values)]
        assert len(rows) == 800
        # The first peak is 100; twenty falls lose >10%, then recover above it.
        assert values[20] < values[0] * Decimal("0.9")
        assert values[60] > values[0]
        return rows
    return month_series(values)


def test_max_drawdown_matches_fund_page():
    rows = generated_prices(800, 37, 17, 6, daily=True)
    assert m.max_drawdown(rows) < Decimal("-10")
    for case in (rows, month_series(ds("100 110 120")), []):
        agrees(m.max_drawdown(case), risk.max_drawdown(case))


def test_beta_matches_fund_page():
    fund = risk.daily_returns(generated_prices(800, 37, 17, 6, daily=True))
    bench = risk.daily_returns(generated_prices(800, 53, 19, 7, daily=True))
    assert len(fund) == len(bench) == 799
    agrees(m.beta(fund, bench), risk.beta(fund, bench))
    for f, b in ((ds("1 2"), ds("1")), (ds("1"), ds("1")),
                 (ds("1 2"), ds("1 1"))):
        assert m.beta(f, b) is None and risk.beta(f, b) is None


def test_rolling_12m_matches_existing_series():
    rows = generated_prices(90, 37, 17, 6)
    old = [r for r in rolling_12m_returns([p for _, p in rows]) if r is not None]
    new = m.rolling_returns(rows, 12)
    assert len(new) == len(old) == 78
    for actual, expected in zip(new, old):
        agrees(actual, expected)


@pytest.mark.parametrize("years", [1, 3, 5])
def test_rolling_matches_fund_page_rolling_value(years):
    rows = generated_prices(90, 37, 17, 6)
    h = years * 12
    new = m.rolling_returns(rows, h)
    assert len(new) == len(rows) - h
    for i, actual in enumerate(new, start=h):
        agrees(actual, _rolling_value(rows[i - h][1], rows[i][1], years))


def test_sortino_zero_rf_downside_matches_v1_helper():
    returns = risk.daily_returns(generated_prices(90, 37, 17, 6))
    assert any(r < 0 for r in returns)
    with localcontext() as ctx:
        ctx.prec = 50
        product = Decimal(1)
        for value in returns:
            product *= Decimal(1) + value
        cagr = product ** (Decimal(12) / Decimal(len(returns))) - Decimal(1)
        dd = compute_downside_deviation(returns)
        assert dd is not None and dd > 0
        agrees(m.sortino(returns, [Decimal(0)]), cagr / (dd * Decimal(12).sqrt()))
