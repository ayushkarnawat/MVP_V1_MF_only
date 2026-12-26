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
def test_generic_headings_use_clear_name_before_mix(heading):
    """Owner and CA decision 9 Dec 2026: a name that clearly names the asset decides before the disclosure mix."""
    result = classify_fund(heading, "Test Liquid Fund", mix=_mix("64.999", "20", "15.001"))
    assert result == FundClass(AssetClass.DEBT, DebtType.OVERNIGHT_LIQUID, "specified", ClassSource.NAME, True)


@pytest.mark.parametrize("heading", [
    "Solution Oriented Scheme - Children's Fund",
    "Children's Fund - Childrens' Fund",
    "Life Cycle Funds - Life Cycle Fund with Maturity of 10 Years",
    "Debt Scheme - Sectoral Debt Fund",
    "Debt Scheme - Other Debt Scheme",
    "Other Scheme - FoF Domestic",
    "Other Scheme - Index Funds",
    "Other Scheme - Other ETFs",
    "N/A",
])
@pytest.mark.parametrize("name", ["Test Opportunities Fund", "Test Income Plan", "Test Equity Plan", ""])
def test_generic_headings_use_mix_when_name_is_ambiguous(heading, name):
    result = classify_fund(heading, name, mix=_mix("64.999", "20", "15.001"))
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
    # CA rule 9 Dec 2026: SEBI's 75-90% debt mandate makes it a specified mutual fund (debt side).
    ("Hybrid Scheme - Conservative Hybrid Fund", "hybrid", None, "specified"),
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


# --- Owner and CA decisions, 9 Dec 2026 -------------------------------------------------------------------------

@pytest.mark.parametrize("heading,debt", [
    # Old AMFI scheme types (pre-2018 headings mfapi still returns for older schemes) and bare debt words.
    ("Money Market", DebtType.MONEY_MARKET),
    ("Liquid", DebtType.OVERNIGHT_LIQUID),
    ("Overnight", DebtType.OVERNIGHT_LIQUID),
    ("Ultra Short", DebtType.MONEY_MARKET),
    ("Floating Rate", DebtType.SHORT_TERM),
    ("Floater", DebtType.SHORT_TERM),
    ("Short Term Income", DebtType.SHORT_TERM),
    ("Gilt Fund", DebtType.GOVERNMENT),
    ("Target Maturity", DebtType.TARGET_MATURITY),
    ("FMP", DebtType.FIXED_MATURITY),
    ("Fixed Maturity Plan", DebtType.FIXED_MATURITY),
    ("Credit Risk", DebtType.CREDIT_RISK),
    ("Corporate Bond", DebtType.MEDIUM_LONG),
    # A debt heading spelled differently from AMFI's list (seen in the casparser and mfapi masters).
    ("Debt Scheme - Gilt Fund with 10 year constant duration", DebtType.GOVERNMENT),
    ("Debt Scheme - Liquid Plus Fund", DebtType.OVERNIGHT_LIQUID),
    ("Income/Debt Oriented Schemes - Target Maturity Fund", DebtType.TARGET_MATURITY),
])
def test_debt_family_headings_classify_without_unknown_alert(heading, debt, caplog):
    result = classify_fund(heading, "Delta Opportunities Fund")
    assert (result.asset_class, result.debt_type, result.tax_class) == (AssetClass.DEBT, debt, "specified")
    assert result.source is ClassSource.CATEGORY
    assert not any("CLASS_UNKNOWN_HEADING" in r.getMessage() for r in caplog.records)


@pytest.mark.parametrize("heading", ["Equity Scheme - Banking and PSU Fund", "Hybrid Scheme - Liquid Thing"])
def test_debt_words_under_a_non_debt_prefix_still_alert(heading, caplog):
    assert classify_fund(heading).source is ClassSource.UNKNOWN_HEADING
    assert len(caplog.records) == 1


@pytest.mark.parametrize("name,asset,debt,tax", [
    ("Delta Liquid Fund", AssetClass.DEBT, DebtType.OVERNIGHT_LIQUID, "specified"),
    ("Delta Nifty 50 Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta Gold ETF", AssetClass.GOLD, None, "gold"),
    ("Delta Opportunities Fund", AssetClass.OTHER, None, "other"),
])
@pytest.mark.parametrize("heading", ["N/A", "n/a", "NA"])
def test_n_a_heading_falls_back_to_name_without_alert(heading, name, asset, debt, tax, caplog):
    assert classify_fund(heading, name) == FundClass(asset, debt, tax, ClassSource.NAME, True)
    assert not any("CLASS_UNKNOWN_HEADING" in r.getMessage() for r in caplog.records)


_INDEX_HEADINGS = ["Other Scheme - Index Funds", "Other Scheme - Other  ETFs", "Exchange Traded Funds (ETFs) - Other ETF"]
# A disclosure mix that would otherwise call the fund Hybrid with hybrid tax.
_MISLEADING_MIX = dict(equity="50", debt="30", arbitrage="0")


@pytest.mark.parametrize("heading", _INDEX_HEADINGS)
@pytest.mark.parametrize("name,asset,debt,tax", [
    # Equity indices, including AMFI's glued spellings (NIFTY50, Nifty200, NiftyIT).
    ("Delta Nifty 50 Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta NIFTY50 Equal Weight Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta Nifty200 Momentum 30 Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta Nifty500 Multicap 50:25:25 Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta NiftyIT Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta BSE Sensex Index Fund", AssetClass.EQUITY, None, "equity_oriented"),
    ("Delta S&P BSE Sensex ETF", AssetClass.EQUITY, None, "equity_oriented"),
    # International indices keep the international class the code models.
    ("Delta S&P 500 Top 50 ETF", AssetClass.OVERSEAS, None, "international"),
    ("Delta Nasdaq 100 Index Fund", AssetClass.OVERSEAS, None, "international"),
    # Debt indices.
    ("Delta Nifty SDL Apr 2027 Index Fund", AssetClass.DEBT, DebtType.GOVERNMENT, "specified"),
    ("Delta Nifty 10 yr Benchmark G-Sec ETF", AssetClass.DEBT, DebtType.GOVERNMENT, "specified"),
    ("Delta Gilt Index Fund", AssetClass.DEBT, DebtType.GOVERNMENT, "specified"),
    ("Delta CRISIL IBX Gilt Index - April 2033 Index Fund", AssetClass.DEBT, DebtType.TARGET_MATURITY, "specified"),
    ("Delta Nifty 1D Rate Liquid ETF", AssetClass.DEBT, DebtType.OVERNIGHT_LIQUID, "specified"),
    # Commodities.
    ("Delta Gold ETF", AssetClass.GOLD, None, "gold"),
    ("Delta Silver ETF", AssetClass.SILVER, None, "gold"),
])
@pytest.mark.parametrize("with_mix", [False, True])
def test_index_and_etf_name_decides_before_mix(heading, name, asset, debt, tax, with_mix):
    mix = _mix(**_MISLEADING_MIX) if with_mix else None
    result = classify_fund(heading, name, mix=mix)
    assert (result.asset_class, result.debt_type, result.tax_class, result.source) == (asset, debt, tax, ClassSource.NAME)


@pytest.mark.parametrize("heading", _INDEX_HEADINGS)
def test_ambiguous_passive_name_with_equity_mix_is_equity_not_hybrid(heading):
    mix = LookThroughMixFactory(equity="98", domestic="98")
    result = classify_fund(heading, "Delta CPSE ETF", mix=mix)
    assert result == FundClass(AssetClass.EQUITY, None, "equity_oriented", ClassSource.LOOK_THROUGH, False)


@pytest.mark.parametrize("heading", _INDEX_HEADINGS)
def test_ambiguous_passive_name_without_mix_or_hint_stays_other(heading):
    assert classify_fund(heading, "Delta Alpha 30 Fund").asset_class is AssetClass.OTHER


def LookThroughMixFactory(equity="0", debt="0", domestic=None, classified=None):
    from app.services.fund_classification import LookThroughMix

    return LookThroughMix(Decimal(equity), Decimal(debt), Decimal("0"), date(2026, 10, 31),
                          None if domestic is None else Decimal(domestic),
                          classified_pct=None if classified is None else Decimal(classified))


@pytest.mark.parametrize("heading,equity,domestic,debt,tax", [
    # Conservative Hybrid: category answer is specified; a disclosure applies the same 65% tests.
    ("Hybrid Scheme - Conservative Hybrid Fund", "20", "20", "75", "specified"),
    ("Hybrid Scheme - Conservative Hybrid Fund", "40", "40", "60", "hybrid"),
    ("Hybrid Schemes - Balanced Hybrid Fund", "30", "30", "65.001", "specified"),
    ("Hybrid Schemes - Balanced Hybrid Fund", "50", "50", "50", "hybrid"),
    # Multi Asset: the rest of NAV is gold/silver, read but neither equity nor debt (coverage 100%).
    ("Hybrid Scheme - Multi Asset Allocation", "65", "65", "20", "equity_oriented"),
    ("Hybrid Scheme - Multi Asset Allocation", "70", "50", "10", "hybrid"),
    ("Index Funds - Hybrid Fund", "35", "35", "65", "hybrid"),
    ("Index Funds - Hybrid Fund", "35", "35", "66", "specified"),
])
def test_debt_heavy_hybrids_take_tax_class_from_mix(heading, equity, domestic, debt, tax):
    result = classify_fund(heading, "Delta Hybrid Fund", mix=LookThroughMixFactory(equity, debt, domestic, "100"))
    assert (result.asset_class, result.tax_class, result.source) == (AssetClass.HYBRID, tax, ClassSource.CATEGORY)


@pytest.mark.parametrize("heading", [
    "Hybrid Scheme - Aggressive Hybrid Fund", "Hybrid Scheme - Equity Savings",
    "Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage", "Hybrid Scheme - Arbitrage Fund",
])
def test_equity_oriented_hybrid_categories_ignore_mix(heading):
    plain = classify_fund(heading, "Delta Fund")
    assert classify_fund(heading, "Delta Fund", mix=LookThroughMixFactory("30", "70", "30")) == plain
    assert plain.tax_class == "equity_oriented"


def test_tax_class_from_mix_is_the_one_rule():
    from app.services.fund_classification import tax_class_from_mix

    assert tax_class_from_mix(LookThroughMixFactory("65", "35", "65"), fund_of_funds=False) == "equity_oriented"
    assert tax_class_from_mix(LookThroughMixFactory("65", "35", "64.999"), fund_of_funds=False) == "hybrid"
    assert tax_class_from_mix(LookThroughMixFactory("35", "65"), fund_of_funds=False) == "hybrid"
    assert tax_class_from_mix(LookThroughMixFactory("35", "65"), fund_of_funds=True) == "specified"
    assert tax_class_from_mix(LookThroughMixFactory("34", "65.001"), fund_of_funds=False) == "specified"


# --- Independent review fixes, 9 Dec 2026 -------------------------------------------------------------------------

@pytest.mark.parametrize("heading,category_tax", [
    ("Hybrid Scheme - Conservative Hybrid Fund", "specified"),
    ("Hybrid Schemes - Balanced Hybrid Fund", "hybrid"),
    ("Hybrid Scheme - Multi Asset Allocation", "hybrid"),
    ("Index Funds - Hybrid Fund", "hybrid"),
    ("Exchange Traded Funds (ETFs) - Hybrid ETF", "hybrid"),
])
def test_partly_read_holdings_file_does_not_override_the_category_tax_class(heading, category_tax):
    """Review finding 1: equity 20% + TREPS 4% read out of a file (the rest typed Other) must not flip a
    Conservative Hybrid from specified to hybrid; below the coverage line the category's own class stays."""
    from app.services.fund_classification import LookThroughMix

    partial = LookThroughMix(Decimal("20"), Decimal("4"), Decimal("0"), date(2026, 10, 31), Decimal("20"),
                             classified_pct=Decimal("24"))
    assert classify_fund(heading, "Delta Hybrid Fund", mix=partial).tax_class == category_tax
    # A legacy mix without a classified share is judged on its equity + debt alone.
    legacy = LookThroughMix(Decimal("20"), Decimal("4"), Decimal("0"), date(2026, 10, 31), Decimal("20"))
    assert classify_fund(heading, "Delta Hybrid Fund", mix=legacy).tax_class == category_tax


def test_coverage_line_is_ninety_percent_of_nav_and_counts_gold_and_reits():
    from app.services.fund_classification import MIX_MIN_COVERAGE_PCT, LookThroughMix

    assert MIX_MIN_COVERAGE_PCT == Decimal("90")

    def tax(equity, debt, classified):
        mix = LookThroughMix(Decimal(equity), Decimal(debt), Decimal("0"), date(2026, 10, 31), Decimal(equity),
                             classified_pct=Decimal(classified))
        return classify_fund("Hybrid Scheme - Conservative Hybrid Fund", "Delta Hybrid Fund", mix=mix).tax_class

    assert tax("40", "49.999", "89.999") == "specified"  # under the line: category answer
    assert tax("40", "50", "90") == "hybrid"  # at the line: the file decides
    # A Multi Asset fund's gold and REIT rows count towards coverage (they are read, just not equity or debt).
    mix = LookThroughMix(Decimal("65"), Decimal("20"), Decimal("0"), date(2026, 10, 31), Decimal("65"),
                         classified_pct=Decimal("100"))
    assert classify_fund("Hybrid Scheme - Multi Asset Allocation", "Delta Multi Asset Fund", mix=mix).tax_class \
        == "equity_oriented"


def test_look_through_mix_reports_the_classified_share_of_nav(db_session):
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
    from app.services.fund_classification import look_through_mix

    scheme = Scheme(name="Test Conservative Hybrid", amc_name="Test AMC",
                    sebi_category="Hybrid Scheme - Conservative Hybrid Fund")
    db_session.add(scheme)
    db_session.flush()
    batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2026, 10, 31), amc_name="Test AMC",
                            status=DisclosureBatchStatus.WRITTEN)
    db_session.add(batch)
    db_session.flush()
    rows = [(AssetType.EQUITY_DOMESTIC, "20"), (AssetType.CASH_EQUIVALENT, "4"), (AssetType.GOLD_SILVER, "3"),
            (AssetType.REIT_INVIT, "2"), (AssetType.OTHER, "70"), (AssetType.DERIVATIVE, "5")]
    db_session.add_all([SchemeHolding(batch_id=batch.id, instrument_name="Test Instrument", asset_type=kind,
                                      market_value=Decimal("1"), pct_to_nav=Decimal(pct)) for kind, pct in rows])
    db_session.flush()
    mix = look_through_mix(db_session, scheme.id)
    assert (mix.equity_pct, mix.debt_pct, mix.classified_pct) == (Decimal("20"), Decimal("4"), Decimal("29"))
    fc = classify_fund(scheme.sebi_category, scheme.name, mix=mix)
    assert fc.tax_class == "specified"


@pytest.mark.parametrize("name", ["Quantum Equity Fund of Funds", "Delta Equity FoF", "Delta Arbitrage Fund of Funds"])
def test_old_fund_of_funds_heading_without_etf_or_index_name_is_taxed_fof(name):
    """Review finding 2: a FoF is equity-oriented (s.112A) only through 90%+ in listed equity-oriented ETFs.
    An active-equity FoF under the old bare heading keeps the pre-branch tax class 'fof'."""
    result = classify_fund("Fund of Funds", name)
    assert result.tax_class == "fof"
    assert result.asset_class in {AssetClass.EQUITY, AssetClass.ARBITRAGE}


@pytest.mark.parametrize("name", ["Delta Nifty 50 ETF Fund of Funds", "Delta Sensex Index FoF", "Delta Gold ETF FoF"])
def test_old_fund_of_funds_heading_with_etf_or_index_name_keeps_its_name_class(name):
    assert classify_fund("Fund of Funds", name).tax_class in {"equity_oriented", "gold"}


def test_modern_fof_domestic_heading_is_unchanged_on_this_branch():
    # Kept as on debt-rc (the CA is asked to confirm it; see the explainer's CA questions).
    assert classify_fund("Other Scheme - FoF Domestic", "Quantum Equity Fund of Funds").tax_class == "equity_oriented"


@pytest.mark.parametrize("heading", [
    "Long Term", "Interval Fund", "Government Securities", "Medium Term", "Medium", "Short Term", "Dynamic Term",
])
def test_bare_ambiguous_heading_words_are_not_debt(heading, caplog):
    """Review finding 8: a bare heading must name a debt type; 'Long Term' could as well be an equity plan."""
    result = classify_fund(heading)
    assert (result.asset_class, result.source) == (AssetClass.OTHER, ClassSource.UNKNOWN_HEADING)
    assert [r.getMessage() for r in caplog.records] == [f"CLASS_UNKNOWN_HEADING heading={heading!r}"]


@pytest.mark.parametrize("heading,debt", [
    ("Long Term Debt", DebtType.MEDIUM_LONG),
    ("Government Securities Debt", DebtType.GOVERNMENT),
    ("Medium Duration", DebtType.MEDIUM_LONG),
    ("Long Duration", DebtType.MEDIUM_LONG),
    ("Short Duration", DebtType.SHORT_TERM),
    ("Debt Scheme - Long Term Fund", DebtType.MEDIUM_LONG),
    ("Debt Scheme - Interval Fund", DebtType.FIXED_MATURITY),
    ("Debt Scheme - Government Securities Fund", DebtType.GOVERNMENT),
])
def test_clear_debt_headings_still_classify(heading, debt, caplog):
    result = classify_fund(heading)
    assert (result.asset_class, result.debt_type, result.tax_class) == (AssetClass.DEBT, debt, "specified")
    assert not caplog.records
@pytest.mark.parametrize("years", [5, 10, 15, 20, 25, 30])
def test_any_life_cycle_length_is_hybrid(years):
    heading = f"Life Cycle Funds - Life Cycle Fund with Maturity of {years} Years"
    assert classify_fund(heading).asset_class is AssetClass.HYBRID

