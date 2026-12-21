import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme
from app.services.analytics.risk_metrics import years_ago
from app.services.fund_page.performance import MAX_POINTS, months_back

SID = UUID("00000000-0000-0000-0000-000000000418")
UID = UUID("00000000-0000-0000-0000-000000000001")
NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)
GOLDEN = Path(__file__).parents[2] / "golden/explore/growth.json"

@pytest.fixture
def fund(db_session):
    db_session.add(Scheme(id=SID, name="Meadow Growth", amc_name="Meadow AMC", sebi_category="Equity Scheme - Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    for day, nav, tri in [("2020-11-30", "10", "1000"), ("2021-11-30", "11", "1100"), ("2023-11-30", "14", "1300"), ("2025-11-30", "18", "1600"), ("2026-05-30", "20", "1700"), ("2026-08-30", "22", "1800"), ("2026-10-30", "24", "1900"), ("2026-11-30", "25", "2000")]:
        db_session.add(NavHistory(scheme_id=SID, date=date.fromisoformat(day), nav=Decimal(nav)))
        db_session.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI, date=date.fromisoformat(day), value=Decimal(tri)))
    db_session.add(NavHistory(scheme_id=SID, date=date(2026, 12, 1), nav=Decimal("999")))
    db_session.flush()
    return db_session

def payload(db, period="1Y"):
    from app.services.explore.growth import growth
    return growth(db, SID, period, now=NOW).model_dump(mode="json")

def test_default_rebases_and_explicit_category(fund):
    from app.services.explore.growth import growth
    result = growth(fund, SID, now=NOW)
    assert result.period == "1Y"
    assert result.points[0].fund == result.points[0].benchmark == "10000.00"
    assert result.category_average is None and result.category_average_reason == "not_available"
    assert result.end_date == date(2026, 11, 30)

@pytest.mark.parametrize("period", ["1M", "3M", "6M", "1Y", "3Y", "5Y", "10Y", "max"])
def test_period_anchors(fund, period):
    end, first = date(2026, 11, 30), date(2010, 11, 30)
    target = first if period == "max" else (months_back(end, int(period[:-1])) if period.endswith("M") else years_ago(end, int(period[:-1])))
    fund.add(NavHistory(scheme_id=SID, date=first, nav=Decimal(5)))
    if target != first and fund.query(NavHistory).filter_by(scheme_id=SID, date=target).first() is None:
        fund.add(NavHistory(scheme_id=SID, date=target, nav=Decimal(9)))
    fund.flush()
    result = payload(fund, period)
    assert result["start_date"] == target.isoformat() and not result["clamped"]
    assert result["points"][0]["date"] == target.isoformat()

def test_anchor_on_or_before(fund):
    fund.query(NavHistory).filter(NavHistory.date == date(2025, 11, 30)).update({NavHistory.date: date(2025, 11, 28)})
    assert payload(fund)["start_date"] == "2025-11-28"

def test_young_clamps(fund):
    result = payload(fund, "10Y")
    assert result["clamped"] and result["start_date"] == "2020-11-30"

def test_daily_weekly_thinning(fund):
    fund.query(NavHistory).delete()
    start, end = date(2010, 11, 30), date(2026, 11, 30)
    for i in range((end-start).days+1):
        fund.add(NavHistory(scheme_id=SID, date=start+timedelta(days=i), nav=Decimal(10)+Decimal(i)/1000))
    fund.flush()
    assert len(payload(fund, "1M")["points"]) == 32
    for period in ("1Y", "3Y", "max"):
        result = payload(fund, period)
        assert len(result["points"]) <= MAX_POINTS
        assert result["points"][0]["date"] == result["start_date"]
        assert result["points"][-1]["date"] == end.isoformat()
    assert len(payload(fund, "3Y")["points"]) < 160

@pytest.mark.parametrize("reason", ["no_category_benchmark", "benchmark_history_short"])
def test_benchmark_reasons(fund, reason):
    if reason == "no_category_benchmark":
        fund.get(Scheme, SID).sebi_category = "Debt Scheme - Liquid Fund"
    else:
        fund.query(BenchmarkIndexHistory).filter(BenchmarkIndexHistory.date <= date(2025, 11, 30)).delete()
    fund.flush()
    result = payload(fund)
    assert result["benchmark"]["reason"] == reason
    assert all(p["benchmark"] is None for p in result["points"])

def test_empty_and_invalid(fund):
    fund.query(NavHistory).delete()
    assert payload(fund) == {"status": "unavailable", "reason": "no_prices"}
    fund.add(NavHistory(scheme_id=SID, date=NOW.date(), nav=Decimal(0)))
    fund.flush()
    assert payload(fund) == {"status": "unavailable", "reason": "price_data_invalid"}

def test_leading_nonpositive_skipped_decimal_exact(fund):
    fund.query(NavHistory).delete()
    for day, nav in [("2025-11-28", "0"), ("2025-11-29", "-1"), ("2025-11-30", "10"), ("2026-11-30", "12.5")]:
        fund.add(NavHistory(scheme_id=SID, date=date.fromisoformat(day), nav=Decimal(nav)))
    fund.flush()
    result = payload(fund)
    assert result["start_date"] == "2025-11-30" and result["points"][-1]["fund"] == "12500.00"

def test_unknown(db_session):
    with pytest.raises(HTTPException) as error:
        payload(db_session)
    assert error.value.status_code == 404

def test_golden(fund):
    assert payload(fund) == json.loads(GOLDEN.read_text())

@pytest.mark.parametrize("gap", [15, 20])
def test_stale_benchmark_feed_is_unavailable(fund, gap):
    fund.query(BenchmarkIndexHistory).filter(BenchmarkIndexHistory.date >= date(2026, 10, 30)).delete()
    fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                   date=NOW.date() - timedelta(days=gap), value=Decimal("1950")))
    fund.flush()
    result = payload(fund)
    assert (result["benchmark"]["status"], result["benchmark"]["reason"]) == ("unavailable", "benchmark_stale")
    assert all(point["benchmark"] is None for point in result["points"])
