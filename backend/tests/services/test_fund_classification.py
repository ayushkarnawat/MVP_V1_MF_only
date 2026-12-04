import csv
from dataclasses import FrozenInstanceError
from pathlib import Path
from time import perf_counter

import pytest

from app.services.fund_classification import (
    AssetClass,
    ClassSource,
    DebtType,
    FundClass,
    classify_fund,
)


# Section 4's category answers; generic wrappers have no underlying-name hint here.
_SECTION4 = [
    ("Debt Scheme - Overnight Fund", "debt", "overnight_liquid", "specified"),
    ("Debt Scheme - Liquid Fund", "debt", "overnight_liquid", "specified"),
    ("Debt Scheme - Money Market Fund", "debt", "money_market", "specified"),
    ("Debt Scheme - Ultra Short Term Fund", "debt", "money_market", "specified"),
    ("Debt Scheme - Ultra Short to Short Term Fund", "debt", "short_term", "specified"),
    ("Debt Scheme - Low Duration Fund", "debt", "short_term", "specified"),
    ("Debt Scheme - Short Term Fund", "debt", "short_term", "specified"),
    ("Debt Scheme - Floating Interest Rates Fund", "debt", "short_term", "specified"),
    ("Debt Scheme - Banking and PSU Debt Fund", "debt", "short_term", "specified"),
    ("Debt Scheme - Corporate Bond Fund", "debt", "medium_long", "specified"),
    ("Debt Scheme - Dynamic Term Fund", "debt", "medium_long", "specified"),
    ("Debt Scheme - 10-year Constant Maturity Gilt Fund", "debt", "government", "specified"),
    ("Debt Scheme - Credit Risk Fund", "debt", "credit_risk", "specified"),
    ("Debt Scheme - Sectoral Fund", "debt", None, "specified"),
    ("Debt Scheme - Fixed Term Plan", "debt", "fixed_maturity", "specified"),
    ("Index Funds - Debt Funds", "debt", "target_maturity", "specified"),
    ("Other Scheme - Index Funds", "other", None, "other"),
    ("Exchange Traded Funds (ETFs) - Debt ETF", "debt", None, "specified"),
    ("Other Scheme - FoF Domestic", "other", None, "fof"),
    ("Hybrid Scheme - Arbitrage Fund", "arbitrage", None, "equity_oriented"),
    ("Hybrid Scheme - Equity Savings", "hybrid", None, "equity_oriented"),
    ("Hybrid Scheme - Conservative Hybrid Fund", "hybrid", None, "hybrid"),
    ("Solution Oriented Scheme - Children's Fund", "hybrid", None, "hybrid"),
    ("Solution Oriented Scheme - Retirement Fund", "hybrid", None, "hybrid"),
    ("Life Cycle Funds - Life Cycle Fund with Maturity of 10 Years", "hybrid", None, "hybrid"),
    ("Debt Scheme - Other Debt Scheme", "debt", None, "specified"),
]


@pytest.mark.parametrize("heading,asset,debt,tax", _SECTION4)
def test_every_section4_heading_lands_where_the_table_says(heading, asset, debt, tax):
    spellings = [heading]
    for singular, plural in (
        ("Debt Scheme", "Income/Debt Oriented Schemes"),
        ("Hybrid Scheme", "Hybrid Schemes"),
        ("Solution Oriented Scheme", "Solution Oriented Schemes **"),
    ):
        if heading.startswith(singular + " - "):
            spellings.append(heading.replace(singular, plural, 1))
    for spelling in spellings:
        result = classify_fund(spelling)
        assert (result.asset_class, result.debt_type, result.tax_class) == (asset, debt, tax)
        assert result.source is ClassSource.CATEGORY


@pytest.mark.parametrize("category", ["Overnight Fund", "Liquid Fund"])
def test_overnight_and_liquid_are_overnight_liquid(category):
    assert classify_fund(f"Debt Scheme - {category}").debt_type is DebtType.OVERNIGHT_LIQUID


@pytest.mark.parametrize("category", ["Ultra Short to Short Term Fund", "Low Duration Fund"])
def test_ultra_short_to_short_term_and_old_low_duration_are_both_short_term(category):
    assert classify_fund(f"Debt Scheme - {category}").debt_type is DebtType.SHORT_TERM


@pytest.mark.parametrize("category", ["Gilt", "Debt Scheme - Gilt Fund", "Income/Debt Oriented Schemes - 10-year Constant Maturity Gilt Fund"])
def test_gilt_and_10y_gilt_are_government(category):
    assert classify_fund(category).debt_type is DebtType.GOVERNMENT


def test_credit_risk_is_not_corporate_bond():
    assert classify_fund("Debt Scheme - Credit Risk Fund").debt_type is DebtType.CREDIT_RISK
    assert classify_fund("Debt Scheme - Corporate Bond Fund").debt_type is DebtType.MEDIUM_LONG


@pytest.mark.parametrize("category,name", [
    ("Income/Debt Oriented Schemes - Fixed Term Plan", "Gamma Series 312"),
    ("Income", "Gamma FMP Series 312 (1,100 days)"),
    ("Income", "Gamma Income Series 312"),
])
def test_fmp_and_close_ended_income_are_fixed_maturity(category, name):
    result = classify_fund(category, name)
    assert result.asset_class is AssetClass.DEBT
    assert result.debt_type is DebtType.FIXED_MATURITY


def test_arbitrage_is_own_class_taxed_equity_oriented():
    assert classify_fund("Hybrid Schemes - Arbitrage Fund") == FundClass(
        AssetClass.ARBITRAGE, None, "equity_oriented", ClassSource.CATEGORY, False,
    )


def test_equity_savings_is_hybrid_not_equity():
    result = classify_fund("Hybrid Schemes - Equity Savings Fund")
    assert result.asset_class is AssetClass.HYBRID
    assert result.tax_class == "equity_oriented"


@pytest.mark.parametrize("heading", ["Debt Scheme - Unseen Future Fund", "", None])
def test_unknown_heading_is_other_with_source_unknown_heading(heading, caplog):
    result = classify_fund(heading)
    assert result == FundClass(AssetClass.OTHER, None, "other", ClassSource.UNKNOWN_HEADING, True)
    assert len(caplog.records) == 1
    assert caplog.records[0].getMessage() == f"CLASS_UNKNOWN_HEADING heading={heading!r}"


def test_fund_class_is_frozen():
    result = classify_fund("Debt Scheme - Liquid Fund")
    with pytest.raises(FrozenInstanceError):
        result.tax_class = "other"


@pytest.mark.parametrize("heading,asset,tax", [
    ("Equity Schemes - Large Cap Fund", "equity", "equity_oriented"),
    ("Index Funds - Equity Funds", "equity", "equity_oriented"),
    ("Other Scheme - Gold ETF", "gold", "gold"),
    ("Exchange Traded Funds (ETFs) - Silver ETF", "silver", "gold"),
    ("Other Scheme - FoF Overseas", "overseas", "international"),
    ("Hybrid Scheme - Aggressive Hybrid Fund", "hybrid", "equity_oriented"),
    ("Debt Scheme - Floater Fund", "debt", "specified"),
    ("Debt Scheme - Sectoral Debt Fund", "debt", "specified"),
])
def test_other_specific_categories_have_category_tax_answer(heading, asset, tax):
    result = classify_fund(heading)
    assert (result.asset_class, result.tax_class, result.source) == (asset, tax, ClassSource.CATEGORY)


@pytest.mark.parametrize("category,debt", [
    ("Ultra Short Duration Fund", "money_market"),
    ("Short Duration Fund", "short_term"),
    ("Floater Fund", "short_term"),
    ("Medium Duration Fund", "medium_long"),
    ("Medium Term Fund", "medium_long"),
    ("Medium to Long Duration Fund", "medium_long"),
    ("Medium to Long Term Fund", "medium_long"),
    ("Long Duration Fund", "medium_long"),
    ("Long Term Fund", "medium_long"),
    ("Dynamic Bond", "medium_long"),
])
def test_section4_grouped_heading_spellings(category, debt):
    for prefix in ("Debt Scheme", "Income/Debt Oriented Schemes"):
        result = classify_fund(f"{prefix} - {category}")
        assert result == FundClass(AssetClass.DEBT, DebtType(debt), "specified", ClassSource.CATEGORY, False)


def test_classify_14486_rows_under_two_seconds():
    fixture = Path(__file__).parents[1] / "fixtures/classification/amfi_rows_2026-11-28.tsv"
    with fixture.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    assert len(rows) >= 14486
    start = perf_counter()
    results = [classify_fund(row["heading"], row["scheme_name"]) for row in rows]
    elapsed = perf_counter() - start
    assert len(results) == len(rows)
    assert elapsed < 2, f"{len(rows)} rows took {elapsed:.3f}s"
