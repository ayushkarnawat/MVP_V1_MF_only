from datetime import date
from decimal import Decimal

import pytest

from app.models.reference import NavHistory
from app.services.explore import score_card as service
from tests.services.explore.test_score_card import NOW, SID, fund, scheme


PERMANENT = [
    ("Debt Scheme - Liquid Fund", "liquid"),
    ("Hybrid Scheme - Arbitrage Fund", "arbitrage"),
    ("Debt Scheme - Corporate Bond Fund", "debt"),
    ("Other Scheme - Index Funds", "index"),
    ("Other Scheme - Other ETFs", "index"),
    ("Exchange Traded Funds (ETFs) - Debt ETF", "index"),
    ("Equity Scheme - Sectoral/ Thematic", "sectoral_thematic"),
    ("Equity Scheme - Sectoral Fund", "sectoral_thematic"),
    ("Equity Scheme - Thematic Fund", "sectoral_thematic"),
    ("Hybrid Scheme - Aggressive Hybrid Fund", "hybrid"),
    ("Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage", "hybrid"),
    ("Hybrid Scheme - Multi Asset Allocation", "hybrid"),
    ("Hybrid Scheme - Equity Savings", "hybrid"),
    ("Solution Oriented Scheme - Retirement Fund", "solution_oriented"),
    ("Other Scheme - FoF Overseas", "fund_of_funds"),
    ("Overseas Fund of Funds - Fund of Funds investing overseas", "fund_of_funds"),
    (None, "data_missing"),
]


@pytest.mark.parametrize("category,expected", PERMANENT)
def test_reason_by_category(category, expected):
    assert service.not_scored_group(category, "out_of_scope") == expected


@pytest.mark.parametrize("category", [
    "Equity Scheme - Large Cap Fund", "Equity Scheme - Large & Mid Cap Fund",
    "Equity Scheme - Mid Cap Fund", "Equity Scheme - Small Cap Fund",
    "Equity Scheme - Multi Cap Fund", "Equity Scheme - Flexi Cap Fund",
    "Equity Scheme - Focused Fund", "Equity Scheme - Value Fund",
    "Equity Scheme - Contra Fund", "Equity Scheme - Dividend Yield Fund",
    "Equity Scheme - ELSS",
])
@pytest.mark.parametrize("reason,expected", [
    ("history_under_3_years", "history_under_3_years"),
    ("small_group", "small_group"), ("plan_unknown", "plan_unknown"),
    ("no_published_score", "data_missing"), (None, None),
])
def test_scored_category_reason(category, reason, expected):
    assert service.not_scored_group(category, reason) == expected


@pytest.mark.parametrize("category,expected", PERMANENT[:-1])
def test_permanent_reasons_have_show_disclaimer_false(fund, category, expected):
    s = scheme(fund, 100, sebi_category=category)
    card = service.score_card(fund, s.id, now=NOW)
    assert card.not_scored_reason == expected
    assert card.show_disclaimer is False
    assert (card.state, card.reason, card.text_key) == (
        "not_scored", "out_of_scope", "not_scored.out_of_scope")


@pytest.mark.parametrize("reason,changes", [
    ("plan_unknown", {"plan_type": None}),
    ("small_group", {"sebi_category": "Equity Scheme - Contra Fund"}),
    ("history_under_3_years", {}),
])
def test_temporary_reasons_keep_disclaimer(fund, reason, changes):
    s = scheme(fund, 100, **changes)
    card = service.score_card(fund, s.id, now=NOW)
    assert card.not_scored_reason == reason
    assert card.show_disclaimer is True
    assert (card.reason, card.text_key) == (reason, f"not_scored.{reason}")


def test_scored_card_keeps_disclaimer(fund):
    card = service.score_card(fund, SID, now=NOW)
    assert card.not_scored_reason is None
    assert card.show_disclaimer is True


def test_no_published_score_maps_to_data_missing(fund):
    s = scheme(fund, 100)
    fund.add(NavHistory(scheme_id=s.id, date=date(2019, 1, 1), nav=Decimal("10")))
    fund.flush()
    card = service.score_card(fund, s.id, now=NOW)
    assert card.not_scored_reason == "data_missing"
    assert card.show_disclaimer is True
    assert (card.reason, card.text_key) == ("no_published_score", "not_scored.no_published_score")
