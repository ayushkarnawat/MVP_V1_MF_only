"""November 2026 factsheet templates (found 21 Dec 2026 on the 30 Nov 2026 files).

Trust, Invesco, Kotak, JM, WhiteOak and Axis moved to SEBI-style "Name of Fund Manager(s) / Total
Experience / Managing Since" blocks and their old readers read 0 scheme pages; HDFC renamed its table
header (which then stuck to the first manager's name) and ITI's old reader dropped managers. Each page
below is the real page text, trimmed to the title and the fund-manager block."""
from datetime import date

from app.services.analytics.amfi_factsheet_client import _parse_managing_since
from app.services.analytics.fund_manager_layouts import LAYOUTS, hdfc_table

HDFC_FLEXI = (
    "7 | November 2026\nHDFC Flexi Cap Fund\n"
    "An open ended dynamic equity scheme investing across large cap, mid cap, small cap stocks.\n"
    "₹124,983.04Cr.\n₹119,759.87Cr.\nFUND MANAGER DETAILS ¥\nName Managing \nSince Total Exp\n"
    "Amit Ganatra February 01, \n2026\nOver 19 \nyears\nBhagyesh Kagalkar \n(Gold/Silver \nInstruments)\n"
    "August \n26,2026\nOver 32 \nyears\nMINIMUM INVESTMENT\nLump sum Amount Rs. 100 and any amount \n"
)
ITI_BALANCED = (
    "Data as on 30th November 2026\nITI BALANCED ADVANTAGE FUND\n"
    "(An open ended dynamic asset allocation fund\ninvesting in debt and equity instruments only)\n"
    "SCHEME DETAILS\nCRISIL Hybrid \nComposite Debt \n50:50 Index\nFUND MANAGER\nMr. Nilay Dalal\n"
    "Total Experience: 12 years \nManaging Since 08-May-26 \nMr. Laukik Bagwe\nTotal Experience: 25 years \n"
    "Managing Since 01-Feb-25 \nMr. Animesh Singh\nTotal Experience: 20 years \nManaging Since 08-May-26 \n"
    "FUND PERFORMANCE\nLOAD STRUCTURE\nExit Load:\n"
)
TRUST_FLEXI = (
    "Regular Direct Benchmark\nTRUSTMF FLEXI CAP FUND\n"
    "Type of Scheme: An open-ended dynamic equity scheme investing across large cap, \nmid cap, small cap stocks.\n"
    "Growth 13.09 13.66\nIDCW 13.10 13.65\nName of Fund Managers\nMr. Mihir Vora\nTotal Experience: 31 Years\n"
    "Managing Since: (26th April 2024)\nMr. Saurabh Kataria\nTotal Experience: 20 Years\n"
    "Managing Since: (24th April 2026)\nLump sum Amount\nRs. 1,000 and in multiples of Rs.1\n"
)
INVESCO_MULTI = (
    "Risk\nInvesco India Multi Cap Fund\n"
    "(An open ended equity scheme investing across large cap, mid cap, small cap stocks)\n"
    "NAV as on November 30, 2026:\nName of Fund Manager:\nMr. Taher Badshah\nTotal Experience: 30 Years\n"
    "Experience in managing this fund: \nSince July 01, 2025\nMr. Deepak Gupta (Arbitrage & Derivatives)\n"
    "Total Experience: 19 Years\nExperience in managing this fund: \nSince October 1, 2026\nNAV/Unit Regular Plan\n"
)
KOTAK_SMALL_CAP_HANDOVER = (
    "9 KOTAK MAHINDRA BANK LIMITED 2.47\nAbsolute Returns for each Financial Year for last 5 years\n"
    "KOTAK SMALL CAP FUND\nAn open ended equity scheme predominantly investing in small cap stocks\n"
    "as on November 30, 2026:\nFund Details\nName of Fund Manager:\nMr. Harish Bihani\nTotal Experience: 19 years\n"
    "Ceased as Fund Manager w.e.f.: 09-Nov-26\nMr. Devender Singhal\nManaging Since: 02-Nov-26\n"
    "Total Experience: 25 years\nNAV/Unit Regular Plan\n"
)
JM_ELSS = (
    "9 Kotak Mahindra Bank Limited 2.47%\n10 Eternal Limited 2.37%\nJM ELSS - Tax Saver Fund\n"
    "Additional Information pertaining to Portfolio of the scheme\nClick here\n"
    "AUM as on November 30, 2026 Rs. 246.37 Cr\nName of the Fund \nManagers\nTotal \nExperience\nManaging \nSince\n"
    "Mr. Deepak Gupta 22 years Apr 2025\nMr. Satish Ramanathan(Co \nFund Manager) 32 years Oct 2024\n"
    "Ms. Ruchi Fozdar(Debt \nFund Manager) 13 years Oct 2024\nFund Details\nFund Manager Details\n"
)
WHITEOAK_FLEXI = (
    "*Investors should consult their financial advisers if in doubt about whether the product is suitable for them.\n"
    "WhiteOak Capital Flexi Cap Fund\nBenchmark Name BSE 500 TRI \n"
    "Fund Manager Details\nName of Fund Years of Managing the\nManager Experience fund since\n"
    "Mr. Ramesh Mantri 20 Years August 02, 2022\nMs. Trupti Agarwal 15 Years August 11, 2022\n"
    "*Brief inference provided in How to \nread factsheet segment\n"
)
AXIS_LARGE_CAP = (
    "Axis Large Cap Fund\nPast Performance is not an indicator or guarantee of future results\n"
    "Type of Scheme: An Open-Ended Equity Scheme Predominantly Investing In Large Cap Stocks.\n"
    "30, 2026 ₹ 32,201.68 Cr\nFund Manager\nName of Fund \nManagers\nTotal \nExperience\nManaging \nSince\n"
    "Mr. Shreyash \nDevalkar 25 Years 23.11.16\nMs. Krishnaa N \n(for Foreign \nSecurities)\n07 Years 01.03.24\n"
    "Minimum Investment\nLumpsum Amount / \n"
)


def _people(page):
    return [(m["name"], m["role"], m["since_raw"]) for m in page.managers]


def test_hdfc_nov2026_header_is_not_glued_to_the_first_name_and_minimum_investment_ends_the_block():
    page = LAYOUTS["hdfc"](HDFC_FLEXI)
    assert page.heading == "HDFC Flexi Cap Fund"
    assert _people(page) == [("Amit Ganatra", None, "February 01, 2026"),
                             ("Bhagyesh Kagalkar", "Gold/Silver Instruments", "August 26,2026")]


def test_hdfc_old_header_still_stripped():
    old = "FUND MANAGER ¥\nName Since Total Exp\nRahul Baijal July 29, 2022 Over 25 years\nDATE OF ALLOTMENT"
    assert [(m["name"], m["since_raw"]) for m in hdfc_table(old)] == [("Rahul Baijal", "July 29, 2022")]


def test_iti_nov2026_reads_every_manager():
    page = LAYOUTS["iti"](ITI_BALANCED)
    assert page.heading == "ITI BALANCED ADVANTAGE FUND"
    assert _people(page) == [("Nilay Dalal", None, "08-May-26"), ("Laukik Bagwe", None, "01-Feb-25"),
                             ("Animesh Singh", None, "08-May-26")]


def test_trust_nov2026():
    page = LAYOUTS["trust"](TRUST_FLEXI)
    assert page.heading == "TRUSTMF FLEXI CAP FUND"
    assert _people(page) == [("Mihir Vora", None, "26th April 2024"), ("Saurabh Kataria", None, "24th April 2026")]


def test_invesco_nov2026_keeps_the_role():
    page = LAYOUTS["invesco"](INVESCO_MULTI)
    assert page.heading == "Invesco India Multi Cap Fund"
    assert _people(page) == [("Taher Badshah", None, "July 01, 2025"),
                             ("Deepak Gupta", "Arbitrage & Derivatives", "October 1, 2026")]


def test_kotak_nov2026_skips_ceased_manager_and_ignores_holdings_above_the_title():
    page = LAYOUTS["kotak"](KOTAK_SMALL_CAP_HANDOVER)
    assert page.heading == "KOTAK SMALL CAP FUND"
    assert _people(page) == [("Devender Singhal", None, "02-Nov-26")]


def test_kotak_nov2026_wrapped_title_with_erstwhile_note():
    page = LAYOUTS["kotak"](
        "The risk of the benchmark is Very High\nKOTAK GLOBAL EMERGING MARKET OVERSEAS \n"
        "EQUITY ACTIVE FOF (Erstwhile known as Kotak Global \nEmerging Market Overseas Equity Omni FOF)\n"
        "An open-ended fund of fund scheme investing in active overseas mutual fund schemes\n"
        "Name of Fund Manager:\nMr. Arjun Khanna\nTotal Experience: 18 years\nManaging Since: 09-May-19\nNAV/Unit Regular Plan\n")
    assert page.heading == "KOTAK GLOBAL EMERGING MARKET OVERSEAS EQUITY ACTIVE FOF"
    assert _people(page) == [("Arjun Khanna", None, "09-May-19")]


def test_kotak_nov2026_printed_names_match_navall_families_exactly():
    from types import SimpleNamespace
    from app.services.analytics.amfi_factsheet_client import MATCH_METHOD_EXACT, build_families, match_scheme_page
    from app.services.analytics.fund_manager_layouts import SchemePage
    families = build_families([SimpleNamespace(amc_name="Kotak Mahindra Mutual Fund", base_name=name, sebi_category="",
                                               isin=None, isin_reinvest=None)
                               for name in ("Kotak Infrastructure and Economic Reform Fund", "Kotak Nifty 200 Momentum 30 ETF")])
    for heading, base in [("KOTAK INFRASTRUCTURE & ECONOMIC REFORM FUND", "Kotak Infrastructure and Economic Reform Fund"),
                          ("KOTAK NIFTY200 MOMENTUM 30 ETF", "Kotak Nifty 200 Momentum 30 ETF")]:
        family, method, _ = match_scheme_page(SchemePage(heading, []), families)
        assert (family.base_name, method) == (base, MATCH_METHOD_EXACT)


def test_jm_nov2026_title_above_additional_information_and_roles():
    page = LAYOUTS["jm"](JM_ELSS)
    assert page.heading == "JM ELSS - Tax Saver Fund"
    assert _people(page) == [("Deepak Gupta", None, "Apr 2025"), ("Satish Ramanathan", "Co Fund Manager", "Oct 2024"),
                             ("Ruchi Fozdar", "Debt Fund Manager", "Oct 2024")]


def test_whiteoak_nov2026():
    page = LAYOUTS["whiteoak"](WHITEOAK_FLEXI)
    assert page.heading == "WhiteOak Capital Flexi Cap Fund"
    assert _people(page) == [("Ramesh Mantri", None, "August 02, 2022"), ("Trupti Agarwal", None, "August 11, 2022")]


def test_axis_nov2026_mixed_case_title_and_day_first_dotted_dates():
    page = LAYOUTS["axis"](AXIS_LARGE_CAP)
    assert page.heading == "Axis Large Cap Fund"
    assert _people(page) == [("Shreyash Devalkar", None, "23-11-2016"), ("Krishnaa N", "for Foreign Securities", "01-03-2024")]
    assert _parse_managing_since(page.managers[0]["since_raw"]) == date(2016, 11, 23)


def test_axis_nov2026_reader_also_accepts_word_boxes():
    # Axis is a needs_boxes AMC: the import passes word boxes to its reader.
    page = LAYOUTS["axis"](AXIS_LARGE_CAP, [])
    assert page is not None and page.heading == "Axis Large Cap Fund"


def test_nov2026_dates_all_parse():
    for raw, expected in [("08-May-26", date(2026, 5, 8)), ("26th April 2024", date(2024, 4, 26)),
                          ("October 1, 2026", date(2026, 10, 1)), ("02-Nov-26", date(2026, 11, 2)),
                          ("Apr 2025", date(2025, 4, 1)), ("August 26,2026", date(2026, 8, 26))]:
        assert _parse_managing_since(raw) == expected
