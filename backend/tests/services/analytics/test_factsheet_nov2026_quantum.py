"""Quantum's November 2026 factsheet: scheme pages draw names and dates as outlines, so the reader
uses the "Fund Manager wise Performance" pages. Trimmed real page text."""
from app.services.analytics.fund_manager_layouts import LAYOUTS

PAGE = """Fund Manager wise Performance
As on November 30, 2026
Performance of the Funds Managed by Mr. George Thomas & Mr. Christy Mathai
Quantum ELSS Tax Saver Fund
Mr. George Thomas is managing the scheme since April 01, 2022.
Mr. Christy Mathai is managing the scheme since November 23, 2022.
Mr. Ketan Gujarathi is managing the scheme since February 01, 2025.
Period
1 Year 3 Years 5 Years
#BSE 500 TRI. Mr. George Thomas manages 2 Schemes and Mr. Christy Mathai manages 2
Schemes and Mr. Ketan Gujarathi manages 2 Schemes of the Quantum Mutual Fund.
Quantum Mul Asset Ac ve FOF
Ms. Sneha Pandey is managing the scheme since April 01, 2025.
Ms. Mansi Vasa is managing the scheme since April 01, 2025.
Period
1 Year
Ms. Sneha Pandey manages 4 Schemes and Ms. Mansi Vasa manages 2 Schemes of the Quantum Mutual Fund.
"""


def test_quantum_performance_page():
    found = LAYOUTS["quantum"](PAGE)
    assert [(p.heading, [(m["name"], m["since_raw"]) for m in p.managers]) for p in found] == [
        ("Quantum ELSS Tax Saver Fund", [("George Thomas", "April 01, 2022"), ("Christy Mathai", "November 23, 2022"),
                                         ("Ketan Gujarathi", "February 01, 2025")]),
        ("Quantum Multi Asset Active FOF", [("Sneha Pandey", "April 01, 2025"), ("Mansi Vasa", "April 01, 2025")]),
    ]


def test_quantum_block_with_a_missing_manager_line_is_skipped():
    page = PAGE.replace("Mr. Ketan Gujarathi is managing the scheme since February 01, 2025.\n", "")
    assert [p.heading for p in LAYOUTS["quantum"](page)] == ["Quantum Multi Asset Active FOF"]


def test_quantum_scheme_page_with_a_dropped_name_is_not_read():
    page = """Fund Manager Details
Name of Fund Managers
• Mr. Chirag Mehta
• Mr.
Total Experience 24 yrs / 5 yrs
Managing Since July 12, 2019 /
November 04, 2024
Type of Scheme: An Open Ended equity scheme
Quantum ESG Best In Class Strategy Fund
"""
    assert not LAYOUTS["quantum"](page)
