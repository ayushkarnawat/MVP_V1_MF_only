import calendar
import json
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, localcontext
from importlib import import_module
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme

SID = UUID("00000000-0000-0000-0000-0000000004d1")
UID = UUID("00000000-0000-0000-0000-000000000001")
NOW = datetime(2027, 1, 8, 12, tzinfo=timezone.utc)
GOLDEN = Path(__file__).parents[2] / "golden/explore/rolling_stats.json"


def month(i):
    year, offset = divmod(2022 * 12 + 11 + i, 12)
    return date(year, offset + 1, calendar.monthrange(year, offset + 1)[1])


@pytest.fixture
def fund(db_session):
    db_session.add(Scheme(id=SID, name="Meadow Flexi Cap Fund - Direct Plan - Growth",
                          amc_name="Meadow Mutual Fund", sebi_category="Equity Scheme - Flexi Cap Fund",
                          plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    for i in range(49):
        nav = Decimal(100) * Decimal("1.01") ** i * (Decimal("1.04") if i >= 20 else Decimal(1))
        value = Decimal(1000) * Decimal("1.008") ** i * (Decimal("1.05") if i >= 25 else Decimal(1))
        db_session.add(NavHistory(scheme_id=SID, date=month(i),
                                  nav=nav.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)))
        db_session.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                             date=month(i), value=value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)))
    db_session.add(NavHistory(scheme_id=SID, date=date(2027, 1, 7), nav=Decimal("160.0000")))
    db_session.flush()
    return db_session


def payload(db, window=36):
    from app.services.explore.rolling_stats import rolling_stats
    return rolling_stats(db, SID, window, now=NOW).model_dump(mode="json")


def reference(db, window):
    rows = list(db.execute(select(NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id == SID, NavHistory.date <= month(48)).order_by(NavHistory.date)))
    with localcontext() as ctx:
        ctx.prec = 50
        return [(rows[i].date, (rows[i].nav / rows[i - window].nav) ** (Decimal(12) / Decimal(window)) - 1)
                for i in range(window, len(rows))]


def test_rolling_stats_use_library(fund, monkeypatch):
    module = import_module("app.services.explore.rolling_stats")
    calls = {name: 0 for name in ("rolling_returns", "weighted_median", "hit_rate")}
    for name in calls:
        original = getattr(module, name)

        def spy(*args, _name=name, _original=original, **kwargs):
            calls[_name] += 1
            return _original(*args, **kwargs)

        monkeypatch.setattr(module, name, spy)
    assert payload(fund)["rolling"]["status"] == "ready"
    assert calls == {"rolling_returns": 2, "weighted_median": 1, "hit_rate": 1}


def test_window_longer_than_history_unavailable(fund):
    result = payload(fund, 60)
    assert result["rolling"] == {"status": "unavailable", "reason": "history_too_short",
                                  "months_needed": 72, "months_held": 49}
    assert "ten_year" in result and result["nav_range"]["status"] == "ready"


def test_ten_year_return_only_with_ten_years(fund):
    assert payload(fund)["ten_year"] == {"status": "unavailable", "reason": "history_under_10_years",
                                         "first_price_date": "2022-12-31"}
    sid = UUID("00000000-0000-0000-0000-0000000004d2")
    fund.add(Scheme(id=sid, name="Meadow Long Growth", amc_name="Meadow Mutual Fund",
                    sebi_category="Equity Scheme - Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    fund.flush()
    fund.query(BenchmarkIndexHistory).delete()
    for day, nav, value in [(date(2016, 12, 30), "10", "1000"), (date(2026, 12, 31), "20", "3000")]:
        fund.add(NavHistory(scheme_id=sid, date=day, nav=Decimal(nav)))
        fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                       date=day, value=Decimal(value)))
    fund.flush()
    from app.services.explore.rolling_stats import rolling_stats
    result = rolling_stats(fund, sid, 36, now=NOW).model_dump(mode="json")
    assert result["ten_year"] == {"status": "ready", "start_date": "2016-12-30", "end_date": "2026-12-31",
                                   "fund_pct": "7.1712", "benchmark_pct": "11.6022", "difference_pts": "-4.4310",
                                   "benchmark_reason": None}
    assert result["rolling"]["reason"] == "history_too_short"
    assert result["nav_range"]["pct_below_high"] == "0.00"
    fund.query(BenchmarkIndexHistory).filter(BenchmarkIndexHistory.date == date(2016, 12, 30)).delete()
    short = rolling_stats(fund, sid, 36, now=NOW).ten_year
    assert short.benchmark_reason == "benchmark_history_short"
    assert short.fund_pct == "7.1712" and short.benchmark_pct is None and short.difference_pts is None
    fund.get(Scheme, sid).sebi_category = "Debt Scheme - Liquid Fund"
    fund.flush()
    assert rolling_stats(fund, sid, 36, now=NOW).ten_year.benchmark_reason == "no_category_benchmark"


@pytest.mark.parametrize("category,key", [("Equity Scheme - Flexi Cap Fund", "nifty_500"),
                                         ("Equity Scheme - Large Cap Fund", "nifty_100"),
                                         ("Debt Scheme - Liquid Fund", None)])
def test_benchmark_from_category_map(fund, category, key):
    fund.get(Scheme, SID).sebi_category = category
    fund.flush()
    result = payload(fund)["rolling"]
    assert result["benchmark"]["key"] == (key if key == "nifty_500" else None)
    assert result["average"] == "14.1653"
    if key is None:
        assert result["benchmark"]["reason"] == "no_category_benchmark"
    elif key == "nifty_100":
        # Populate the mapped index, proving selection rather than just its absence.
        fund.query(BenchmarkIndexHistory).update({BenchmarkIndexHistory.index_name: key})
        fund.flush()
        assert payload(fund)["rolling"]["benchmark"]["key"] == key


def test_average_best_worst_median_match_reference_loop(fund):
    from app.services.fund_page.schemas import plain
    for window in (12, 36):
        values = [value for _, value in reference(fund, window)]
        result = payload(fund, window)["rolling"]
        expected = [sum(values) / Decimal(len(values)), max(values), min(values), sorted(values)[(len(values) - 1) // 2]]
        assert [result[key] for key in ("average", "best", "worst", "median")] == [plain(v * 100, 4) for v in expected]


def test_window_12_numbers(fund):
    result = payload(fund, 12)["rolling"]
    assert [result[key] for key in ("windows_counted", "average", "best", "worst", "median",
                                    "share_positive", "share_beating_benchmark")] == [
        37, "14.1443", "17.1899", "12.6824", "12.6825", "100.00", "86.49",
    ]


def test_window_36_numbers(fund):
    result = payload(fund)["rolling"]
    assert [result[key] for key in ("windows_counted", "average", "best", "worst", "median",
                                    "share_positive", "share_beating_benchmark")] == [
        13, "14.1653", "14.1654", "14.1653", "14.1653", "100.00", "100.00",
    ]


def test_min_12_windows_boundary(fund):
    fund.query(NavHistory).filter(NavHistory.date < month(1)).delete()
    assert payload(fund)["rolling"]["windows_counted"] == 12
    fund.query(NavHistory).filter(NavHistory.date < month(2)).delete()
    assert payload(fund)["rolling"] == {"status": "unavailable", "reason": "history_too_short",
                                        "months_needed": 48, "months_held": 47}


def test_pairing_by_end_date_not_position(fund):
    fund.query(BenchmarkIndexHistory).filter(BenchmarkIndexHistory.date < month(5)).delete()
    values = reference(fund, 12)
    bench = list(fund.execute(select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value)
                              .order_by(BenchmarkIndexHistory.date)))
    by_end = {bench[i].date: bench[i].value / bench[i - 12].value - 1 for i in range(12, len(bench))}
    pairs = [(v, by_end[d]) for d, v in values if d in by_end]
    from app.services.fund_page.schemas import plain
    expected = plain(Decimal(sum(f > b for f, b in pairs)) / Decimal(len(pairs)) * 100, 2)
    assert payload(fund, 12)["rolling"]["share_beating_benchmark"] == expected == "84.38"


def test_stale_tail_makes_rolling_unavailable(fund):
    fund.query(NavHistory).filter(NavHistory.date > month(46)).delete()
    fund.add(NavHistory(scheme_id=SID, date=date(2027, 1, 7), nav=Decimal("160.0000")))
    fund.flush()
    assert payload(fund)["rolling"] == {"status": "unavailable", "reason": "prices_stale"}


def test_stale_middle_cuts_the_series(fund):
    fund.query(NavHistory).filter(NavHistory.date >= month(20), NavHistory.date <= month(22)).delete()
    result = payload(fund)["rolling"]
    assert result == {"status": "unavailable", "reason": "history_too_short", "months_needed": 48, "months_held": 26}
    assert payload(fund, 12)["rolling"]["windows_counted"] == 14


def test_zero_price_gives_price_data_invalid(fund):
    fund.query(NavHistory).filter(NavHistory.date == month(20)).update({NavHistory.nav: Decimal(0)})
    assert payload(fund)["rolling"] == {"status": "unavailable", "reason": "price_data_invalid"}


@pytest.mark.parametrize("stale", [False, True])
def test_benchmark_short_history_keeps_fund_stats(fund, stale):
    query = fund.query(BenchmarkIndexHistory)
    query.filter(BenchmarkIndexHistory.date > month(46) if stale else BenchmarkIndexHistory.date < month(20)).delete()
    result = payload(fund)["rolling"]
    assert result["average"] == "14.1653" and result["share_beating_benchmark"] is None
    assert result["benchmark"] == {"key": None, "label": None, "status": "unavailable",
                                    "reason": "benchmark_stale" if stale else "benchmark_history_short"}


def test_nav_range_matches_overview_facts(fund):
    from app.services.explore.overview import overview
    facts = overview(fund, UID, SID, now=NOW).model_dump(mode="json")["facts"]
    result = payload(fund)["nav_range"]
    assert [result[k] for k in ("low_52_week", "high_52_week")] == [facts[k] for k in ("low_52_week", "high_52_week")]


def test_pct_below_high(fund):
    assert payload(fund)["nav_range"]["pct_below_high"] == "4.58"
    fund.query(NavHistory).filter(NavHistory.date == date(2027, 1, 7)).update({NavHistory.nav: Decimal("167.6715")})
    result = payload(fund)["nav_range"]
    assert result["pct_below_high"] == "0.00" and result["high_date"] == "2027-01-07"


def test_no_prices_unavailable(fund):
    fund.query(NavHistory).filter(NavHistory.date <= NOW.date()).delete()
    fund.add(NavHistory(scheme_id=SID, date=date(2027, 2, 1), nav=Decimal(100)))
    fund.flush()
    assert payload(fund) == {"status": "unavailable", "reason": "no_prices"}


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as error:
        payload(db_session)
    assert error.value.status_code == 404 and error.value.detail == "Scheme not found."


def test_no_float_and_no_write(fund, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Rolling stats must not write")
    monkeypatch.setattr(fund, "commit", forbidden)
    monkeypatch.setattr(fund, "flush", forbidden)

    def check(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for item in value.values():
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
    check(payload(fund))
    assert not fund.new and not fund.dirty and not fund.deleted


def test_golden_payload(fund):
    assert payload(fund) == json.loads(GOLDEN.read_text())


def test_no_prices_in_52_weeks(fund):
    fund.query(NavHistory).filter(NavHistory.date >= date(2026, 1, 8)).delete()
    result = payload(fund)
    assert result["status"] == "ready"
    assert result["nav_range"] == {"status": "unavailable", "reason": "no_prices_in_52_weeks"}


def test_window_query_accepts_allowed_months():
    from fastapi.dependencies.utils import get_dependant
    from app.api.explore_rolling_stats import get_rolling_stats
    dependant = get_dependant(path="/funds/{scheme_id}/rolling-stats", call=get_rolling_stats)
    field = next(field for field in dependant.query_params if field.name == "window")
    for months in (12, 36, 60, 84, 120):
        value, errors = field.validate(str(months), {}, loc=("query", "window"))
        assert not errors and value == months
    assert field.validate("7", {}, loc=("query", "window"))[1]


def test_ten_year_benchmark_with_no_row_after_start_is_short(fund):
    # G1 review 8 Dec: when the benchmark's latest row is the start row, the benchmark
    # return must not show as 0%; it is history_short.
    sid = UUID("00000000-0000-0000-0000-0000000004d3")
    fund.add(Scheme(id=sid, name="Meadow Long Growth", amc_name="Meadow Mutual Fund",
                    sebi_category="Equity Scheme - Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    fund.flush()
    fund.query(BenchmarkIndexHistory).delete()
    for day, nav in [(date(2016, 12, 30), "10"), (date(2026, 12, 31), "20")]:
        fund.add(NavHistory(scheme_id=sid, date=day, nav=Decimal(nav)))
    fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                   date=date(2016, 12, 30), value=Decimal("1000")))
    fund.flush()
    from app.services.explore.rolling_stats import rolling_stats
    ten = rolling_stats(fund, sid, 36, now=NOW).ten_year
    assert ten.benchmark_reason == "benchmark_history_short"
    assert ten.benchmark_pct is None and ten.difference_pts is None
