"""Debt figures and benchmarks read from the 30 Nov 2026 factsheets (checked 21 Dec 2026).

Axis's debt numbers and benchmark names, WhiteOak's benchmark line and the printed benchmark returns of
SEBI's standard performance table all moved in the November template. Each page below is real page
text, trimmed, with the "\\r\\n" line ends pypdfium2 returns. (Invesco, ITI and Kotak print no fund P/E
or P/B in November at all, so their valuation readers rightly read nothing; not tested here.)"""
from decimal import Decimal

from app.services.analytics.benchmark_layouts import read_benchmarks, read_printed_returns
from app.services.analytics.fund_debt_layouts import read_debt_numbers

AXIS_LIQUID = (
    "Axis Liquid Fund\r\nPast Performance is not an indicator or guarantee of future results\r\n"
    "Type of Scheme: An Open-Ended Liquid Scheme.\r\nNovember 2026\r\nFund Details\r\n"
    "Date of Inception / Allotment: 09 October 2009\r\nBenchmark Name#: NIFTY Liquid Index A-I\r\n"
    "NAV as on November 30, 2026\r\nFund Manager\r\nName of Fund \r\nManagers\r\nTotal \r\nExperience\r\nManaging \r\nSince\r\n"
    "Mr. Devang \r\nShah 21 Years 05.11.12\r\nMinimum Investment\r\n"
    "Scheme \r\nReturns % \r\n- Regular@\r\nScheme \r\nReturns % \r\n- Direct@@\r\nBenchmark \r\nReturns %\r\n"
    "Returns for last 1 \r\nyear\r\n6.52 6.63 6.46\r\nReturns for last 3 \r\nyears\r\n6.85 6.95 6.82\r\n"
    "Returns for last 5 \r\nyears\r\n6.43 6.51 6.45\r\nReturns since\r\ninception 6.96 6.85 6.96\r\n"
    "1 Portfolio Turnover Ratio (Annualized)\r\n(Equity + Debt + Derivatives)\r\n"
    "2 Average Maturity (days): 29\r\n3 Macaulay Duration (days): 29\r\n4 Modified Duration (days): 29\r\n"
    "5 Annualized Portfolio Yield (%): 7.11\r\n6 Yield to Maturity (%) 7.12\r\n"
)
AXIS_CORPORATE_BOND_NUMBERS = (
    "Axis Corporate Bond Fund\r\nPast Performance is not an indicator or guarantee of future results\r\n"
    "2 Average Maturity (years): 3.34\r\n3 Macaulay Duration (years): 2.43\r\n4 Modified Duration (years): 2.26\r\n"
    "5 Annualized Portfolio Yield (%): 8.12\r\n6 Yield to Maturity (%) 8.10\r\n"
)
WHITEOAK_FLEXI = (
    "WhiteOak Capital Flexi Cap Fund\r\nBenchmark Name BSE 500 TRI \r\nAUM (as on Nov 30, 2026) ` 10,772.40 Crore\r\n"
    "Scheme Benchmark Riskometer\r\nBSE 500 TRI \r\nThe risk of the benchmark is Very High\r\n"
    "Scheme \r\nReturns % -\r\nRegular\r\nScheme \r\nReturns % -\r\nDirect\r\n Benchmark \r\nReturns % \r\n"
    "Returns for last 1 Year 5.50% 6.82% 2.33%\r\nReturns for last 3 Years 13.73% 15.28% 11.36%\r\n"
    "Returns for last 5 Years - - -\r\nReturns Since Inception 16.04% 17.71% 12.85%\r\n"
    "Fund Performance as on November 30, 2026\r\nRegular Direct Benchmark\r\nFund Manager Details\r\n"
    "Name of Fund Years of Managing the\r\nManager Experience fund since\r\nMr. Ramesh Mantri 20 Years August 02, 2022\r\n"
    "*Brief inference provided in How to \r\nread factsheet segment\r\n"
)
ITI_NOTE = (
    "Data as on 30th November 2026\r\nBenchmark: Nifty 500 Multicap 50:25:25 TRI. Fund Managers: Mr. Dhimant \r\n"
    "Shah (Managing since 08-August-2022) and Mr. Alok Ranjan (Managing since \r\n08-May-2026)\r\n"
    "Benchmark Index Nifty 500 Multicap \r\n50:25:25 TRI\r\nFUND MANAGER\r\n"
)


def test_axis_nov2026_debt_numbers_from_numbered_rows_with_bracketed_units():
    [row] = read_debt_numbers("axis", [AXIS_LIQUID])
    assert row.heading == "Axis Liquid Fund"
    # YTM is the "Yield to Maturity" row, not "Annualized Portfolio Yield"; days are stored in years.
    assert row.ytm == Decimal("7.12")
    assert (row.modified_duration, row.macaulay_duration, row.average_maturity) == (Decimal(29) / Decimal(365),) * 3


def test_axis_nov2026_debt_numbers_in_years():
    [row] = read_debt_numbers("axis", [AXIS_CORPORATE_BOND_NUMBERS])
    assert (row.ytm, row.modified_duration, row.macaulay_duration, row.average_maturity) == tuple(
        map(Decimal, ("8.10", "2.26", "2.43", "3.34")))


def test_debt_label_reads_through_carriage_return_line_ends():
    [row] = read_debt_numbers("canara", ["CANARA ROBECO LIQUID FUND\r\nModified Duration : 0.10 Years\r\n"])
    assert row.modified_duration == Decimal("0.10")


def test_axis_nov2026_benchmark_name_with_marked_label_and_printed_returns():
    [reading] = read_benchmarks("axis", [AXIS_LIQUID], [[]])
    assert reading.heading == "Axis Liquid Fund"
    assert reading.tier1_name == "NIFTY Liquid Index A-I"
    assert (reading.printed_return_1y, reading.printed_return_3y, reading.printed_return_5y) == (
        Decimal("6.46"), Decimal("6.82"), Decimal("6.45"))


def test_whiteoak_nov2026_benchmark_line_and_dash_for_no_five_year_return():
    [reading] = read_benchmarks("whiteoak", [WHITEOAK_FLEXI], [[]])
    assert reading.heading == "WhiteOak Capital Flexi Cap Fund"
    assert reading.tier1_name == "BSE 500 TRI"
    assert (reading.printed_return_1y, reading.printed_return_3y, reading.printed_return_5y) == (
        Decimal("2.33"), Decimal("11.36"), None)


def test_standard_returns_table_fails_closed_without_its_header():
    page = "Returns for last 1 year 14.61% 16.35% 4.10%\r\nReturns for last 3 year 15.20% 17.04% 12.13%\r\n" \
           "Returns for last 5 year 14.93% 16.96% 13.22%\r\nas on November 30, 2026"
    assert read_printed_returns(page, "Nifty 500 TRI") == (None, None, None, None)


def test_benchmark_name_ends_at_the_sentence_after_tri():
    from app.services.analytics.benchmark_layouts import _text_block
    assert _text_block(ITI_NOTE) == ("Nifty 500 Multicap 50:25:25 TRI", None)


def test_amfi_tier_suffix_is_not_part_of_the_name():
    from app.services.analytics.benchmark_layouts import _text_block
    page = "Benchmark Name#: NIFTY Medium Duration Debt Index A-III (AMFI tier I Benchmark)\r\nNAV as on November 30, 2026\r\n"
    assert _text_block(page)[0] == "NIFTY Medium Duration Debt Index A-III"
