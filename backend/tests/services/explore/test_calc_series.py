import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme, SchemeBenchmark

SID = UUID("00000000-0000-0000-0000-000000000092")
UID = UUID("00000000-0000-0000-0000-000000000001")
NOW = datetime(2026, 4, 15, 12, tzinfo=timezone.utc)


@pytest.fixture
def fund(db_session, monkeypatch):
    monkeypatch.setattr("app.services.analytics.benchmark_windows.ist_today", lambda: NOW.date())
    db_session.add(Scheme(id=SID, name="Meadow Growth", amc_name="Meadow AMC",
                          sebi_category="Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    db_session.add_all([
        NavHistory(scheme_id=SID, date=date.fromisoformat(day), nav=Decimal(value))
        for day, value in [("2026-01-15", "9"), ("2026-01-30", "10"),
                           ("2026-02-27", "12"), ("2026-03-31", "15"),
                           ("2026-04-10", "16"), ("2026-05-01", "999")]
    ])
    db_session.add(SchemeBenchmark(scheme_id=SID, declared_benchmark_name="Nifty 50",
                                  mapped_index_key="nifty_50", match_quality="exact",
                                  verified_on=date(2026, 4, 1)))
    db_session.add_all([
        BenchmarkIndexHistory(index_name="nifty_50", return_type=BenchmarkReturnType.TRI,
                              date=date.fromisoformat(day), value=Decimal(value))
        for day, value in [("2026-02-26", "100"), ("2026-03-30", "110")]
    ])
    db_session.add(BenchmarkIndexHistory(index_name="nifty_50", return_type=BenchmarkReturnType.PRICE,
                                       date=date(2026, 1, 30), value=Decimal("999")))
    db_session.flush()
    return db_session


def payload(db):
    from app.services.explore.calc_series import calc_series
    return calc_series(db, UID, SID, now=NOW).model_dump(mode="json")


def test_series_is_monthly_and_sorted(fund):
    result = payload(fund)
    assert result == json.loads((Path(__file__).parents[2] / "golden/explore/calc_series.json").read_text())
    assert [p["date"] for p in result["fund"]] == ["2026-01-31", "2026-02-28", "2026-03-31"]


def test_benchmark_series_aligned_to_same_dates(fund):
    result = payload(fund)
    assert [p["date"] for p in result["benchmark"]] == [p["date"] for p in result["fund"]]
    assert [p["value"] for p in result["benchmark"]] == [None, "100.000000", "110.000000"]


def test_young_fund_reports_longest_period(fund):
    result = payload(fund)
    assert result["first_price_date"] == "2026-01-15"
    assert result["longest_period_months"] == 2


def test_no_float_in_payload(fund):
    def check(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            for child in value.values():
                check(child)
        elif isinstance(value, list):
            for child in value:
                check(child)
    check(json.loads(json.dumps(payload(fund))))


def test_no_category_series_is_explicit(fund):
    result = payload(fund)
    assert result["category_average"] is None
    assert result["category_average_reason"] == "not_available"


def test_missing_month_carries_last_stored_price(fund):
    fund.query(NavHistory).filter(NavHistory.date == date(2026, 2, 27)).delete()
    result = payload(fund)
    assert result["fund"][1] == {"date": "2026-02-28", "value": "10.0000", "data_flags": ["stale"]}


def test_no_prices_or_mapping(fund):
    fund.query(NavHistory).delete()
    fund.query(SchemeBenchmark).delete()
    result = payload(fund)
    assert result["fund"] == []
    assert result["first_price_date"] is None
    assert result["longest_period_months"] == 0


def test_last_price_before_month_end_still_represents_that_month(fund):
    fund.query(NavHistory).filter(NavHistory.date >= date(2026, 3, 31)).delete()
    result = payload(fund)
    assert result["fund"][-1] == {
        "date": "2026-03-31", "value": "12.0000", "data_flags": ["stale"],
    }


def test_unknown_scheme_is_404(db_session):
    from app.services.explore.calc_series import calc_series
    with pytest.raises(HTTPException) as error:
        calc_series(db_session, UID, SID, now=NOW)
    assert error.value.status_code == 404


def test_stale_uses_fund_page_whole_day_threshold():
    from app.services.explore.calc_series import _aligned
    from app.services.home.movers import STALE_FEED_DAYS
    target = date(2026, 5, 31)
    for age in (2, 3, STALE_FEED_DAYS, STALE_FEED_DAYS + 1):
        result = _aligned([(target - timedelta(days=age), Decimal("10"))], [target])
        assert result[0].data_flags == (["stale"] if age > STALE_FEED_DAYS else [])


def test_benchmark_loads_only_window_and_single_carry_seed(fund, monkeypatch):
    from app.services.explore import calc_series as service
    old_dates = [date(2025, 1, 1) + timedelta(days=i) for i in range(100)]
    seed = date(2025, 12, 30)
    bound = date(2025, 12, 31)
    for day in [*old_dates, seed, bound]:
        fund.add(BenchmarkIndexHistory(index_name="nifty_50", return_type=BenchmarkReturnType.TRI,
                                       date=day, value=Decimal("90")))
    fund.flush()
    original = service._aligned
    loaded = []

    def capture(rows, targets):
        loaded.append([row[0] for row in rows])
        return original(rows, targets)

    monkeypatch.setattr(service, "_aligned", capture)
    result = payload(fund)
    assert loaded[0] == [seed, bound, date(2026, 2, 26), date(2026, 3, 30)]
    assert result["benchmark"][0]["value"] == "90.000000"


def test_benchmark_carries_seed_when_window_has_no_prices(fund):
    fund.query(BenchmarkIndexHistory).delete()
    fund.add(BenchmarkIndexHistory(index_name="nifty_50", return_type=BenchmarkReturnType.TRI,
                                   date=date(2025, 12, 30), value=Decimal("88")))
    fund.flush()
    assert [p["value"] for p in payload(fund)["benchmark"]] == ["88.000000"] * 3
