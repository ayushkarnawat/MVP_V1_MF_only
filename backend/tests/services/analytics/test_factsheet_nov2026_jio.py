"""Jio BlackRock's November 2026 manager column, trimmed real page text."""
from app.services.analytics.fund_manager_layouts import LAYOUTS

PAGE = """Product labeling:
Name of Fund Managers:
Total Experience:
Benchmark Index : Nifty 500 Index (TRI)
14 Years
30 Years
Managing Since: October 2025
Managing Since: July 2025
• Ms. Tanvi Kacheria
• Mr. Vikrant Mehta
JioBlackRock Flexi Cap Fund
Past Performance is not an indicator or guarantee of future results
"""


def test_names_and_dates_pair_in_order():
    page = LAYOUTS["jio"](PAGE)
    assert page.heading == "JioBlackRock Flexi Cap Fund"
    assert [(m["name"], m["since_raw"]) for m in page.managers] == [
        ("Tanvi Kacheria", "October 2025"), ("Vikrant Mehta", "July 2025")]


def test_an_unread_name_drops_the_page():
    assert LAYOUTS["jio"](PAGE.replace("• Mr. Vikrant Mehta\n", "")) is None
