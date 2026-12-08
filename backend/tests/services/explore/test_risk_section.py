import ast
import json
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException
from sqlalchemy import event

from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, ExploreFundMetrics, IndexPeMonthly, NavHistory, Scheme
from app.services.explore.risk_section import risk_section
from app.services.fund_page.schemas import plain

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
SID = UUID(int=101)
UID = UUID(int=1)
CATEGORY = "Equity Scheme - Flexi Cap Fund"
KEYS = ["volatility_3y", "sharpe_3y", "sortino", "beta", "max_drawdown_3y", "down_capture",
        "alpha", "up_capture", "information_ratio", "r_squared"]
ORACLES = [
    ["150.000112649815", "49.998956917469", "10.247205006341", "3.982603798818", "0.089951376701", "0.999999999801"],
    ["124.161896826000", "78.342595900239", "6.219836783626", "1.387576458281", "0.041973786016", "0.992867108067"],
    ["98.314654559959", "96.705738488446", "-0.000007891879", "-0.029899865491", "0.000006506771", "0.965587100838"],
    ["74.161683055022", "118.343280341612", "-5.517636893388", "-1.072568552080", "-0.041967540148", "0.989333856800"],
    ["47.456618770560", "145.088083803842", "-5.000019486951", "-1.883568462716", "-0.089941866826", "0.893021462836"],
    ["174.162131906763", "38.343448389805", "7.883747991651", "6.350865634032", "0.125914216012", "0.994898520540"],
]
STORED = [
    ["13.2", "1.12", "-24.8", "0.91", "24.6", "4.1", "5000"],
    ["14.1", "1.20", "-26.0", "1.00", "23", "3.8", "9000"],
    ["15", "0.94", "-28.3", "1.05", "22", "3.5", "7000"],
    ["15.5", "0.80", "-29", "1.10", "26", "4.4", "3000"],
    ["16", "0.70", "-30", "0.85", "21", "3", "1000"],
    ["12", "1.30", "-22", "0.95", "25", "4", "8000"],
]


@pytest.fixture
def fund(db_session):
    from app.services.explore.pool_monthly import month_grid
    grid = month_grid(date(2026, 11, 30), 37)
    recipes = [("0.03", "-0.005", 0), ("0.025", "-0.008", 1), ("0.02", "-0.01", 2),
               ("0.015", "-0.012", 1), ("0.01", "-0.015", 3), ("0.035", "-0.004", 1)]
    for j in range(7):
        sid = UUID(int=101 + j)
        db_session.add(Scheme(id=sid, name=f"F{j + 1}", amc_name="Fiction AMC", sebi_category=CATEGORY,
                              family_key=f"family{j}", plan_type=SchemePlanType.DIRECT, option_kind="growth"))
    db_session.flush()
    for j in range(7):
        sid = UUID(int=101 + j)
        values = dict(zip(["volatility_3y", "sharpe_3y", "max_drawdown_3y", "beta_3y", "pe", "pb", "aum"],
                          map(Decimal, STORED[j]))) if j < 6 else {"aum": Decimal(2000)}
        db_session.add(ExploreFundMetrics(scheme_id=sid, name=f"F{j + 1}", amc_name="Fiction AMC",
            family_key=f"family{j}", category_key=CATEGORY, plan_type="direct", option_kind="growth",
            is_live=True, eligibility="ok", is_index_fund=False, nav_date=grid[-1], benchmark_key="nifty_500",
            computed_at=NOW, formula_version="test",
            pe_basis="trailing" if j < 6 else None, pb_basis="trailing" if j < 6 else None,
            holdings_as_of=date(2026, 10, 31) if j == 0 else None, **values))
        up, down, scale = recipes[j if j < 6 else 1]
        price = Decimal(100)
        for i, day in enumerate(grid):
            if i:
                rate = Decimal(up if i % 2 else down) + Decimal((i * 7) % 5 - 2) / Decimal(1000) * scale
                price = (price * (1 + rate)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            if j != 6 or i >= 7:
                db_session.add(NavHistory(scheme_id=sid, date=day, nav=price))
    benchmark = Decimal(1000)
    for i, day in enumerate(grid):
        if i:
            benchmark = (benchmark * (1 + Decimal("0.02" if i % 2 else "-0.01"))).quantize(
                Decimal("0.000001"), rounding=ROUND_HALF_UP)
        db_session.add_all([
            BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI, date=day, value=benchmark),
            BenchmarkIndexHistory(index_name="tbill_91d", return_type=BenchmarkReturnType.PRICE, date=day, value=Decimal(6)),
        ])
    db_session.add(IndexPeMonthly(index_key="nifty_500", month=date(2026, 11, 1), pe=Decimal("22.8"), source="NSE"))
    db_session.flush()
    return db_session


def payload(db, sid=SID):
    return risk_section(db, sid, now=NOW).model_dump(mode="json")


def metrics(db, sid=SID):
    return {m["key"]: m for m in payload(db, sid)["metrics"]}


def golden():
    return json.loads((Path(__file__).parents[2] / "golden/explore/risk.json").read_text(encoding="utf-8"))


def test_each_number_has_category_placement(fund):
    result = payload(fund)
    assert [m["key"] for m in result["metrics"]] == KEYS
    assert result["metrics"] == golden()["metrics"]


def test_under_36_months_marks_provisional_or_unavailable(fund):
    days = sorted(r.date for r in fund.query(NavHistory).filter_by(scheme_id=SID))
    fund.query(NavHistory).filter(NavHistory.scheme_id == SID, NavHistory.date < days[-30]).delete()
    result = payload(fund)
    assert result["window"]["state"] == "provisional"
    assert result["window"]["months_used"] == 29
    assert all(m["value"] is not None and m["placement"] is None and
               m["placement_reason"] == "window_shorter_than_peers" for m in result["metrics"])
    fund.query(NavHistory).filter(NavHistory.scheme_id == SID, NavHistory.date < days[-20]).delete()
    assert payload(fund) == {"status": "unavailable", "reason": "history_under_24_months"}


def test_uses_tbill_series_not_typed_rate(fund, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "risk_free_rate", Decimal("0.5"))
    assert metrics(fund)["sortino"]["value"] == "3.9826"
    fund.query(BenchmarkIndexHistory).filter_by(index_name="tbill_91d").update({"value": Decimal("3.30")})
    changed = metrics(fund)
    assert (changed["sortino"]["value"], changed["sortino"]["category_median"]) == ("6.6051", "1.8042")
    assert (changed["alpha"]["value"], changed["alpha"]["category_median"]) == ("8.5486", "2.0097")
    for key in KEYS:
        if key not in ("sortino", "alpha"):
            assert changed[key] == next(m for m in golden()["metrics"] if m["key"] == key)
    fund.query(BenchmarkIndexHistory).filter_by(index_name="tbill_91d").delete()
    result = metrics(fund)
    for key in ("sortino", "alpha"):
        assert result[key]["reason"] == "risk_free_series_missing"
        assert result[key]["value"] is None and result[key]["placement"] is None
    assert result["up_capture"]["value"] == "150.0001"


def test_peer_flag_respected(fund):
    assert payload(fund)["peers"] == {"pool_size": 7, "ranked": 6, "flag": "small_peer_group"}
    for j in range(4):
        sid = UUID(int=201 + j)
        fund.add(Scheme(id=sid, name=f"Extra{j}", amc_name="Fiction AMC", sebi_category=CATEGORY))
        fund.flush()
        row = fund.get(ExploreFundMetrics, SID)
        fund.add(ExploreFundMetrics(**{c.name: getattr(row, c.name) for c in row.__table__.columns if c.name != "scheme_id"}, scheme_id=sid))
        fund.add_all([NavHistory(scheme_id=sid, date=r.date, nav=r.nav) for r in fund.query(NavHistory).filter_by(scheme_id=SID)])
    fund.flush()
    assert payload(fund)["peers"]["flag"] == "none"
    fund.query(ExploreFundMetrics).filter(ExploreFundMetrics.scheme_id.in_([UUID(int=i) for i in [105, 106, 201, 202, 203, 204]])).delete()
    result = payload(fund)
    assert result["peers"]["flag"] == "not_ranked"
    assert all(m["placement"] is None and m["placement_reason"] == "pool_under_minimum" and
               m["category_median"] is None for m in result["metrics"])


def test_oracle_values_for_all_six_funds(fund):
    from app.services.explore.pool_monthly import load_pool_monthly, monthly_returns, effective_annual_from_tbill
    from app.services import metrics as library
    data = load_pool_monthly(fund, [UUID(int=i) for i in range(101, 107)], benchmark_key="nifty_500",
                             tbill_series="tbill_91d", reference=date(2026, 11, 30), points=37)
    b = monthly_returns(data.benchmark)
    rf = [effective_annual_from_tbill(x) for x in data.tbill_pct]
    for j, expected in enumerate(ORACLES):
        f = monthly_returns(data.prices[UUID(int=101 + j)])
        actual = [library.capture(f, b, "up"), library.capture(f, b, "down"), library.information_ratio(f, b),
                  library.sortino(f, rf), library.alpha(f, b, rf[1:]), library.r_squared(f, b)]
        assert all(abs(a - Decimal(e)) < Decimal("1e-9") for a, e in zip(actual, expected))
        section = metrics(fund, UUID(int=101 + j))
        for key, value in zip(["up_capture", "down_capture", "information_ratio", "sortino", "alpha", "r_squared"], expected):
            assert section[key]["value"] == plain(Decimal(value) * (100 if key == "alpha" else 1), 4)


def test_down_capture_is_lower_is_better(fund):
    assert metrics(fund, UUID(int=106))["down_capture"]["placement"]["pct"] == "100.0"


def test_beta_and_r_squared_have_no_direction(fund):
    result = metrics(fund)
    assert result["beta"]["better"] == result["r_squared"]["better"] == "none"


def test_peers_without_full_window_are_not_ranked(fund):
    assert all(m["placement"]["peers"] == 6 for m in payload(fund)["metrics"])
    assert payload(fund, UUID(int=107))["window"]["months_used"] == 29


def test_no_category_benchmark(fund):
    row = fund.get(ExploreFundMetrics, SID)
    row.benchmark_key = None
    fund.get(Scheme, SID).sebi_category = "Unknown category"
    fund.flush()
    result = metrics(fund)
    for key in ("down_capture", "alpha", "up_capture", "information_ratio", "r_squared"):
        assert result[key]["value"] is None and result[key]["reason"] == "no_category_benchmark"
    assert result["sortino"]["value"] == "3.9826"


def test_benchmark_history_short(fund):
    fund.query(BenchmarkIndexHistory).filter_by(index_name="nifty_500", date=date(2023, 11, 30)).delete()
    assert payload(fund)["benchmark"]["reason"] == "benchmark_history_short"
    assert metrics(fund)["up_capture"]["value"] is None


def test_stored_metrics_read_not_recomputed(fund):
    fund.get(ExploreFundMetrics, SID).sharpe_3y = Decimal("123")
    fund.flush()
    assert metrics(fund)["sharpe_3y"]["value"] == "123.0000"


def test_metrics_not_ready(fund):
    fund.query(ExploreFundMetrics).delete()
    assert payload(fund) == {"status": "unavailable", "reason": "metrics_not_ready"}


def test_idcw_reads_growth_twin(fund):
    twin = UUID(int=501)
    fund.add(Scheme(id=twin, name="F1 IDCW", amc_name="Fiction AMC", sebi_category=CATEGORY,
                    family_key="family0", plan_type=SchemePlanType.DIRECT, option_kind="idcw_payout"))
    fund.flush()
    result = payload(fund, twin)
    assert result["basis_scheme_id"] == str(SID) and result["idcw_growth_twin"] is True
    assert result["metrics"] == golden()["metrics"]


def test_valuation_block(fund):
    assert payload(fund)["valuation"] == golden()["valuation"]
    fund.query(IndexPeMonthly).delete()
    assert payload(fund)["valuation"]["benchmark"] == {
        "key": "nifty_500", "pe": None, "month": None, "reason": "no_index_pe",
    }


def test_against_peers_order_and_cap(fund):
    assert payload(fund)["against_peers"] == golden()["against_peers"]


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as error:
        risk_section(db_session, SID, now=NOW)
    assert error.value.status_code == 404


def test_no_float_and_no_write(fund):
    calls = []
    def before_flush(*args):
        calls.append(True)
    event.listen(fund, "before_flush", before_flush)
    try:
        result = payload(fund)
        def check(value):
            if isinstance(value, dict):
                for child in value.values():
                    check(child)
            elif isinstance(value, list):
                for child in value:
                    check(child)
            else:
                assert value is None or type(value) in (str, int, bool)
        check(result)
        assert not calls and not fund.new and not fund.dirty and not fund.deleted
    finally:
        event.remove(fund, "before_flush", before_flush)
    root = Path(__file__).parents[3] / "app"
    for name in ("services/explore/peer_pool.py", "services/explore/pool_monthly.py", "services/explore/risk_section.py", "api/explore_risk.py"):
        tree = ast.parse((root / name).read_text(encoding="utf-8"))
        assert not any(isinstance(n, ast.Name) and n.id == "float" or
                       isinstance(n, ast.Constant) and type(n.value).__name__ == "float" for n in ast.walk(tree))


def test_golden_payload(fund):
    assert payload(fund) == golden()
