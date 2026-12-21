import csv
from pathlib import Path

import pytest

from app.services.explore.normalise import (
    base_name, family_key, normalise_name, option_kind, search_key,
)


with (Path(__file__).parent / "fixtures/scheme_names.csv").open(encoding="utf-8") as source:
    SPELLINGS = list(csv.DictReader(source))


@pytest.mark.parametrize("row", SPELLINGS)
def test_normalise_name(row):
    assert len(SPELLINGS) >= 30
    assert normalise_name(row["name"]) == row["normalised"]


@pytest.mark.parametrize("row", SPELLINGS)
def test_base_name(row):
    assert base_name(row["name"]) == row["base"]


@pytest.mark.parametrize("row", SPELLINGS)
def test_option_kind(row):
    assert option_kind(row["name"], None) == row["kind"]


@pytest.mark.parametrize("row", SPELLINGS)
def test_family_groups_direct_and_regular_growth_and_idcw(row):
    expected = "synthetic amc:" + row["base"]
    assert family_key("Synthetic AMC", base_name(row["name"])) == expected
    for variant in ("Direct Growth", "Regular IDCW Payout", "Dir Dividend Reinvestment"):
        assert family_key("Synthetic AMC", base_name(row["base"] + " - " + variant)) == expected
    assert family_key("Other AMC", row["base"]) != expected


@pytest.mark.parametrize("row", SPELLINGS)
def test_search_key_has_brand(row):
    key = search_key(row["name"], row["brand"])
    assert set(row["normalised"].split()) <= set(key.split())
    assert set(normalise_name(row["brand"]).split()) <= set(key.split())


@pytest.mark.parametrize("name,expected", [
    ("Nippon India Growth Fund - Direct Plan - Growth Option", "nippon india growth"),
    ("Foo Monthly Dividend Fund - Direct - Growth", "foo monthly dividend"),
    ("Nippon India Growth Fund Direct Plan Growth Option", "nippon india growth"),
    ("Synthetic Gold ETF FoF - Direct - Growth", "synthetic gold etf fof"),
    ("Synthetic Fund of Funds - Direct - Growth", "synthetic of funds"),
])
def test_review_1_variant_segment_preserves_fund_words(name, expected):
    assert base_name(name) == expected
    assert option_kind(name, None) == "growth"
    assert family_key("AMC", base_name(name)) == "amc:" + expected


@pytest.mark.parametrize("phrase,normalised,kind", [
    ("Payout of Income Distribution cum capital withdrawal option", "dividend payout", "idcw_payout"),
    ("Reinvestment of Income Distribution cum capital withdrawal option", "dividend reinvestment", "idcw_reinvest"),
])
def test_review_3_idcw_of_spellings(phrase, normalised, kind):
    assert normalise_name(phrase) == normalised
    name = "Axis Bluechip Fund - Direct Plan - " + phrase
    assert option_kind(name, None) == kind
    assert base_name(name) == "axis bluechip"
    assert family_key("Axis", base_name(name)) == family_key(
        "Axis", base_name("Axis Bluechip Fund - Direct Plan - Growth"))


@pytest.mark.parametrize("variant,kind", [
    ("Growth - Direct Plan", "growth"),
    ("Cumulative - Regular Plan", "growth"),
    ("Bonus - Direct Plan", "bonus"),
])
def test_review_4_option_before_plan(variant, kind):
    name = "Aditya Birla Sun Life Frontline Equity Fund - " + variant
    assert option_kind(name, None) == kind
    assert base_name(name) == "aditya birla sun life frontline equity"


def test_review_5_fixture_has_distinct_real_style_brands():
    assert len({row["brand"] for row in SPELLINGS}) >= 7


def test_review_7_explore_tests_are_a_package():
    package = Path(__file__).parent / "__init__.py"
    assert package.exists()
    assert package.read_bytes() == b""


@pytest.mark.parametrize("spelling", [
    "Dividend Payout", "IDCW Payout", "Income Distribution cum Capital Withdrawal",
    "Income Distribution-cum-Capital Withdrawal (IDCW) Payout", "IDCW", "Monthly Dividend",
])
def test_idcw_spellings(spelling):
    assert option_kind("Synthetic Fund - " + spelling, None) == "idcw_payout"


@pytest.mark.parametrize("spelling", ["IDCW Reinvest", "Dividend Reinvestment", "IDCW Re-investment"])
def test_idcw_reinvest(spelling):
    assert option_kind("Synthetic Fund", spelling) == "idcw_reinvest"


@pytest.mark.parametrize("spelling", ["Growth", "Cumulative", "GROWTH OPTION"])
def test_growth_and_cumulative(spelling):
    assert option_kind("Synthetic Fund", spelling) == "growth"


@pytest.mark.parametrize("spelling", ["Bonus", "BONUS OPTION"])
def test_bonus(spelling):
    assert option_kind("Synthetic Fund", spelling) == "bonus"


@pytest.mark.parametrize("raw,expected", [
    ("[Dir.] (Cumulative) Fund Scheme Plan Option", "direct growth"),
    ("Reg. & IDCW", "regular and dividend"),
    ("  Alpha---Beta (Direct) ", "alpha beta direct"),
])
def test_direct_regular_synonyms(raw, expected):
    assert normalise_name(raw) == expected


@pytest.mark.parametrize("name,expected", [
    ("Synthetic Dividend Yield Fund - Direct - Growth", "synthetic dividend yield"),
    ("Synthetic Growth Opportunities Fund - Regular - IDCW", "synthetic growth opportunities"),
    ("Synthetic Income Fund - Direct - Growth", "synthetic income"),
])
def test_base_preserves_scheme_identity(name, expected):
    assert base_name(name) == expected


@pytest.mark.parametrize("name,option,expected", [
    ("Synthetic Growth Fund", "IDCW Payout", "idcw_payout"),
    ("Synthetic Dividend Yield Fund", None, "other"),
    ("Synthetic Fund", None, "other"),
])
def test_explicit_option_and_unknown(name, option, expected):
    assert option_kind(name, option) == expected
