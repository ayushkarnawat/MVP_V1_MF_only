import csv
import uuid
from dataclasses import FrozenInstanceError
from datetime import date
from decimal import Decimal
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


def _mix(equity="0", debt="0", arbitrage="0"):
    from app.services.fund_classification import LookThroughMix

    return LookThroughMix(Decimal(equity), Decimal(debt), Decimal(arbitrage), date(2026, 10, 31))


@pytest.mark.parametrize("heading,name,mix", [
    ("Debt Scheme - Liquid Fund", "Beacon Liquid Fund", None),
    ("Other Scheme - Index Funds", "Delta Overseas Index Fund", None),
    ("Solution Oriented Scheme - Retirement Fund", "Echo Retirement Fund", _mix("90", "10")),
    ("Unknown new heading", "Alpha Fund", None),
])
def test_override_wins(heading, name, mix):
    override = FundClass(AssetClass.EQUITY, None, "other_debt", ClassSource.NAME, False, "Gold")
    result = classify_fund(heading, name, mix=mix, override=override)
    assert result == FundClass(AssetClass.EQUITY, None, "other_debt", ClassSource.OVERRIDE, False)
    assert result.scenario_class == "Gold"
    assert override.source is ClassSource.NAME


def test_no_override_unchanged():
    result = classify_fund("Debt Scheme - Liquid Fund", "Beacon Liquid Fund", override=None)
    assert result == FundClass(AssetClass.DEBT, DebtType.OVERNIGHT_LIQUID, "specified", ClassSource.CATEGORY, False)
    unknown = classify_fund("Unknown debt heading", "Beacon Liquid Fund")
    assert unknown == FundClass(AssetClass.OTHER, None, "other", ClassSource.UNKNOWN_HEADING, True)


def test_tax_class_override_column_wins_for_tax_class_alone():
    from types import SimpleNamespace
    from app.services.tax.classes import TaxClass, tax_class_for

    scheme = SimpleNamespace(sebi_category="Debt Scheme - Liquid Fund", name="Beacon Liquid Fund",
                             tax_class_override="equity_oriented")
    before = classify_fund(scheme.sebi_category, scheme.name)
    assert tax_class_for(scheme, date(2026, 12, 1)) is TaxClass.EQUITY_ORIENTED
    assert classify_fund(scheme.sebi_category, scheme.name) == before
    assert before.asset_class is AssetClass.DEBT
    assert before.debt_type is DebtType.OVERNIGHT_LIQUID
    assert before.source is ClassSource.CATEGORY
    assert before.tax_class == "specified"


def test_retirement_fund_with_equity_mix_is_hybrid_equity_oriented_via_look_through():
    result = classify_fund("Solution Oriented Scheme - Retirement Fund", "Test Income Plan", mix=_mix("65", "35"))
    assert result == FundClass(AssetClass.HYBRID, None, "equity_oriented", ClassSource.LOOK_THROUGH, False)


def test_retirement_income_plan_with_debt_mix_is_debt_via_look_through():
    result = classify_fund("Solution Oriented Scheme - Retirement Fund", "Test Equity Plan", mix=_mix("34", "66"))
    assert result == FundClass(AssetClass.DEBT, None, "specified", ClassSource.LOOK_THROUGH, False)


@pytest.mark.parametrize("heading", [
    "Solution Oriented Scheme - Children's Fund",
    "Children's Fund - Childrens' Fund",
    "Life Cycle Funds - Life Cycle Fund with Maturity of 10 Years",
    "Debt Scheme - Sectoral Debt Fund",
    "Debt Scheme - Other Debt Scheme",
    "Other Scheme - FoF Domestic",
    "Other Scheme - Index Funds",
    "Other Scheme - Other ETFs",
])
def test_generic_headings_use_mix_before_name(heading):
    result = classify_fund(heading, "Test Liquid Fund", mix=_mix("64.999", "20", "15.001"))
    assert result == FundClass(AssetClass.HYBRID, None, "hybrid", ClassSource.LOOK_THROUGH, False)


def test_mix_ignored_for_specific_headings():
    assert classify_fund("Debt Scheme - Liquid Fund", mix=_mix("100")) == classify_fund("Debt Scheme - Liquid Fund")
    assert classify_fund("New unknown heading", mix=_mix("100")) == classify_fund("New unknown heading")


def test_no_batch_returns_none(db_session):
    from app.services.fund_classification import look_through_mix

    assert look_through_mix(db_session, uuid.uuid4()) is None


def test_look_through_mix_reads_only_newest_batch_for_scheme(db_session):
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
    from app.services.fund_classification import LookThroughMix, look_through_mix

    schemes = [Scheme(name=f"Test Fund {n}", amc_name="Test AMC", sebi_category="Unclassified") for n in range(2)]
    db_session.add_all(schemes)
    db_session.flush()
    batches = [DisclosureBatch(scheme_id=schemes[n].id, as_of_date=as_of, amc_name="Test AMC",
                            status=DisclosureBatchStatus.WRITTEN)  # G1 R-P0: only finished batches classify
               for n, as_of in [(0, date(2026, 9, 30)), (0, date(2026, 10, 31)), (1, date(2026, 11, 30))]]
    db_session.add_all(batches)
    db_session.flush()
    rows = [(batches[0], AssetType.EQUITY_DOMESTIC, "100"),
            (batches[2], AssetType.DEBT, "100"),
            (batches[1], AssetType.EQUITY_DOMESTIC, "60.125"),
            (batches[1], AssetType.EQUITY_INTERNATIONAL, "4.875"),
            (batches[1], AssetType.DEBT, "20.001"),
            (batches[1], AssetType.CASH_EQUIVALENT, "5.999"),
            (batches[1], AssetType.DERIVATIVE, "-60.125"),
            (batches[1], AssetType.OTHER, "9")]
    db_session.add_all([SchemeHolding(batch_id=batch.id, instrument_name="Test Instrument",
                                     asset_type=kind, market_value=Decimal("1"), pct_to_nav=Decimal(pct))
                        for batch, kind, pct in rows])
    db_session.flush()
    assert look_through_mix(db_session, schemes[0].id) == LookThroughMix(
        Decimal("65.000"), Decimal("26.000"), Decimal("0"), date(2026, 10, 31),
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
    ("Debt Scheme - Fixed Maturity Plans", "debt", "fixed_maturity", "specified"),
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


def test_fixed_maturity_plans_heading_does_not_alert(caplog):
    result = classify_fund("Debt Scheme - Fixed Maturity Plans", "Invented FMP Series 312")
    assert result == FundClass(
        AssetClass.DEBT, DebtType.FIXED_MATURITY, "specified", ClassSource.CATEGORY, False,
    )
    assert not any("CLASS_UNKNOWN_HEADING" in record.getMessage() for record in caplog.records)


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


@pytest.mark.parametrize("heading", [
    "Other Scheme - Index Funds", "Other Scheme - Other  ETFs",
    "Other Scheme - FoF Domestic", "Exchange Traded Funds (ETFs) - Debt ETF",
    "Fund of Funds Scheme (Domestic) - Fund of Funds Scheme (Domestic)",
])
@pytest.mark.parametrize("name", [
    "Delta CRISIL-IBX Gilt Apr 2029 Index Fund",
    "Delta Target Maturity Apr 2029 Fund", "Delta BHARAT Bond ETF FoF",
])
def test_debt_index_fund_under_generic_heading_is_debt_target_maturity(heading, name):
    assert classify_fund(heading, name) == FundClass(
        AssetClass.DEBT, DebtType.TARGET_MATURITY, "specified", ClassSource.NAME, True,
    )


def test_nifty_psu_bank_etf_stays_equity():
    assert classify_fund("Other Scheme - Other ETFs", "Delta Nifty PSU Bank ETF") == FundClass(
        AssetClass.EQUITY, None, "equity_oriented", ClassSource.NAME, True,
    )


@pytest.mark.parametrize("name", ["Beacon Liquid ETF", "Beacon Overnight ETF", "Beacon 1D-rate ETF"])
def test_liquid_etf_is_overnight_liquid(name):
    assert classify_fund("Other Scheme - Other ETFs", name) == FundClass(
        AssetClass.DEBT, DebtType.OVERNIGHT_LIQUID, "specified", ClassSource.NAME, True,
    )


@pytest.mark.parametrize("name", ["Delta Gilt ETF", "Delta G-Sec ETF"])
def test_gilt_etf_is_government(name):
    assert classify_fund("Other Scheme - Other ETFs", name) == FundClass(
        AssetClass.DEBT, DebtType.GOVERNMENT, "specified", ClassSource.NAME, True,
    )


@pytest.mark.parametrize("name", ["Delta Income Plus Arbitrage FoF", "Delta Debt and Arbitrage Fund of Funds"])
def test_income_plus_arbitrage_fof_is_debt_low_confidence(name):
    assert classify_fund("Other Scheme - FoF Domestic", name) == FundClass(
        AssetClass.DEBT, None, "fof", ClassSource.NAME, True,
    )


def test_domestic_fof_with_no_hint_is_other_low_confidence():
    assert classify_fund("Other Scheme - FoF Domestic", "Delta Opportunities FoF") == FundClass(
        AssetClass.OTHER, None, "fof", ClassSource.NAME, True,
    )


@pytest.mark.parametrize("heading", ["DEBT", "EQUITY", "Unclassified", None, ""])
@pytest.mark.parametrize("name,asset,debt,tax", [
    ("Beacon Liquid Fund", AssetClass.DEBT, DebtType.OVERNIGHT_LIQUID, "specified"),
    ("Delta Nifty Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta Opportunities Fund", AssetClass.OTHER, None, "other"),
])
def test_unclassified_coarse_type_uses_name_and_is_low_confidence(heading, name, asset, debt, tax):
    assert classify_fund(heading, name) == FundClass(asset, debt, tax, ClassSource.NAME, True)


def test_children_fund_without_mix_is_hybrid_low_confidence_by_plan_name():
    assert classify_fund("Solution Oriented Scheme - Children's Fund", "Delta Children's Balanced Plan") == FundClass(
        AssetClass.HYBRID, None, "hybrid", ClassSource.NAME, True,
    )


@pytest.mark.parametrize("heading,name,asset,debt,tax", [
    ("Other Scheme - Other ETFs", "Delta Gold ETF", AssetClass.GOLD, None, "gold"),
    ("Other Scheme - FoF Domestic", "Delta Silver FoF", AssetClass.SILVER, None, "gold"),
    ("Other Scheme - Index Funds", "Delta Nasdaq Index Fund", AssetClass.OVERSEAS, None, "international"),
    ("Other Scheme - Index Funds", "Delta MSCI India Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Other Scheme - Other ETFs", "Delta Money Market ETF", AssetClass.DEBT, DebtType.MONEY_MARKET, "specified"),
    ("Solution Oriented Scheme - Retirement Fund", "Delta Retirement Income Plan", AssetClass.DEBT, None, "specified"),
    ("Solution Oriented Scheme - Children's Fund", "Delta Children's Equity Plan", AssetClass.HYBRID, None, "equity_oriented"),
])
def test_generic_heading_name_rules(heading, name, asset, debt, tax):
    assert classify_fund(heading, name) == FundClass(asset, debt, tax, ClassSource.NAME, True)


def test_specific_category_is_not_overridden_by_name():
    assert classify_fund("Debt Scheme - Liquid Fund", "Delta Gold Bond Fund") == FundClass(
        AssetClass.DEBT, DebtType.OVERNIGHT_LIQUID, "specified", ClassSource.CATEGORY, False,
    )


def test_unknown_new_heading_does_not_silently_use_name(caplog):
    result = classify_fund("Debt Scheme - Unseen Future Fund", "Delta Liquid Fund")
    assert result.source is ClassSource.UNKNOWN_HEADING
    assert result.asset_class is AssetClass.OTHER
    assert len(caplog.records) == 1


def test_bare_income_without_fmp_and_bare_gilt_stay_debt():
    assert classify_fund("Income", "Delta Income Plan").asset_class is AssetClass.DEBT
    assert classify_fund("Income", "Delta Income Plan").debt_type is None
    assert classify_fund("Gilt", "Delta Government Fund").debt_type is DebtType.GOVERNMENT


def test_ordinary_fund_is_specified_only_above_65_percent_debt():
    """G1 re-review: spec 10 says "more than 65%" debt for an ordinary fund (a fund of funds uses 65 or more)."""
    from app.services.fund_classification import LookThroughMix, classify_fund

    def tax(debt):
        mix = LookThroughMix(Decimal("35"), Decimal(debt), Decimal("0"), date(2026, 10, 31), Decimal("35"))
        return classify_fund("Solution Oriented Scheme - Retirement Fund", "Delta Retirement Plan", mix=mix)

    assert tax("65").tax_class == "hybrid"
    assert tax("65.001").tax_class == "specified"


def test_fund_of_funds_at_exactly_65_percent_debt_is_debt_specified():
    """A fund of funds is specified from 65% debt (ordinary funds only above it); tax already said so."""
    from app.services.fund_classification import LookThroughMix, classify_fund

    def classify(heading, debt):
        mix = LookThroughMix(Decimal("35"), Decimal(debt), Decimal("0"), date(2026, 10, 31), Decimal("35"))
        return classify_fund(heading, "Delta Allocation Fund", mix=mix)

    fof = classify("Other Scheme - FoF Domestic", "65")
    assert (fof.asset_class, fof.tax_class) == (AssetClass.DEBT, "specified")
    assert classify("Other Scheme - FoF Domestic", "64.999").tax_class == "hybrid"
    ordinary = classify("Other Scheme - Index Funds", "65")
    assert (ordinary.asset_class, ordinary.tax_class) == (AssetClass.HYBRID, "hybrid")
    assert classify("Other Scheme - Index Funds", "65.001").tax_class == "specified"
