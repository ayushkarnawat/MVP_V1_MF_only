"""November 2026 templates of the automatically fetched houses, group B (found 29 Dec 2026).

Motilal, NJ, Old Bridge, PGIM, The Wealth Company, Unifi and Edelweiss changed their manager blocks and
their readers read 0 scheme pages. Each page below is real page text, trimmed to the title and the
fund-manager block."""
from datetime import date

from app.services.analytics.amfi_factsheet_client import _parse_managing_since, looks_like_current_factsheet
from app.services.analytics.fund_manager_layouts import LAYOUTS
from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS

MOTILAL_LARGE_MID = (
    "4 Past Performance is not an indicator or guarantee of future results\r\n"
    "Motilal Oswal Large and Midcap Fund\r\nFund Manager Details\r\nFund Details\r\nName of Fund Managers:\r\n"
    "For Equity Component\r\nMr. Ajay Khandelwal\r\nTotal Experience: 18+ Years\r\nManaging Since: 11 December, 2023\r\n"
    "For Debt Component\r\nMr. Rakesh Shetty\r\nTotal Experience: 14+ Years\r\nManaging Since: 22 November, 2022\r\n"
    "For Foreign Securities\r\nMr. Swapnil Mayekar\r\nTotal Experience: 16+ Years\r\nManaging Since: 18 November, 2025\r\n"
    "Load Structure\r\n"
)
MOTILAL_NASDAQ_FOF = (
    "Motilal Oswal Nasdaq 100 Fund of Fund\r\nNAV\r\nName of Fund Managers:\r\nFor Equity Component\r\n"
    "Mr. Swapnil Mayekar\r\nTotal Experience: 20+ Years\r\nManaging Since: 26 July, 2019\r\n"
    "Associate Fund Manager\r\nMr. Dishant Mehta\r\nTotal Experience: 14+ Years\r\nManaging Since: 15 October, 2024\r\n"
)
NJ_FLEXI = (
    "www.njmutualfund.com\nNJ FLEXI CAP FUND\nType of Scheme: An open ended dynamic equity scheme\nFUND MANAGER DETAILS\nName of the Fund Managers:\n"
    " Mr. Viral Shah\n Mr. Dhaval Patel\n Mr. Jaimin Ilavia\nTotal Work Experience:\n Mr. Viral Shah - 24 years\n"
    "Managing Since:\nMr. Dhaval Patel is managing the \nscheme since inception, Mr. Viral Shah \n"
    "is managing the scheme from May 1, \n2024 and Mr. Jaimin Ilavia managing \nthe scheme from June 11, 2026.\n"
    "QUANTITATIVE MEASURES/\nRISK MEASURES\n"
)
NJ_VALUE = (
    "NJ VALUE FUND\nType of Scheme: An open ended equity scheme\nName of the Fund Managers:\n Mr. Viral Shah\n Mr. Dhaval Patel\nTotal Work Experience:\n"
    "Managing Since:\nMr. Viral Shah and Mr. Dhaval Patel \nare managing the scheme from since \ninception.\n"
)
OLD_BRIDGE_FOCUSED = (
    "Type of Scheme: An open ended equity scheme\nOLD BRIDGE FOCUSED FUND\n"
    "Past Performance is not an indicator or guarantee of future results\nNAV as on 30th Nov 26\n"
    "Name of Fund Managers:\nMr. Kenneth Andrade\nTotal Experience: 34+ years\nManaging Since: w.e.f January 24, 2024\n"
    "Mr. Tarang Agrawal\nTotal Experience: 7+ years\nManaging Since: w.e.f January 24, 2024\nFund Manager Details\n"
)
WEALTH_BAF = (
    "Past Performance is not an indicator or guarantee of future results\nThe Wealth Company Balanced Advantage Fund\n"
    "AUM as on 30th Nov‘26 ` 41.06 Crore\nFund Details Scheme Riskometer\nMs. Aparna Shanker (Equity)\n"
    "Total Experience 32 Years\nManaging Since February 2026\nMr. Neeraj Jain (Debt)\nTotal Experience 9 Years\n"
    "Managing Since November 2026 \nFund Manager Details\n"
)
UNIFI_FLEXI = (
    "Unifi Flexi Cap Fund\r\n(Type of scheme: An open-ended dynamic equity scheme)\r\nNAV (as on Nov 30, 2026) \r\n"
    "Benchmark Tier I: Nifty 500 TRI\r\nName of the \r\nFund \r\nManager\r\nTotal \r\nExperience\r\nManaging \r\nSince\r\n"
    "V N \r\nSaravanan 24 years 06th Jun 2025 \r\n(Inception)\r\nAejas Lakhani 17 years 06th Jun 2025 \r\n(Inception)\r\n"
    "Karthik \r\nSrinivas 12 years 06th Jun 2025 \r\n(Inception)\r\nInitial purchase - ₹5,000\r\n"
)
EDELWEISS_FOCUSED = (
    "Data as on November 30, 2026\nFund Manager Details\nName of Fund Manager: Mr. Trideep Bhattacharya\n"
    "Total Experience: 27 Years\nManaging Since: 01 August 2022\nName of Fund Manager: Mr. Nikhil Gada\n"
    "Total Experience: -\nManaging Since: 14 October 2026\nMinimum Investment\nEdelweiss Focused Fund\n"
    "Benchmark Riskometer\nBharat Electronics Ltd 1.91%\nEdelweiss Focused Fund\n22\n"
)


def _people(page):
    return [(m["name"], m["role"], m["since_raw"]) for m in page.managers]


def test_motilal_nov2026_roles_and_dates():
    page = LAYOUTS["motilal"](MOTILAL_LARGE_MID)
    assert page.heading == "Motilal Oswal Large and Midcap Fund"
    assert _people(page) == [("Ajay Khandelwal", "Equity Component", "11 December, 2023"),
                             ("Rakesh Shetty", "Debt Component", "22 November, 2022"),
                             ("Swapnil Mayekar", "Foreign Securities", "18 November, 2025")]


def test_motilal_nov2026_associate_manager():
    page = LAYOUTS["motilal"](MOTILAL_NASDAQ_FOF)
    assert page.heading == "Motilal Oswal Nasdaq 100 Fund of Fund"
    assert _people(page)[1] == ("Dishant Mehta", "Associate Fund Manager", "15 October, 2024")


def test_motilal_nov2026_unreadable_row_skips_the_page():
    assert LAYOUTS["motilal"](MOTILAL_NASDAQ_FOF.replace("26 July, 2019", "July 2019")) is None


def test_nj_nov2026_dates_follow_each_name():
    page = LAYOUTS["nj"](NJ_FLEXI)
    assert page.heading == "NJ FLEXI CAP FUND"
    assert _people(page) == [("Viral Shah", None, "May 1, 2024"), ("Dhaval Patel", None, "inception"),
                             ("Jaimin Ilavia", None, "June 11, 2026")]
    assert [m["since_raw"] for m in LAYOUTS["nj"](NJ_VALUE).managers] == ["inception", "inception"]


def test_oldbridge_nov2026():
    page = LAYOUTS["oldbridge"](OLD_BRIDGE_FOCUSED)
    assert page.heading == "OLD BRIDGE FOCUSED FUND"
    assert _people(page) == [("Kenneth Andrade", None, "January 24, 2024"), ("Tarang Agrawal", None, "January 24, 2024")]


def test_wealth_nov2026():
    page = LAYOUTS["wealth"](WEALTH_BAF)
    assert page.heading == "The Wealth Company Balanced Advantage Fund"
    assert _people(page) == [("Aparna Shanker", "Equity", "February 2026"), ("Neeraj Jain", "Debt", "November 2026")]


def test_unifi_nov2026_wrapped_names():
    page = LAYOUTS["unifi"](UNIFI_FLEXI)
    assert page.heading == "Unifi Flexi Cap Fund"
    assert _people(page) == [("V N Saravanan", None, "06th Jun 2025"), ("Aejas Lakhani", None, "06th Jun 2025"),
                             ("Karthik Srinivas", None, "06th Jun 2025")]


def test_edelweiss_nov2026_title_above_page_number():
    page = LAYOUTS["edelweiss"](EDELWEISS_FOCUSED)
    assert page.heading == "Edelweiss Focused Fund"
    assert _people(page) == [("Trideep Bhattacharya", None, "01 August 2022"), ("Nikhil Gada", None, "14 October 2026")]


def _line(y, *words):
    return [(float(x), float(y), float(x + 8), float(y + 8), text) for x, text in words]


# PGIM Overnight Fund: the extracted text prints both experience lines before the first name, so
# the reader pairs names and dates by position. Real word positions, left column plus the title.
PGIM_TEXT = "Fund Details\nName of Fund Managers:\nPGIM INDIA OVERNIGHT FUND\n"
PGIM_WORDS = [
    *_line(820, (184, "PGIM"), (228, "INDIA"), (275, "OVERNIGHT"), (370, "FUND")),
    *_line(519, (18, "Name"), (38, "of"), (46, "Fund"), (64, "Managers:")),
    *_line(507, (18, "Mr."), (28, "Sandeep"), (58, "Devan"), (79, "(Debt"), (97, "Portion)")),
    *_line(498, (24, "•"), (28, "Total"), (46, "Experience:"), (86, "15"), (95, "years")),
    *_line(489, (24, "•"), (29, "Managing"), (62, "Since:"), (84, "February"), (112, "25,"), (123, "2026")),
    *_line(477, (18, "Mr."), (29, "Puneet"), (52, "Pal"), (63, "(Debt"), (82, "Portion)")),
    *_line(467, (23, "•"), (27, "Total"), (45, "Experience:"), (85, "24"), (94, "years")),
    *_line(457, (23, "•"), (28, "Managing"), (61, "Since:"), (83, "July"), (97, "16,"), (107, "2022")),
    *_line(443, (18, "Minimum"), (54, "Investment")),
]


def test_pgim_nov2026_pairs_by_position():
    page = LAYOUTS["pgim"](PGIM_TEXT, PGIM_WORDS)
    assert page.heading == "PGIM INDIA OVERNIGHT FUND"
    assert _people(page) == [("Sandeep Devan", "Debt Portion", "February 25, 2026"),
                             ("Puneet Pal", "Debt Portion", "July 16, 2022")]
    assert LAYOUTS["pgim"](PGIM_TEXT) is None  # no positions, no guess
    assert AMC_RESOLVERS["PGIM India Mutual Fund"].needs_boxes


def test_nov2026_auto_dates_all_parse():
    for raw, expected in [("11 December, 2023", date(2023, 12, 11)), ("06th Jun 2025", date(2025, 6, 6)),
                          ("30th Nov 26", date(2026, 11, 30)), ("May 1, 2024", date(2024, 5, 1))]:
        assert _parse_managing_since(raw) == expected


def _as_on_check(amc: str, pages: list[str]):
    entry = AMC_RESOLVERS[amc]
    reader = lambda page: LAYOUTS[entry.layout](OLD_BRIDGE_FOCUSED)
    return looks_like_current_factsheet(pages, reader, date(2026, 12, 29), as_on_pattern=entry.as_on_pattern,
                                        required_month=date(2026, 11, 30), min_schemes=1)


def test_oldbridge_two_digit_year_is_dated():
    assert _as_on_check("Old Bridge Mutual Fund", ["NAV as on 30th Nov 26"]) == (True, "ok")
    assert _as_on_check("Old Bridge Mutual Fund", ["Data as on September 30, 2026"]) == (False, "stale_month")


def test_pgim_valuation_model_date_does_not_date_the_file():
    pages = ["Fund Details as on November 30, 2026", "PGIM India Balanced Advantage Fund (Details as on December 01, 2026)"]
    entry = AMC_RESOLVERS["PGIM India Mutual Fund"]
    from app.services.analytics.amfi_factsheet_client import debt_factsheet_periods

    assert debt_factsheet_periods(pages, date(2026, 12, 29), entry.as_on_pattern) == {"": date(2026, 11, 30)}


def _column(*texts):
    """Words of the left column, one line per text, top to bottom."""
    words = []
    for i, text in enumerate(texts):
        x = 18
        for word in text.split():
            words += _line(700 - 10 * i, (x, word))
            x += 20
    return words


def test_pgim_keeps_a_manager_printed_without_an_honorific():
    title = list(_line(820, (184, "PGIM"), (228, "INDIA"), (275, "HYBRID"), (370, "FUND")))
    block = ("Name of Fund Managers:", "Vivek Sharma (Equity Portion)", "• Managing Since: April 15, 2024",
             "Mr. Puneet Pal (Debt Portion)", "• Managing Since: April 01, 2023", "Lump sum Amount")
    page = LAYOUTS["pgim"]("Fund Details", title + _column(*block))
    assert [m["name"] for m in page.managers] == ["Vivek Sharma", "Puneet Pal"]
    # An unreadable name must drop the whole page, never leave a shorter list.
    broken = (block[0], "V. S. (Equity)", *block[2:])
    assert LAYOUTS["pgim"]("Fund Details", title + _column(*broken)) is None
