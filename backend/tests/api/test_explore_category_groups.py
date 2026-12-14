from datetime import date
from decimal import Decimal

import pytest

from app.services.explore import category_groups, lists
from tests.api.test_explore_lists import NOW, USER, add

APPROVED = (
    ("Equity", "Large Cap|Large & Mid Cap|Mid Cap|Small Cap|Multi Cap|Flexi Cap|Focused|Value|Contra|Dividend Yield|ELSS|Sectoral/Thematic"),
    ("Hybrid", "Conservative Hybrid|Balanced Hybrid|Aggressive Hybrid|Dynamic Asset Allocation / Balanced Advantage|Multi Asset Allocation|Arbitrage|Equity Savings|Retirement|Children's"),
    ("Debt", "Overnight|Liquid|Ultra Short Duration|Low Duration|Money Market|Short Duration|Medium Duration|Medium to Long Duration|Long Duration|Dynamic Bond|Corporate Bond|Credit Risk|Banking & PSU|Gilt|Gilt with 10-year constant duration|Floater"),
    ("Index & ETFs", "Index Funds|Other ETFs"),
    ("International", "Fund of Funds (Overseas)"),
    ("Gold & Silver", "Gold ETFs|Silver ETFs"),
    ("Fund of Funds", "Fund of Funds (Domestic)"),
)


def test_every_sebi_category_in_exactly_one_group(db_session):
    for i, (group, categories) in enumerate(APPROVED):
        for j, category in enumerate(categories.split("|")):
            row = add(db_session, 100 + i * 30 + j, category_raw=category, category_key=lists.key_for(category))
            matches = [g for g in category_groups.CATEGORY_GROUPS if category in g.categories]
            assert len(matches) == 1 and matches[0].name == group
            assert category_groups.group_for(row.category_raw, row.name) == matches[0].key
    result = lists.categories(db_session, USER, now=NOW)
    assert len(result.groups) == 7
    assert result.unknown_categories == []
    assert all(row.group != "other" for row in result.rows)


@pytest.mark.parametrize("category,name,benchmark,expected", [
    ("Other Scheme - Index Funds", "Example Debt Index Fund", None, "index_etfs"),
    ("Other Scheme - Other ETFs", "Example Nasdaq 100 ETF", None, "international"),
    ("Other ETFs", "Example ETF", "s_and_p_500", "international"),
    ("Other ETFs", "Example MSCI India ETF", "msci_india", "index_etfs"),
    ("Fund of Funds (Domestic)", "Example Gold Fund of Funds", None, "gold_silver"),
    ("Fund of Funds (Domestic)", "Example Silver Fund of Funds", None, "gold_silver"),
    ("Equity Scheme - Sectoral/ Thematic", "Example Fund", None, "equity"),
    ("Debt Scheme - Gilt Fund with 10 year constant duration", "Example Fund", None, "debt"),
    ("Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage", "Example Fund", None, "hybrid"),
    ("Solution Oriented Scheme - Children's Fund", "Example Fund", None, "hybrid"),
    ("Something Unassigned", "Example Fund", None, "other"),
])
def test_group_context_and_feed_spellings(category, name, benchmark, expected):
    assert category_groups.group_for(category, name, benchmark) == expected


@pytest.mark.parametrize("category,expected", [
    ("Other Scheme - FoF Overseas", "international"),
    ("Other Scheme - FoF Domestic", "fund_of_funds"),
    ("Index Funds - Debt Funds", "index_etfs"),
    ("Index Funds - Equity Funds", "index_etfs"),
    ("Index Funds - Hybrid Fund", "index_etfs"),
    ("Exchange Traded Funds (ETFs) - Debt ETF", "index_etfs"),
    ("Exchange Traded Funds (ETFs) - Equity ETF", "index_etfs"),
    ("Exchange Traded Funds (ETFs) - Hybrid ETF", "index_etfs"),
    ("Exchange Traded Funds (ETFs) - Other ETF", "index_etfs"),
    ("Exchange Traded Funds (ETFs) - Gold ETF", "gold_silver"),
    ("Exchange Traded Funds (ETFs) - Silver ETF", "gold_silver"),
    ("Exchange Traded Funds (ETFs) - ETFs investing overseas", "international"),
    ("Other Scheme - Gold ETF", "gold_silver"),
    ("Other Scheme - Silver ETF", "gold_silver"),
    ("Equity Scheme - Sectoral/Thematic Funds", "equity"),
    ("Overseas Fund of Funds - Fund of Funds investing overseas", "international"),
    ("Fund of Funds Scheme (Domestic) - Fund of Funds Scheme (Domestic)", "fund_of_funds"),
    ("Children's Fund - Childrens' Fund", "hybrid"),
    ("Debt Scheme - 10-year Constant Maturity Gilt Fund", "debt"),
])
def test_existing_classifier_feed_categories(db_session, category, expected):
    add(db_session, 1, category_raw=category)
    result = lists.categories(db_session, USER, now=NOW)
    assert result.unknown_categories == []
    assert result.rows[0].group == expected


@pytest.mark.parametrize("name,expected", [
    ("Mirae Asset NYSE FANG+ ETF", "international"),
    ("Mirae Asset Hang Seng TECH ETF", "international"),
    ("Axis Greater China Equity FoF", "international"),
    ("HDFC MSCI India Index", "index_etfs"),
    ("Example Nikkei ETF", "international"),
])
def test_international_market_markers(name, expected):
    category = "Other Scheme - FoF Domestic" if "FoF" in name else "Other Scheme - Index Funds"
    assert category_groups.group_for(category, name) == expected


def test_unknown_category_hidden_from_groups(db_session):
    add(db_session, 1, category_raw="Unassigned Category", category_key="unassigned")
    result = lists.categories(db_session, USER, now=NOW)
    assert result.rows[0].group == "other"
    assert result.unknown_categories == ["Unassigned Category"]
    assert all("Unassigned Category" not in group.categories for group in result.groups)


def test_top_five_default_is_3y(db_session):
    for number in range(1, 8):
        add(db_session, number, ret_3y=Decimal(number))
    add(db_session, 20, ret_3y=Decimal("99"), option_kind="idcw_payout")
    add(db_session, 21, ret_3y=Decimal("99"), plan_type="regular")
    rows = lists.top_funds(db_session, "flexi_cap")
    assert [row.scheme_id.int for row in rows] == [7, 6, 5, 4, 3]
    result = lists.categories(db_session, USER, now=NOW)
    assert result.rows[0].criterion == "ret_3y"
    assert [r.scheme_id for r in result.rows[0].top_funds] == [r.scheme_id for r in rows]


def test_young_funds_excluded_with_note(db_session):
    add(db_session, 1, first_nav_date=date(2025, 1, 1), ret_3y=Decimal("99"))
    add(db_session, 2, is_index_fund=True, ret_3y=Decimal("98"))
    add(db_session, 3)
    result = lists.categories(db_session, USER, now=NOW).rows[0]
    assert [r.scheme_id.int for r in result.top_funds] == [3]
    assert result.notes == ["young_fund", "index_fund"]


@pytest.mark.parametrize("measure,expected", [("ret_1y", 1), ("ret_3y", 2), ("ret_5y", 3), ("risk_adjusted", 4)])
def test_measure_switch(db_session, measure, expected):
    for number in range(1, 5):
        add(db_session, number, ret_1y=Decimal(20 if number == 1 else 1),
            ret_3y=Decimal(20 if number == 2 else 1), ret_5y=Decimal(20 if number == 3 else 1),
            sharpe_3y=Decimal(20 if number == 4 else 1))
    assert lists.top_funds(db_session, "flexi_cap", "direct", measure)[0].scheme_id.int == expected
    result = lists.categories(db_session, USER, now=NOW, measure=measure)
    assert result.rows[0].criterion == measure
    assert result.rows[0].top_funds[0].scheme_id.int == expected


def test_period_boundary_and_missing_data(db_session):
    add(db_session, 1, first_nav_date=date(2023, 12, 7))
    add(db_session, 2, first_nav_date=date(2023, 12, 8))
    add(db_session, 3, ret_3y=None)
    assert [r.scheme_id.int for r in lists.top_funds(db_session, "flexi_cap")] == [1]


def test_home_rank_flag_is_separate(db_session, monkeypatch):
    add(db_session, 1)
    monkeypatch.setattr(lists, "get_setting", lambda db, key, default, **kw: key == "explore.rank_visible.home")
    assert lists.categories(db_session, USER, now=NOW).rows[0].top_funds[0].rank == 1
    assert lists.category_funds(db_session, USER, "flexi_cap", now=NOW).rows[0].rank is None


def test_top_funds_preserve_data_flags(db_session):
    add(db_session, 1, flags=["limited_data"], missing_inputs=["ter"], ter=None)
    row = lists.top_funds(db_session, "flexi_cap")[0]
    assert row.data_flags == ["limited_data", "ter"]
    assert row.rank is None and row.score is None
