from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext

import pytest

from app.services.metrics import library as m


def close(a, b, tol="1e-9"):
    assert isinstance(a, Decimal)
    assert abs(a - Decimal(b)) <= Decimal(tol), (a, b)


def month_series(prices, start=(2019, 1)):
    result = []
    for i, price in enumerate(prices):
        year, month = divmod(start[0] * 12 + start[1] - 1 + i, 12)
        month += 1
        result.append((date(year, month, monthrange(year, month)[1]), Decimal(price)))
    return result


def ds(text):
    return [Decimal(x) for x in text.split()]


@pytest.mark.parametrize("h,count", [(12, 25), (36, 1), (3, 34), (1, 36)])
def test_rolling_compounding(h, count):
    prices = month_series([Decimal(100) * Decimal("1.01") ** i for i in range(37)])
    result = m.rolling_returns(prices, h)
    assert len(result) == count
    for value in result:
        close(value, "0.126825030131969720661201")


def test_rolling_irregular_prices():
    prices = month_series(ds("100 102 101 105 103 108 107 111 110 115 112 118 121 119"))
    for value, expected in zip(m.rolling_returns(prices, 12), ds("0.21 0.166666666667")):
        close(value, expected)
    three = m.rolling_returns(prices, 3)
    assert len(three) == 11
    for value, expected in zip(three, ds("0.215506250000 0.039796166071 0.307403149446")):
        close(value, expected)
    six = m.rolling_returns(prices, 6)
    assert len(six) == 8
    close(six[0], "0.144900000000")
    close(six[-1], "0.149338527717")
    for value in m.rolling_returns(month_series(ds("100 110 121")), 1):
        close(value, "2.138428376721")


def test_window_counts_match_spec_84_months():
    prices = month_series([Decimal(100) * Decimal("1.01") ** i for i in range(85)])
    assert [len(m.rolling_returns(prices, h)) for h in (12, 36, 60)] == [73, 49, 25]


def test_rolling_invalid_inputs():
    assert m.rolling_returns(month_series(ds("100 110")), 12) == []
    for h in (0, -1):
        with pytest.raises(ValueError):
            m.rolling_returns([], h)
    for dates in ([date(2020, 1, 1), date(2020, 3, 1)],
                  [date(2020, 1, 1), date(2020, 1, 31)],
                  [date(2020, 2, 1), date(2020, 1, 1)]):
        with pytest.raises(ValueError):
            m.rolling_returns([(d, Decimal(100)) for d in dates], 1)
    for bad in ("0", "-1"):
        assert m.rolling_returns(month_series(ds(f"100 {bad} 110")), 1) == []
    close(m.rolling_returns([(date(2020, 12, 2), Decimal(100)),
                             (date(2021, 1, 3), Decimal(110))], 1)[0], "2.138428376721")


def test_recency_weights():
    close(m.recency_weights(1)[0], "1")
    for actual, expected in zip(m.recency_weights(2, 1), ds("0.333333333333 0.666666666667")):
        close(actual, expected)
    for actual, expected in zip(m.recency_weights(4), ds("0.242826718787 0.247547426508 0.252359907826 0.257265946879")):
        close(actual, expected)
    weights = m.recency_weights(37)
    close(weights[0] / weights[-1], "0.5")
    close(sum(weights), "1", "1e-12")


@pytest.mark.parametrize("values,weights,expected", [
    ("10 20 30 40", "1 1 1 1", "20"), ("3 1 2", "1 1 1", "2"),
    ("1 2 3", "0.5 0.2 0.3", "1"), ("5 1 3", "0.1 0.6 0.3", "1"),
    ("1 2 3", "0.2 0.2 0.6", "3"), ("1 2 3", "2 2 6", "3"),
    ("2 2 1", "0.25 0.25 0.5", "1"), ("3 1 2", "6 2 2", "3"),
])
def test_weighted_median(values, weights, expected):
    close(m.weighted_median(ds(values), ds(weights)), expected)


def test_weighted_median_recency():
    close(m.weighted_median(ds("1 2 3 4"), m.recency_weights(4)), "3")


def test_hit_rate():
    fund, bench = ds("0.10 0.20 0.05 0.30"), ds("0.10 0.10 0.10 0.10")
    close(m.hit_rate(fund, bench, ds("0.25 0.25 0.25 0.25")), "0.5")
    close(m.hit_rate(fund, bench, ds("0.1 0.2 0.3 0.4")), "0.6")
    close(m.hit_rate(fund, bench), "0.504813373387")
    close(m.hit_rate(ds("0.2 0.2"), ds("0.1 0.1")), "1")
    close(m.hit_rate(bench, bench), "0")


def test_capture_geometric_means():
    bench, fund = ds("0.02 -0.01") * 12, ds("0.03 -0.005") * 12
    close(m.capture(fund, bench, "up"), "150")
    close(m.capture(fund, bench, "down"), "50")
    close(m.capture_ratio(fund, bench), "3")
    small_b, small_f = ds("0.02 -0.01 0.03 -0.02"), ds("0.03 -0.005 0.02 -0.01")
    close(m.capture(small_f, small_b, "up"), "100")
    close(m.capture(small_f, small_b, "down"), "49.978707355")
    assert m.capture_ratio(small_f, small_b) is None
    for direction in ("up", "down"):
        close(m.capture(fund + ds("0.07"), bench + ds("0"), direction),
              m.capture(fund, bench, direction))
    close(m.capture_ratio(fund + ds("0.07"), bench + ds("0")), "3")
    eleven_b = ds("0.02 -0.01") * 11 + ds("0.02 0.02")
    assert m.capture_ratio(eleven_b, eleven_b) is None
    # A zero benchmark month must not supply the twelfth down-month.
    assert m.capture_ratio(eleven_b + ds("0.07"), eleven_b + ds("0")) is None


def test_t6_capture_data_error():
    bench, fund = ds("0.02 -0.01") * 12, ds("0.03 -0.000362") * 12
    close(m.capture(fund, bench, "down"), "3.62")
    assert m.capture_ratio(fund, bench) is None


@pytest.mark.parametrize("pair,expected", [("0.05 -0.005", None),
    ("0.03 -0.002", "7.5"), ("0.03 -0.02", "0.75"), ("0.04 -0.005", "4"),
    ("0.004 -0.005", "0.4"), ("0.00399998 -0.005", None),
    ("0.04000002 -0.005", None)])
def test_capture_ratio_bounds(pair, expected):
    result = m.capture_ratio(ds(pair) * 12, ds("0.02 -0.01") * 12)
    if expected is None:
        assert result is None
    else:
        close(result, expected)


def test_information_ratio():
    close(m.information_ratio(ds("0.03 0.01 0.02 0.04"), ds("0.02 0 0.02 0.03")), "5.196152422707")


def test_monthly_rate():
    close(m.monthly_rate(Decimal("0.06")), "0.004867550565")
    close(m.monthly_rate(Decimal(0)), "0")


@pytest.mark.parametrize("rf,expected", [("0", "1.523375978236"),
    ("0.06 0.06 0.06 0.06", "-0.019925179011"),
    ("0.04 0.06 0.05 0.07", "0.081231652495")])
def test_sortino(rf, expected):
    close(m.sortino(ds("0.02 -0.01 0.03 -0.02"), ds(rf)), expected)


def test_sortino_uses_mean_of_all_yields():
    r = ds("0.02 -0.01 0.03 -0.02")
    close(m.sortino(r, ds("0.04 0.06 0.05 0.07 0.055")), m.sortino(r, ds("0.055")))


def test_regression_exact():
    bench, fund = ds("0.01 0.02 -0.01 0.03"), ds("0.017 0.032 -0.013 0.047")
    close(m.beta(fund, bench), "1.5")
    close(m.r_squared(fund, bench), "1")
    close(m.alpha(fund, bench, ds("0 0 0 0")), "0.024")
    close(m.alpha(fund, bench, ds("0.06") * 4), "0.053205303392")


def test_regression_noisy():
    bench, fund = ds("0.01 0.02 -0.01 0.03 0 -0.02"), ds("0.015 0.01 -0.02 0.04 0.01 -0.01")
    close(m.beta(fund, bench), "0.985714285714")
    close(m.r_squared(fund, bench), "0.777306122449")
    close(m.alpha(fund, bench, ds("0") * 6), "0.030857142857")
    close(m.alpha(fund, bench, ds("0.04 0.06 0.05 0.07 0.05 0.05")), "0.030119720558")


def test_max_drawdown():
    close(m.max_drawdown(month_series(ds("100 120 90 110 80 100"))), "-33.333333333333")
    close(m.max_drawdown(month_series(ds("100 110 120"))), "0")
    close(m.max_drawdown(month_series(ds("100"))), "0")
    # Fall 25%, recover above 100 to 120, then fall 10%: worst remains -25%.
    close(m.max_drawdown(month_series(ds("100 75 120 108"))), "-25")
    close(m.max_drawdown(month_series(ds("0 -1 100 0"))), "-100")


@pytest.mark.parametrize("values,expected", [("1 2 2 4", "0 50 50 100"),
    ("-1.5 -2.0 -2.5", "100 50 0"), ("5 5 5", "50 50 50"), ("1 1 3", "25 25 100")])
def test_t4_t5_percentile_ties_and_ter(values, expected):
    values = ds(values)
    assert [m.percentile_average_rank(values, x) for x in values] == ds(expected)


@pytest.mark.parametrize("k,n,expected,published", [
    (23, 25, "91.666666667", "91.7"), (24, 25, "95.833333333", "95.8"),
    (18, 24, "73.913043478", "73.9"), (16, 24, "65.217391304", "65.2"),
    (10, 25, "37.500000000", "37.5"), (22, 25, "87.500000000", "87.5")])
def test_section_9_3_percentiles(k, n, expected, published):
    value = m.percentile_average_rank([Decimal(i) for i in range(1, n + 1)], Decimal(k))
    close(value, expected)
    assert value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) == Decimal(published)


def test_percentile_nonterminating_and_missing():
    close(m.percentile_average_rank(ds("1 2 3 4"), Decimal(2)), "33.333333333")
    with pytest.raises(ValueError):
        m.percentile_average_rank(ds("1 2"), Decimal(3))


@pytest.mark.parametrize("value,expected", [("1.20", "100"), ("1.30", "100"),
    ("1.55", "50"), ("1.80", "0"), ("2.40", "0"), ("1.425", "75"),
    ("1.70", "20"), ("1.31", "98"), ("0.40", "100")])
def test_t1_t2_t3_pe_score(value, expected):
    close(m.pe_score(Decimal(value)), expected)


@pytest.mark.parametrize("name,args,expected", [
    ("rolling_returns", ([], 12), []), ("recency_weights", (0,), []),
    ("weighted_median", ([], []), None), ("weighted_median", (ds("1"), []), None),
    ("weighted_median", (ds("1 2"), ds("-1 2")), None),
    ("weighted_median", (ds("1 2"), ds("0 0")), None),
    ("hit_rate", ([], []), None), ("hit_rate", (ds("1"), []), None),
    ("hit_rate", (ds("1"), ds("1"), []), None),
    ("capture", ([], [], "up"), None), ("capture", (ds("0.1"), [], "up"), None),
    ("capture", (ds("0.1"), ds("0.1"), "down"), None),
    ("capture", (ds("-1"), ds("0.1"), "up"), None),
    ("capture", (ds("0.1"), ds("-1"), "down"), None),
    ("capture_ratio", ([], []), None), ("information_ratio", (ds("1"), ds("1")), None),
    ("information_ratio", (ds("1 2"), []), None),
    ("information_ratio", (ds("0.02 0.03"), ds("0.01 0.02")), None),
    ("sortino", ([], ds("0")), None), ("sortino", (ds("0.1"), []), None),
    ("sortino", (ds("0.01 0.02 0.03"), ds("0")), None),
    ("sortino", (ds("-1 0.1"), ds("0")), None),
    ("monthly_rate", (Decimal("-1"),), None),
    ("alpha", (ds("1"), ds("1"), ds("0")), None),
    ("alpha", (ds("1 2"), [], []), None),
    ("alpha", (ds("1 2"), ds("1 1"), ds("0 0")), None),
    ("alpha", (ds("1 2"), ds("1 2"), ds("0")), None),
    ("beta", (ds("1"), ds("1")), None), ("beta", (ds("1 2"), []), None),
    ("beta", (ds("1 2"), ds("1 1")), None),
    ("r_squared", (ds("1"), ds("1")), None), ("r_squared", (ds("1 2"), []), None),
    ("r_squared", (ds("1 2"), ds("1 1")), None),
    ("r_squared", (ds("1 1"), ds("1 2")), None),
    ("max_drawdown", ([],), Decimal("0")),
    ("percentile_average_rank", (ds("1"), Decimal(1)), None),
    ("pe_score", (None,), None),
])
def test_insufficient_data_returns_none(name, args, expected):
    assert getattr(m, name)(*args) == expected


def test_units_pinned():
    close(m.capture(ds("0.03"), ds("0.02"), "up"), "150")
    close(m.max_drawdown(month_series(ds("100 75"))), "-25")
    close(m.rolling_returns(month_series([Decimal(100)] * 12 + [Decimal(121)]), 12)[0], "0.21")
    assert Decimal(0) <= m.hit_rate(ds("0.2"), ds("0.1")) <= Decimal(1)


def test_context_is_local_and_precision_is_fixed():
    with localcontext() as ctx:
        ctx.prec = 8
        close(m.monthly_rate(Decimal("0.06")), "0.004867550565")
        assert ctx.prec == 8
