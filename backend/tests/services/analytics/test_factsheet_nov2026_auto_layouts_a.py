"""November 2026 templates of the automatically fetched factsheets, group A: 360 ONE, ASK, Bank of
India, Choice, Franklin Templeton, HSBC, and Capitalmind's new "as on" date. Each page below is real
page text from the 30 Nov 2026 file, trimmed to the title and the fund-manager block."""
from datetime import date

import pytest

from app.services.analytics.amfi_factsheet_client import looks_like_current_factsheet
from app.services.analytics.fund_manager_layouts import LAYOUTS
from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS

ASK_LIQUID = (
    "ASK LIQUID FUND\nAn open-ended liquid scheme. A relatively low interest rate risk and moderate credit risk.\n"
    "Monthly Factsheet as on 30th November 2026\n"
    "Fund Manager Details\n\u2022 Mr. Dinesh Ahuja\n Total Experience: 27+ years\n Managing Since: 01st September 2026\n"
    "\u2022 Mr. Yash Sanghvi\n Total Experience: 08+ years\n Managing Since: 01st September 2026\n"
    "Name of Fund Managers:\nMinimum Investment*\nExit Load:\n"
)
BOI_SMALL_CAP = (
    "Bank of India Small Cap Fund\nNAV (As on November 30, 2026) NAV (`)\n"
    "Name of Fund Managers:\nMr. Alok Singh\nTotal Experience: 20+ years\nManaging Since: w.e.f. October 1, 2024\n"
    "Mr. Nav Bhardwaj\nTotal Experience: 18+ years\nManaging Since: w.e.f. July 14, 2025\n"
    "Exit Load:  If redeemed/ switched-out \nwithin 3 months from the date \n"
)
CHOICE_NIFTY_50 = (
    "15\nNAV as on November 30, 2026 (\u20b9)\nFund Manager Details\nName of Fund Manager(s):\n"
    "Mr. Rochan Pattnayak\nTotal Experience: More than 20 years\nManaging Since: 07-Apr-2026\n"
    "Ms. Diksha Upadhyay\nTotal Experience: More than 7 years\nManaging Since: 24-Aug-2026\n"
    "Ms. Khushi Sancheti\nTotal Experience: More than 4 years\nManaging Since: 24-Aug-2026\n"
    "Minimum Investment\nLump sum Amount: \u20b91,000\nChoice Nifty 50 Index Fund\n"
    "Type of Scheme: An open-ended scheme replicating/tracking Nifty 50 Total Return Index.\n"
)
HSBC_LARGE_CAP = (
    "HSBC Large Cap Fund\nType of Scheme: An open ended equity scheme predominantly investing in large cap stocks.\n"
    "NAV (as on 30.11.26)\n"
    "Fund Manager\nName of Fund \nManagers\nTotal \nExperience\nManaging \nSince\n"
    "Mr. Neelotpal \nSahai (Equity) 31 yrs May-2013\nMr. Mayank \nChaturvedi \n(Overseas \nInvestments)\n"
    "5 yrs Oct-2025\nMr. Dipan S. \nParikh\n(Gold/Silver \nETFs)\n29 yrs Aug-2026\nMinimum Investment\n"
    "Lumpsum Amount: \u20b9 Rs. 5000/-\nTotal Net Assets as on 30-November-2026 100.00%\n"
)
ONE360_BALANCED_HYBRID = (
    "Fund Facts | November 2026\n360 ONE BALANCED HYBRID FUND\n"
    "(An open ended hybrid scheme)\nName of Fund Manager:\nMr. Mayur Patel (Equity)\nTotal Experience: 22 years\n"
    "Managing Since: 25-Sep-23\nName of Co - Fund Manager: \nMr. Viral Mehta (Equity)\nTotal Experience: 7 years\n"
    "Managing Since: 30-Jun-26\nMr. Milan Mody (Debt)\nTotal Experience: 21 years\nManaging Since: 25-Sep-23\n"
    "Lumpsum Amount: Rs. 1,000 and in\nNAV as on November 30, 2026:\n"
)
ONE360_MULTI_ASSET = (
    "360 ONE MULTI ASSET ALLOCATION FUND\nName of Fund Manager:\nMr. Mayur Patel\nTotal Experience: 22 years\n"
    "Managing Since: 20-Aug-25\nName of Debt Fund Manager: \nMr. Milan Mody \nTotal Experience: 21 years\n"
    "Managing Since: 20-Aug-25\nName of Commodity Fund Manager:\nMr. Rahul Khetawat\nTotal Experience: 15 years\n"
    "Managing Since: 20-Aug-25\nName of Co- Fund Manager Equity & \nCommodities:\nMr. Viral Mehta\n"
    "Total Experience: 7 years\nManaging Since: 30-Jun-26\nLumpsum Amount: Rs. 1,000 and in\n"
)
FRANKLIN_US = (
    "Franklin U.S. Opportunities Equity Active Fund of Funds\n"
    "(Erstwhile Franklin India Feeder - Franklin U.S. Opportunities Fund)\n"
    "An open ended fund of fund scheme investing in units of Franklin U. S. Opportunities Fund\n"
    "Fund Manager Details\nName of Fund Managers;\nFUND MANAGER(S) (FOR FRANKLIN U.S.\n"
    "OPPORTUNITIES EQUITY ACTIVE FUND OF \nFUNDS)\n\u2022 Mr. Sandeep Manam (dedicated for making\n"
    "investments for Foreign Securities)\n(16 Yrs | Since Oct 18, 2021)\nFUND MANAGER(S) (FOR FRANKLIN US\n"
    "OPPORTUNITIES FUND)\n\u2022 Grant Bowers \n\u2022 Sara Araghi\nLump sum Amount : ` 5000/1\n"
    "Franklin U.S. Opportunities Fund, Class I (Acc) 95.61\n"
)
FRANKLIN_LIQUID = (
    "88\nFranklin India Liquid Fund\nAn Open-end Liquid scheme FILF\nFund Manager Details\nName of Fund Managers;\n"
    "\u2022 Ms. Chandni Gupta*\n(19 Years | Since October 01, 2026)\n\u2022 Mr. Rohan Maru (18 Years | Since Oct 10, 2024)\n"
    "*Pallab Roy was the Fund Manager till Sep 30, 2026.\nLump sum Amount : \n"
)
FRANKLIN_EQUITY_SAVINGS = (
    "Franklin India Equity Savings Fund\nAn open ended scheme investing in equity, arbitrage and debt\n"
    "Name of Fund Managers;\n\u2022 Rajasa Kakulavarapu \u2013 Equity (18 Years | Since \nSep 06, 2021)\n"
    "\u2022 Mr. Sandeep Manam \u2013 Foreign Sec.\n(16 Years | Since Oct 18, 2021)\nLump sum Amount : ` 5000/1\n"
    "Franklin India Liquid Fund Direct Plan -Growth 19.75\n"
)


def _people(page):
    return [(m["name"], m["role"], m["since_raw"]) for m in page.managers]


@pytest.mark.parametrize("layout,text,heading,people", [
    ("ask", ASK_LIQUID, "ASK LIQUID FUND",
     [("Dinesh Ahuja", None, "01st September 2026"), ("Yash Sanghvi", None, "01st September 2026")]),
    ("boi", BOI_SMALL_CAP, "Bank of India Small Cap Fund",
     [("Alok Singh", None, "October 1, 2024"), ("Nav Bhardwaj", None, "July 14, 2025")]),
    ("choice", CHOICE_NIFTY_50, "Choice Nifty 50 Index Fund",
     [("Rochan Pattnayak", None, "07-Apr-2026"), ("Diksha Upadhyay", None, "24-Aug-2026"),
      ("Khushi Sancheti", None, "24-Aug-2026")]),
    ("hsbc", HSBC_LARGE_CAP, "HSBC Large Cap Fund",
     [("Neelotpal Sahai", "Equity", "May-2013"), ("Mayank Chaturvedi", "Overseas Investments", "Oct-2025"),
      ("Dipan S. Parikh", "Gold/Silver ETFs", "Aug-2026")]),
    ("360", ONE360_BALANCED_HYBRID, "360 ONE BALANCED HYBRID FUND",
     [("Mayur Patel", "Equity", "25-Sep-23"), ("Viral Mehta", "Co-Fund Manager", "30-Jun-26"),
      ("Milan Mody", "Debt", "25-Sep-23")]),
    ("360", ONE360_MULTI_ASSET, "360 ONE MULTI ASSET ALLOCATION FUND",
     [("Mayur Patel", None, "20-Aug-25"), ("Milan Mody", "Debt Fund Manager", "20-Aug-25"),
      ("Rahul Khetawat", "Commodity Fund Manager", "20-Aug-25"), ("Viral Mehta", "Co-Fund Manager", "30-Jun-26")]),
    ("franklin", FRANKLIN_US, "Franklin U.S. Opportunities Equity Active Fund of Funds",
     [("Sandeep Manam", "dedicated for making investments for Foreign Securities", "Oct 18, 2021")]),
    ("franklin", FRANKLIN_LIQUID, "Franklin India Liquid Fund",
     [("Chandni Gupta", None, "October 01, 2026"), ("Rohan Maru", None, "Oct 10, 2024")]),
    ("franklin", FRANKLIN_EQUITY_SAVINGS, "Franklin India Equity Savings Fund",
     [("Rajasa Kakulavarapu", "Equity", "Sep 06, 2021"), ("Sandeep Manam", "Foreign Sec.", "Oct 18, 2021")]),
])
def test_nov2026_page(layout, text, heading, people):
    page = LAYOUTS[layout](text)
    assert page.heading == heading
    assert _people(page) == people


@pytest.mark.parametrize("layout,text,old,new", [
    # The second manager loses the field every row carries: the page is refused, not half read.
    ("ask", ASK_LIQUID, "Total Experience: 08+ years", ""),
    ("boi", BOI_SMALL_CAP, "Managing Since: w.e.f. July 14, 2025", ""),
    ("choice", CHOICE_NIFTY_50, "Managing Since: 24-Aug-2026\nMinimum", "Minimum"),
    ("hsbc", HSBC_LARGE_CAP, "29 yrs Aug-2026", ""),
    ("360", ONE360_BALANCED_HYBRID, "Total Experience: 21 years", ""),
    ("franklin", FRANKLIN_LIQUID, "(18 Years | Since Oct 10, 2024)", ""),
])
def test_an_unreadable_manager_refuses_the_whole_page(layout, text, old, new):
    assert old in text
    assert LAYOUTS[layout](text.replace(old, new)) is None


@pytest.mark.parametrize("amc,page", [
    ("Capitalmind Mutual Fund",
     "Capitalmind Flexi Cap Fund\nNAV (as on 30-Nov-26)\nFund Manager Details\nName Experience Managing\nSince\n"
     "Anoop\nVijaykumar 20+ yrs Inception\nPrateek \nJain 15+ yrs Aug 2025\nMinimum Investment\n"),
    # HSBC's market commentary is dated December; the scheme pages are what date the file.
    ("HSBC Mutual Fund", HSBC_LARGE_CAP + "estimates as on December 7, 2026 or as latest available.\n"),
])
def test_factsheet_is_dated_by_its_scheme_pages(amc, page):
    entry = AMC_RESOLVERS[amc]
    assert looks_like_current_factsheet([page], LAYOUTS[entry.layout], date(2026, 12, 29),
                                        as_on_pattern=entry.as_on_pattern, min_schemes=1,
                                        required_month=date(2026, 11, 30)) == (True, "ok")
