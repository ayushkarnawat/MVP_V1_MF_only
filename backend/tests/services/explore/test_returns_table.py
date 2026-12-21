import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from app.models.enums import BenchmarkReturnType
from app.models.reference import ExploreFundMetrics, NavHistory, BenchmarkIndexHistory, Scheme
from app.services.fund_page.schemas import plain
from tests.services.explore.test_growth import SID, UID, NOW, fund
from tests.services.explore.test_overview import fund as overview_fund
from tests.services.explore.test_rolling_stats import fund as rolling_fund

GOLDEN = Path(__file__).parents[2] / "golden/explore/returns.json"
KEYS = ["1M", "6M", "1Y", "3Y", "5Y", "10Y", "since_launch"]

@pytest.fixture
def peers(fund):
    for i in range(6):
        sid = SID if i == 0 else UUID(int=5000+i)
        if i:
            fund.add(Scheme(id=sid, name=f"Meadow Peer {i}", amc_name="Meadow AMC", sebi_category="Equity Scheme - Flexi Cap Fund"))
            fund.flush()
        fund.add(ExploreFundMetrics(scheme_id=sid, name=f"Meadow {i}", amc_name="Meadow AMC", category_key="Equity Scheme - Flexi Cap Fund", plan_type="direct", option_kind="growth", is_live=True, eligibility="ok", computed_at=NOW, formula_version="test", source_nav_date=date(2026, 11, 25+i), ret_1m=Decimal(i+1), ret_6m=Decimal(i+6), ret_1y=Decimal(i+10), ret_3y=Decimal(i+12), ret_5y=Decimal(i+14)))
    fund.flush()
    return fund

def payload(db):
    from app.services.explore.returns_table import returns_table
    return returns_table(db, SID, now=NOW).model_dump(mode="json")

def test_periods_and_annualisation(fund):
    result = payload(fund)
    assert [p["key"] for p in result["periods"]] == KEYS
    assert [p["annualised"] for p in result["periods"]] == [False, False, False, True, True, True, True]
    assert result["plan"] == "direct" and result["end_date"] == "2026-11-30"
    assert result["periods"][2]["fund_pct"] == "38.8889"

@pytest.mark.parametrize("days,annualised", [(365, False), (366, True)])
def test_since_launch_day_rule(fund, days, annualised):
    fund.query(NavHistory).delete()
    for day, nav in [(NOW.date()-timedelta(days=days), "10"), (NOW.date(), "12.5")]:
        fund.add(NavHistory(scheme_id=SID, date=day, nav=Decimal(nav)))
    fund.flush()
    assert payload(fund)["periods"][-1]["annualised"] is annualised

def test_too_new_has_no_anchor(fund):
    fund.query(NavHistory).filter(NavHistory.date < date(2026, 1, 1)).delete()
    for p in payload(fund)["periods"][3:6]:
        assert p["start_date"] is p["fund_pct"] is p["benchmark_pct"] is p["difference_pts"] is None

def test_difference_subtracted_before_rounding(fund):
    fund.query(BenchmarkIndexHistory).filter(BenchmarkIndexHistory.date == NOW.date()).update({BenchmarkIndexHistory.value: Decimal("2000.000640")})
    result = payload(fund)["periods"][2]
    raw_fund = (Decimal(25)/18-1)*100
    raw_bench = (Decimal("2000.000640")/1600-1)*100
    assert result["difference_pts"] == plain(raw_fund-raw_bench, 4)
    assert result["difference_pts"] != plain(Decimal(result["fund_pct"])-Decimal(result["benchmark_pct"]), 4)

def test_category_pool_mean_non_null_and_dates(peers):
    peers.get(ExploreFundMetrics, UUID(int=5005)).ret_1y = None
    peers.flush()
    result = payload(peers)
    assert result["category_pool_size"] == 6 and result["category_as_of"] == "2026-11-30" and result["category_reason"] is None
    assert [p["category_pct"] for p in result["periods"]] == ["3.5000", "8.5000", "12.0000", "14.5000", "16.5000", None, None]
    peers.query(ExploreFundMetrics).update({ExploreFundMetrics.ret_1m: None})
    assert payload(peers)["periods"][0]["category_pct"] is None

def test_category_unavailable_reasons(fund):
    assert payload(fund)["category_reason"] == "metrics_not_ready"

def test_category_under_minimum(peers):
    peers.query(ExploreFundMetrics).filter(ExploreFundMetrics.scheme_id != SID).delete()
    result = payload(peers)
    assert result["category_reason"] == "pool_under_minimum" and result["category_pool_size"] == 1
    assert all(p["category_pct"] is None for p in result["periods"])

def test_ten_year_matches_rolling(rolling_fund):
    from tests.services.explore.test_rolling_stats import SID as sid, NOW as now
    from app.services.explore.rolling_stats import rolling_stats
    from app.services.explore.returns_table import returns_table
    rolling_fund.add(NavHistory(scheme_id=sid, date=date(2016, 12, 30), nav=Decimal(10)))
    from app.models.enums import BenchmarkReturnType
    rolling_fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI, date=date(2016, 12, 30), value=Decimal(1000)))
    rolling_fund.flush()
    ten = rolling_stats(rolling_fund, sid, 36, now=now).ten_year
    row = returns_table(rolling_fund, sid, now=now).periods[5]
    assert (row.fund_pct, row.benchmark_pct, row.difference_pts) == (ten.fund_pct, ten.benchmark_pct, ten.difference_pts)

def test_three_year_matches_overview(overview_fund):
    from tests.services.explore.test_overview import SID as sid, NOW as now
    from app.services.explore.overview import overview
    from app.services.explore.returns_table import returns_table
    assert returns_table(overview_fund, sid, now=now).periods[3].fund_pct == str(overview(overview_fund, UID, sid, now=now).facts.return_3y_pct)

def test_growth_and_return_agree(fund):
    from app.services.explore.growth import growth
    chart = growth(fund, SID, "1Y", now=NOW)
    assert plain(Decimal(chart.points[-1].fund)/Decimal(chart.principal), 2) == plain(1+Decimal(payload(fund)["periods"][2]["fund_pct"])/100, 2)

@pytest.mark.parametrize("reason", ["no_category_benchmark", "benchmark_history_short"])
def test_benchmark_unavailable(fund, reason):
    if reason == "no_category_benchmark":
        fund.get(Scheme, SID).sebi_category = "Debt Scheme - Liquid Fund"
    else:
        fund.query(BenchmarkIndexHistory).filter(BenchmarkIndexHistory.date != date(2020, 11, 30)).delete()
    fund.flush()
    result = payload(fund)
    assert result["benchmark"]["reason"] == reason
    assert all(p["benchmark_pct"] is p["difference_pts"] is None for p in result["periods"])

def test_empty_and_invalid(fund):
    fund.query(NavHistory).delete()
    assert payload(fund) == {"status": "unavailable", "reason": "no_prices"}
    fund.add(NavHistory(scheme_id=SID, date=NOW.date(), nav=Decimal(0)))
    fund.flush()
    assert payload(fund) == {"status": "unavailable", "reason": "price_data_invalid"}

def test_golden(peers):
    assert payload(peers) == json.loads(GOLDEN.read_text())

@pytest.mark.parametrize("gap", [15, 20])
def test_stale_benchmark_feed_is_unavailable(fund, gap):
    fund.query(BenchmarkIndexHistory).filter(BenchmarkIndexHistory.date >= date(2026, 10, 30)).delete()
    fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                   date=NOW.date() - timedelta(days=gap), value=Decimal("1950")))
    fund.flush()
    result = payload(fund)
    assert (result["benchmark"]["status"], result["benchmark"]["reason"]) == ("unavailable", "benchmark_stale")
    assert all(p["benchmark_pct"] is None and p["difference_pts"] is None for p in result["periods"])
    assert result["periods"][2]["fund_pct"] == "38.8889"
