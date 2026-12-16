import pytest
# backend/tests/services/analytics/test_portfolio_disclosure_matching.py
import uuid
from decimal import Decimal

from app.models.reference import Scheme
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.portfolio_disclosure_matching import (
    MATCH_METHOD_EXACT, MATCH_METHOD_FUZZY, match_scheme_name,
)


def _scheme(amc, base_name, plan="Direct"):
    return Scheme(
        id=uuid.uuid4(), name=f"{base_name} - {plan} - Growth", amc_name=amc, base_name=base_name,
        sebi_category="Equity Scheme - Flexi Cap Fund",
    )


def test_exact_match_scoped_to_one_amc():
    families = build_families([_scheme("Nippon India Mutual Fund", "Nippon India Large Cap Fund")])
    result = match_scheme_name("Nippon India Large Cap Fund", families)
    assert result is not None
    family, method, confidence = result
    assert family.base_name == "Nippon India Large Cap Fund"
    assert method == MATCH_METHOD_EXACT
    assert confidence == Decimal("1.0")


def test_fuzzy_match_above_threshold():
    families = build_families([_scheme("Nippon India Mutual Fund", "Nippon India Large Cap Fund")])
    result = match_scheme_name("Nippon India Large Cap Fund - Equity", families)
    assert result is not None
    assert result[1] == MATCH_METHOD_FUZZY


def test_ambiguous_match_returns_none():
    families = build_families([
        _scheme("Test AMC", "Test AMC Large Cap Fund"),
        _scheme("Test AMC", "Test AMC Large Cap Fund - Series 2"),
    ])
    assert match_scheme_name("Test AMC Large Cap", families) is None


def test_no_confident_match_returns_none():
    families = build_families([_scheme("Test AMC", "Test AMC Large Cap Fund")])
    assert match_scheme_name("Completely Unrelated Sheet Name", families) is None


def test_fully_named_base_resolves_despite_series_variant():
    families = build_families([
        _scheme("Test AMC", "Test AMC Large Cap Fund"),
        _scheme("Test AMC", "Test AMC Large Cap Fund - Series 2"),
    ])
    assert match_scheme_name("Test AMC Large Cap Fund", families)[0].base_name == "Test AMC Large Cap Fund"


def test_empty_name_never_matches_and_duplicate_exact_names_are_ambiguous():
    families = build_families([_scheme("Test AMC", "Test AMC Large Cap Fund")])
    assert match_scheme_name("", families) is None
    assert match_scheme_name("Test AMC Large Cap Fund", families + families) is None


def test_canonicalizer_matches_existing_family_note_rules():
    families = build_families([_scheme("Test AMC", "Test AMC Large Cap Fund (Erstwhile Old Fund)")])
    match = match_scheme_name("Test AMC Large Cap Fund (Erstwhile Old Fund)", families)
    assert match is not None
    assert match[1] == MATCH_METHOD_EXACT


@pytest.mark.parametrize("raw,candidate", [
    ("ICICI Prudential Silver ETF FOF", "ICICI Prudential Gold ETF FOF"),
    ("HDFC Nifty 100 Index Fund", "HDFC Nifty 50 Index Fund"),
    ("SBI Nifty 50 Index Fund", "SBI Nifty 50 ETF"),
    ("HDFC Nifty Next 50 Index Fund", "HDFC Nifty 50 Index Fund"),
    ("HDFC Nifty100 Index Fund", "HDFC Nifty50 Index Fund"),
])
def test_fix_m3_fuzzy_veto_preserves_numbers_and_instrument_identity(raw, candidate):
    assert match_scheme_name(raw, build_families([_scheme("Test AMC", candidate)])) is None


def test_fix_m3_fof_spelling_expansion_preserves_the_same_identity():
    families = build_families([_scheme("Test AMC", "ICICI Prudential Silver ETF Fund of Funds")])
    match = match_scheme_name("ICICI Prudential Silver ETF FOF", families)
    assert match is not None
    # Since 9 Dec 2026 "Fund of Funds" and "FOF" canonicalize alike, so this is now an exact match.
    assert match[1] == MATCH_METHOD_EXACT


# 9 Dec 2026 run: names the November files print that raised 'unmatched_scheme'.
_KOTAK = [
    "Kotak Medium to Long Term Fund", "Kotak Short Term Fund", "Kotak Ultra Short Term Fund",
    "Kotak Dynamic Term Fund", "Kotak Floating Interest Rates Fund", "Kotak Conservative Hybrid Fund",
    "Kotak Ultra Short to Short Term Fund", "Kotak Long Term Fund", "Kotak Medium Term Fund",
    "Kotak Corporate Bond Fund", "Kotak Silver ETF", "Kotak Silver ETF Fund of Fund",
    "Kotak Gold Silver Passive FOF",
]


@pytest.mark.parametrize("raw,expected", [
    ("Kotak Medium to Long Term Fund (Erst with known as Kotak Bond Fund)", "Kotak Medium to Long Term Fund"),
    ("Kotak Short Term Fund (Erst with known as Kotak Bond Short Term Fund)", "Kotak Short Term Fund"),
    ("Kotak Ultra Short Term Fund (Erst with known as Kotak Savings Fund)", "Kotak Ultra Short Term Fund"),
    ("Kotak Dynamic Term  Fund (Erst with known as  Kotak Dynamic Bond Fund)", "Kotak Dynamic Term Fund"),
    ("Kotak Floating Interest Rates Fund (Erst with Known as Kotak Floating Rate Fund)", "Kotak Floating Interest Rates Fund"),
    ("Kotak Conservative Hybrid Fund (Erst with knowm as Kotak Debt Hybrid Fund)", "Kotak Conservative Hybrid Fund"),
    ("Kotak Ultra Short to Short Term Fund (Erst with known as Kotak Low Duration Fund)", "Kotak Ultra Short to Short Term Fund"),
    ("Kotak Long Term Fund (Erst with known as Kotak Long Duration Fund)", "Kotak Long Term Fund"),
    ("Kotak Long Term Fund (Formerly known as Kotak Long Duration Fund)", "Kotak Long Term Fund"),
])
def test_kotak_erst_with_known_as_rename_notes_are_ignored(raw, expected):
    families = build_families([_scheme("Kotak Mahindra Mutual Fund", name) for name in _KOTAK])
    match = match_scheme_name(raw, families)
    assert match is not None and match[0].base_name == expected
    assert match[1] == MATCH_METHOD_EXACT


def test_kotak_silver_etf_full_title_is_not_the_fund_of_fund():
    families = build_families([_scheme("Kotak Mahindra Mutual Fund", name) for name in _KOTAK])
    assert match_scheme_name("Kotak Silver ETF", families, full_title=True)[0].base_name == "Kotak Silver ETF"
    assert match_scheme_name("Kotak Silver ETF Fund of Fund", families)[0].base_name == "Kotak Silver ETF Fund of Fund"
    # A shortened label (not the workbook's own title) still cannot tell the two apart.
    assert match_scheme_name("Kotak Silver ETF", families) is None


def test_ampersand_and_and_are_the_same_word():
    families = build_families([
        _scheme("Baroda BNP Paribas Mutual Fund", "Baroda BNP Paribas Large Cap Fund"),
        _scheme("Baroda BNP Paribas Mutual Fund", "Baroda BNP Paribas Large and Mid Cap fund"),
        _scheme("Baroda BNP Paribas Mutual Fund", "Baroda BNP Paribas Mid Cap Fund"),
    ])
    match = match_scheme_name("Baroda BNP Paribas Large & Mid Cap Fund", families)
    assert match is not None and match[0].base_name == "Baroda BNP Paribas Large and Mid Cap fund"
    assert match[1] == MATCH_METHOD_EXACT


def test_fund_of_funds_spelled_out_equals_fof():
    families = build_families([
        _scheme("Baroda BNP Paribas Mutual Fund", "Baroda BNP Paribas Income Plus Arbitrage Active Fund of Funds"),
        _scheme("Baroda BNP Paribas Mutual Fund", "Baroda BNP Paribas Arbitrage Fund"),
    ])
    match = match_scheme_name("Baroda BNP Paribas Income Plus Arbitrage Active FOF", families)
    assert match is not None and match[1] == MATCH_METHOD_EXACT
    assert match[0].base_name == "Baroda BNP Paribas Income Plus Arbitrage Active Fund of Funds"


@pytest.mark.parametrize("raw,other", [
    ("Kotak FMP Series 330 (Erst with known as Kotak FMP Series 330)", "Kotak FMP Series 331"),
    ("Example Fixed Horizon Fund XLV Series 7 (1105 Days)", "Example Fixed Horizon Fund XLV Series 7 (1201 Days)"),
    ("Example CRISIL IBX AAA Index Fund - Jun 2027", "Example CRISIL IBX AAA Index Fund - Sep 2027"),
    ("Example Nifty SDL Apr 2027 & Top 12 Equal Weight Index Fund", "Example Nifty SDL Apr 2028 & Top 12 Equal Weight Index Fund"),
])
def test_series_and_dated_funds_still_never_match_each_other(raw, other):
    assert match_scheme_name(raw, build_families([_scheme("Test AMC", other)])) is None


def test_full_and_short_month_names_are_the_same_month():
    # ABSL November 2026 sheet "CRISIL IBX GILT APR 2033" vs AMFI "Crisil IBX Gilt April 2033".
    families = build_families([
        _scheme("Test AMC", "Aditya Birla Sun Life Crisil IBX Gilt April 2033 Index Fund"),
        _scheme("Test AMC", "Aditya Birla Sun Life Crisil IBX Gilt June 2027 Index Fund"),
    ])
    match = match_scheme_name("ADITYA BIRLA SUN LIFE CRISIL IBX GILT APR 2033 INDEX FUND", families)
    assert match is not None and match[0].base_name.endswith("April 2033 Index Fund")
    assert match_scheme_name("Aditya Birla Sun Life Crisil IBX Gilt Sept 2033 Index Fund", families) is None


def test_a_month_glued_to_its_year_is_still_that_month():
    # Edelweiss's September 2026 index sheet writes "SDL Apr2027 50 50 Index"; the month-word veto read
    # "APR2027" as no month at all and dropped the true match (run4c golden map, found 16 Dec 2026).
    families = build_families([
        _scheme("Test AMC", "Edelweiss NIFTY PSU Bond Plus SDL Apr 2027 50:50 Index Fund"),
        _scheme("Test AMC", "Edelweiss Nifty PSU Bond Plus SDL Apr 2026 50:50 Index Fund"),
    ])
    match = match_scheme_name("Edelweiss Nifty PSU Bond Plus SDL Apr2027 50 50 Index", families)
    assert match is not None and match[0].base_name.endswith("Apr 2027 50:50 Index Fund")
    assert match_scheme_name("Edelweiss Nifty PSU Bond Plus SDL Sep2027 50 50 Index", families) is None
