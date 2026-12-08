"""H4-17: stored glance facts and the category benchmark, never a new ranking."""
import ast
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, ExploreFundMetrics, NavHistory, Scheme, SchemeFacts
from app.services.fund_page.schemas import plain
from tests.services.explore.test_overview import fund, SID, UID, NOW, payload


def metrics(db, **changes):
    values = dict(scheme_id=SID, name="Meadow Growth", amc_name="Meadow AMC",
                  eligibility="ok", category_key="flexi_cap", plan_type="direct",
                  option_kind="growth", family_key="meadow", is_live=True,
                  ret_3y=Decimal("25"), rank_3y=1, rank_3y_total=44,
                  computed_at=NOW, formula_version="test")
    values.update(changes)
    db.add(ExploreFundMetrics(**values))
    db.flush()


def rank_on(db):
    db.add(AppSetting(key="explore.rank_visible.fund_page", value=True,
                      effective_from=date(2026, 1, 1), approved_by="test"))
    db.flush()


def test_rank_hidden_by_default_even_when_stored(fund):
    metrics(fund)
    assert payload(fund)["glance"]["category_rank"] is None


def test_rank_reads_stored_three_year_rank(fund):
    rank_on(fund)
    metrics(fund)
    assert payload(fund)["glance"]["category_rank"] == {
        "status": "ready", "rank": 1, "peers": 44, "basis": "ret_3y",
    }


@pytest.mark.parametrize("changes,reason", [
    ({"ret_3y": None}, "history_under_3_years"),
    ({"rank_3y": None}, "not_ranked"),
])
def test_rank_missing_basis(fund, changes, reason):
    rank_on(fund)
    metrics(fund, **changes)
    assert payload(fund)["glance"]["category_rank"] == {"status": "unavailable", "reason": reason}


def test_idcw_page_is_not_ranked_through_growth_twin(fund):
    from app.services.explore.overview import overview
    rank_on(fund)
    metrics(fund)
    twin = UUID(int=501)
    fund.add(Scheme(id=twin, name="Meadow IDCW", amc_name="Meadow AMC",
                    sebi_category="Flexi Cap Fund", plan_type=SchemePlanType.DIRECT,
                    family_key="meadow", option_kind="idcw_payout"))
    fund.flush()
    result = overview(fund, UID, twin, now=NOW).model_dump(mode="json")
    assert result["glance"]["category_rank"] == {"status": "unavailable", "reason": "not_ranked"}


def test_no_metrics_is_not_ranked(fund):
    rank_on(fund)
    assert payload(fund)["glance"]["category_rank"] == {"status": "unavailable", "reason": "not_ranked"}


@pytest.mark.parametrize("status,word,expected", [
    ("extracted", " very high ", ("Very High", "2026-10-31", "100.00", "500.00")),
    ("extracted", "unknown", (None, None, "100.00", "500.00")),
    ("no_source", " very high ", (None, None, None, None)),
])
def test_only_extracted_facts_and_known_riskometer(fund, status, word, expected):
    fund.add(SchemeFacts(scheme_id=SID, extraction_status=status, riskometer=word,
                         as_of=date(2026, 10, 31), min_sip=Decimal("100"), min_lumpsum=Decimal("500")))
    fund.flush()
    glance = payload(fund)["glance"]
    assert tuple(glance[k] for k in ("riskometer", "riskometer_as_of", "min_sip", "min_lumpsum")) == expected


def test_benchmark_matches_facts_and_subtracts_before_rounding(fund):
    fund.get(Scheme, SID).sebi_category = "Equity Scheme - Flexi Cap Fund"
    for day, value in [(date(2023, 11, 29), "1000"), (date(2026, 11, 29), "1500")]:
        fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                       date=day, value=Decimal(value)))
    fund.flush()
    result = payload(fund)
    benchmark = result["glance"]["benchmark"]
    fund_raw = ((Decimal(20) / Decimal(10)) ** (Decimal(365) / Decimal((date(2026, 11, 30) - date(2023, 11, 30)).days)) - 1) * 100
    bench_raw = ((Decimal(1500) / Decimal(1000)) ** (Decimal(365) / Decimal((date(2026, 11, 29) - date(2023, 11, 29)).days)) - 1) * 100
    assert benchmark == {"status": "ready", "label": "Nifty 500",
                         "fund_pct": result["facts"]["return_3y_pct"],
                         "benchmark_pct": plain(bench_raw, 4), "difference_pts": plain(fund_raw - bench_raw, 4)}


@pytest.mark.parametrize("state,reason", [
    ("short", "history_under_3_years"), ("category", "no_category_benchmark"),
    ("benchmark", "benchmark_history_short"), ("empty", "no_prices"), ("invalid", "price_data_invalid"), ("stale", "benchmark_stale"),
])
def test_benchmark_unavailable_reasons(fund, state, reason):
    fund.get(Scheme, SID).sebi_category = "Equity Scheme - Flexi Cap Fund"
    if state == "short":
        fund.query(NavHistory).filter(NavHistory.date < date(2025, 1, 1)).delete()
    elif state == "category":
        fund.get(Scheme, SID).sebi_category = "Unknown category"
    elif state == "benchmark":
        fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                       date=date(2025, 1, 1), value=Decimal(1000)))
    elif state == "empty":
        fund.query(NavHistory).delete()
    elif state == "stale":
        for day, value in [(date(2023, 11, 29), "1000"), (date(2026, 11, 10), "1500")]:
            fund.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                           date=day, value=Decimal(value)))
    else:
        fund.query(NavHistory).filter_by(date=date(2023, 11, 30)).update({"nav": Decimal(0)})
    fund.flush()
    assert payload(fund)["glance"]["benchmark"] == {"status": "unavailable", "reason": reason}


def test_glance_has_no_float_arithmetic():
    from app.services.explore import glance
    tree = ast.parse(Path(glance.__file__).read_text(encoding="utf-8"))
    assert not any(isinstance(n, ast.Constant) and isinstance(n.value, float) or
                   isinstance(n, ast.Name) and n.id == "float" for n in ast.walk(tree))
