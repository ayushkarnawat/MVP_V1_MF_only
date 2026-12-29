# backend/tests/services/analytics/test_portfolio_disclosure_parsing.py
import io
from decimal import Decimal

import openpyxl
import pytest
import xlwt

from datetime import date
from app.services.analytics.debt_ratings import RatingBucket

from app.services.analytics.portfolio_disclosure_parsing import (
    find_header_row, market_value_multiplier, parse_sheet_rows, parse_workbook,
    sniff_workbook_format,
)


@pytest.mark.parametrize('house', ['bandhan', 'edelweiss', 'mahindra', 'invesco', 'iti', 'jm', 'hsbc'])
def test_f4_saved_title_date(house):
    from app.services.analytics import portfolio_disclosure_parsing as parsing
    rows = [line.split('\t') for line in (_FIXTURES / 'as_on_text' / f'{house}.txt').read_text().splitlines()]
    assert parsing.read_as_on(rows) == date(2026, 11, 30)


@pytest.mark.parametrize('title', ['as on November 30,2026', 'AS AT November 30, 2026',
    'as of 30 Nov 2026', 'ason date: 30-Nov-2026', 'month ended 30th November 2026',
    'period ended 30.11.2026', 'as on - 30/11/2026'])
def test_f4_date_forms(title):
    from app.services.analytics import portfolio_disclosure_parsing as parsing
    assert parsing.read_as_on([[title]]) == date(2026, 11, 30)


@pytest.mark.parametrize('value', ['30th September 2026', date(2026, 9, 30), 46295])
def test_f4_next_nonempty_cell(value):
    from app.services.analytics import portfolio_disclosure_parsing as parsing
    assert parsing.read_as_on([['Inception 1 January 2020'], ['as on:', None, value]]) == date(2026, 9, 30)


@pytest.mark.parametrize('rows', [[['FOR SEPTEMBER 2026']], [['Disclosure November, 2026']],
    [['as on 31 November 2026']], [['30/11/2026']], [['']] * 15 + [['as on 30/11/2026']],
    [['Name of Instrument', 'ISIN', 'Market Value (Rs. lakh)', '% to NAV'], ['as on 30/11/2026']]])
def test_f4_no_readable_title_date(rows):
    from app.services.analytics import portfolio_disclosure_parsing as parsing
    assert parsing.read_as_on(rows) is None


@pytest.mark.parametrize('house', ['bajaj-finserv', 'whiteoak-liquid', 'trust', 'angel-one-nifty-50-etf'])
def test_f4_saved_september_workbooks(house):
    path = next(_FIXTURES.glob(house + '_asof_*'))
    assert all(s.as_on == date(2026, 9, 30) for s in parse_workbook(path.read_bytes()) if s.holdings)


def test_f4_all_saved_workbook_dates():
    import re
    for path in sorted(_FIXTURES.glob('*_asof_*')):
        if path.suffix not in {'.xls', '.xlsx'}:
            continue
        expected = date.fromisoformat(re.search(r'_asof_(\d{4}-\d{2}-\d{2})', path.name)[1])
        for sheet in parse_workbook(path.read_bytes()):
            if sheet.holdings:
                assert sheet.as_on in {expected, None}, (path.name, sheet.sheet_name, sheet.as_on)
                if not path.name.startswith(('shriram', 'zerodha', 'tata')):
                    assert sheet.as_on == expected, (path.name, sheet.sheet_name)


@pytest.mark.parametrize('fmt', ['xlsx', 'xls'])
@pytest.mark.parametrize('sheet_name,code_header', [('Index', 'Scheme Code'), ('Index', 'Short Name'), ('Sheet1', 'Scheme'), ('Scheme', 'ACRONYM')])
def test_run3b_read_index_header_variants_and_product_description(fmt, sheet_name, code_header):
    from app.services.analytics.portfolio_disclosure_parsing import read_index_sheet
    make = _xlsx_bytes if fmt == 'xlsx' else _xls_bytes
    data = make({sheet_name: [['INDEX'], [code_header, 'Scheme Names'], ['YB01', 'Fund A\n(An Open Ended Liquid Scheme)']], 'YB01': [['holdings']]})
    assert read_index_sheet(data) == {'YB01': 'Fund A'}


def test_run3b_read_index_prefers_actual_sheet_short_code_and_rejects_conflicts():
    from app.services.analytics.portfolio_disclosure_parsing import read_index_sheet
    data = _xlsx_bytes({'Index': [['Scheme Code', 'Scheme Short code', 'Scheme Name'],
                                  ['007', 'SMEEF', 'SBI ESG Exclusionary Strategy Fund'],
                                  ['008', 'BAD', 'Fund One'], ['008', 'BAD', 'Fund Two']],
                        'SMEEF': [['holdings']], 'BAD': [['holdings']]})
    assert read_index_sheet(data) == {'SMEEF': 'SBI ESG Exclusionary Strategy Fund'}


def test_run3b_read_index_absent_does_not_infer_name_from_holdings():
    from app.services.analytics.portfolio_disclosure_parsing import read_index_sheet
    assert read_index_sheet(_xlsx_bytes({'Fund A': _HOLDING_ROWS})) == {}


@pytest.mark.parametrize('filename,code,name', [
    ('bank-of-india_asof_2026-09-30.xlsx', 'YB01', 'Bank Of India Liquid Fund'),
    ('jio-blackrock-all-schemes_asof_2026-09-30.xlsx', 'JBFLEXI', 'JioBlackRock Flexi Cap Fund'),
    ('abakkus-all-schemes_asof_2026-09-30.xlsx', 'ABAFC', 'Abakkus Flexi Cap Fund'),
])
def test_run3b_read_real_index_sheet(filename, code, name):
    from app.services.analytics.portfolio_disclosure_parsing import read_index_sheet
    assert read_index_sheet((_FIXTURES / filename).read_bytes())[code] == name


def test_run3b_quantum_full_name_and_kotak_abbreviations_headers():
    from app.services.analytics.portfolio_disclosure_parsing import read_index_sheet
    quantum = read_index_sheet((_FIXTURES / 'quantum_asof_2026-09-30.xlsx').read_bytes())
    kotak = read_index_sheet((_FIXTURES / 'kotak-mahindra_asof_2026-09-30-trimmed.xlsx').read_bytes())
    assert len(quantum) == 15 and 'QLTEVF' in quantum
    assert kotak['SEF'] == 'Kotak Flexicap Fund'


def _xlsx_bytes(sheets: dict[str, list[list]]) -> bytes:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in sheets.items():
        ws = wb.create_sheet(name)
        for row in rows:
            ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _xls_bytes(sheets: dict[str, list[list]]) -> bytes:
    wb = xlwt.Workbook()
    for name, rows in sheets.items():
        ws = wb.add_sheet(name)
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                ws.write(r, c, value)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_sniff_workbook_format_detects_both():
    assert sniff_workbook_format(_xlsx_bytes({"S1": [["a"]]})) == "xlsx"
    assert sniff_workbook_format(_xls_bytes({"S1": [["a"]]})) == "xls"


@pytest.mark.parametrize('header', [
    'YTM', 'YTM %', 'YTM (%)*', 'YTM~', 'Yield', 'Yield %', '% Yield',
    'Yield to Maturity (YTM)', 'Yield of the instrument', '% Yield ## (annualised)',
])
def test_ytm_header_variants_find_the_column(header):
    _, columns = find_header_row([_HOLDING_ROWS[0] + [header]])
    assert columns['ytm'] == 6


@pytest.mark.parametrize('header', ['Yield to Call @', 'YTC %', 'Yield to call date %'])
def test_yield_to_call_column_never_used_as_ytm(header):
    for headers in ([header], [header, 'Yield of the instrument'], ['YTM', header]):
        _, columns = find_header_row([_HOLDING_ROWS[0] + headers])
        assert columns.get('ytm') == (None if len(headers) == 1 else 6 + headers.index(
            'YTM' if 'YTM' in headers else 'Yield of the instrument'))


def _debt_rows(rows, extra_headers=('YTM',), section='Debt Instruments'):
    header = _HOLDING_ROWS[0] + list(extra_headers)
    _, columns = find_header_row([header])
    return parse_sheet_rows([[section], *rows], columns, Decimal(1))


def test_yield_fraction_column_is_scaled_to_percent():
    holdings = _debt_rows([
        ['Bond', 'IN0020250018', 'CRISIL AAA', 1, 50, 50, '0.0642'],
        ['Bond two', 'IN0020250018', 'CRISIL AAA', 1, 50, 50, '0.052'],
        ['Grand Total', '', '', '', 100, 100, '7.25'],
        ['Annualised Portfolio YTM', '', '', '', '', '', '8.00'],
    ])
    assert [h.ytm for h in holdings] == [Decimal('6.4200'), Decimal('5.2')]


def test_yield_percent_column_kept():
    holdings = _debt_rows([
        ['Bond', 'IN0020250018', '', 1, 50, 50, '6.42'],
        ['Bond two', 'IN0020250018', '', 1, 50, 50, '0.5'],
    ])
    assert [h.ytm for h in holdings] == [Decimal('6.4200'), Decimal('0.5')]


@pytest.mark.parametrize('value', [None, '', 'NA', 'NaN', '#VALUE!'])
def test_unknown_yield_is_none_not_zero(value):
    assert _debt_rows([['Bond', 'IN0020250018', '', 1, 100, 100, value]])[0].ytm is None


@pytest.mark.parametrize('dedicated', [False, True])
def test_debt_row_rating_goes_to_rating_raw_and_bucket(dedicated):
    rating = '  CRISIL AAA  '
    row = ['7.68% IRFC (24/11/2026)', 'IN0020250018', 'Banks' if dedicated else rating, 1, 100, 100]
    holding = _debt_rows([row + ([rating] if dedicated else [])],
                         ('Rating',) if dedicated else ())[0]
    assert holding.rating_raw == rating
    assert holding.rating_bucket is RatingBucket.AAA_A1PLUS
    assert holding.sector_raw == row[2]
    assert holding.maturity_date == date(2026, 11, 24)
    assert holding.instrument_kind == 'bond'


@pytest.mark.parametrize('name,section,kind', [
    ('Reliance Retail Ventures', 'Commercial Papers', 'cp'),
    ('Punjab National Bank', 'Certificate of Deposits', 'cd'),
    ('91 Days Tbill (MD 08/10/2026)', 'Money Market Instruments', 'tbill'),
    ('CD 12-Dec-2026', 'Money Market Instruments', 'cd'),
])
def test_money_market_rows_get_instrument_kind_not_cash(name, section, kind):
    h = _debt_rows([['Money Market Instruments'], [section],
                    [name, '', 'CRISIL A1+', 1, 100, 100]], (), section='Debt Instruments')[0]
    assert h.asset_type is AssetType.CASH_EQUIVALENT
    assert h.instrument_kind == kind
    assert h.rating_bucket is RatingBucket.AAA_A1PLUS


def test_rows_without_isin_kept_as_other_instruments():
    rows = [_HOLDING_ROWS[0], ['Debt Instruments'],
            ['Unlisted instrument', '', '', 1, 40, 40], ['IRS'],
            ['Interest rate swap', '', '', 1, 10, 10],
            ['Money Market Instruments'], ['TREPS', '', '', 1, 40, 40],
            ['Net Receivables / (Payables)', '', '', '', 10, 10]]
    sheet = parse_workbook(_xlsx_bytes({'Debt': rows}))[0]
    assert len(sheet.holdings) == 4
    assert all(h.isin is None for h in sheet.holdings)
    assert [h.instrument_kind for h in sheet.holdings] == ['other_debt', None, 'treps', 'cash']
    assert sum(h.pct_to_nav for h in sheet.holdings) == Decimal(100)


def test_cash_row_does_not_inherit_previous_certificate_section():
    h = _debt_rows([['Certificate of Deposit'],
                    ['Bank', 'IN0020250018', 'CRISIL A1+', 1, 90, 90],
                    ['Net Current Assets', '', '', '', 10, 10]], (),
                   section='Money Market Instruments')[-1]
    assert h.asset_type is AssetType.CASH_EQUIVALENT
    assert h.instrument_kind == 'cash'


def test_equity_fund_rows_identical_to_before():
    import hashlib
    import json
    from dataclasses import asdict
    sheets = parse_workbook((_FIXTURES / 'canara-robeco-small-cap_asof_2026-09-30.xlsx').read_bytes())
    legacy_fields = ('instrument_name', 'isin', 'sector_raw', 'asset_type', 'quantity', 'market_value', 'pct_to_nav')
    legacy = [[{k: asdict(h)[k] for k in legacy_fields} for h in s.holdings] for s in sheets]
    # Captured from the pre-Task-5 parser on this checked-in equity workbook.
    assert hashlib.sha256(json.dumps(legacy, default=str, sort_keys=True).encode()).hexdigest() == (
        'cb1298f87a75708987c42e2d11995e2948e617d702220fd42c2aafe04d98ee17')
    for s in sheets:
        assert s.error is None
        for h in s.holdings:
            if h.asset_type is AssetType.EQUITY_DOMESTIC:
                assert (h.rating_raw, h.rating_bucket, h.ytm, h.maturity_date, h.instrument_kind) == (None,) * 5


@pytest.mark.parametrize('stem,sheet_name,bonds', [
    ('bandhan-debt-funds', 'Bandhan ON', [('Canara Bank', 'CRISIL A1+', '5.1928', None),
        ('91 Days Tbill (MD 08/10/2026)', 'SOVEREIGN', '5.2', date(2026, 10, 8))]),
    ('bandhan-debt-funds', 'Bandhan LF', [('5.74% GOI (MD 15/11/2026)', 'SOVEREIGN', '5.3348', date(2026, 11, 15))]),
    ('canara-robeco-liquid', 'LI', [('7.68% Indian Railway Finance Corporation', 'CRISIL AAA', '6.38', date(2026, 11, 24)),
        ('HDFC Bank Ltd (14/12/2026)', 'CARE A1+', '6.32', date(2026, 12, 14))]),
    ('mirae-asset-liquid', 'MACMF', [('7.55% REC Ltd. (MD 31/10/2026)', 'CRISIL AAA', '6.325', date(2026, 10, 31))]),
    ('lic-consolidated-debt', 'LDBOND', [('7.48% National Bk for Agriculture & Rural', 'CRISIL AAA', '7.79', None),
        ('7.3% Government of India', 'SOVEREIGN', '7.797', None)]),
    ('franklin-templeton-long-term', 'FILTF', [('7.50% Tamil Nadu SDL (24-Apr-2031)', 'SOVEREIGN', '7.568006125', date(2031, 4, 24))]),
    ('icici-prudential-overnight-fund', 'OVERNITE', [('364 Days Treasury Bills', 'SOV', '5.2', None),
        ('91 Days Treasury Bills', 'SOV', '5.2', None)]),
    ('sundaram-fixed-income', 'SFRLTP', [('Indian Railway Finance Corporation Ltd', 'ICRA AAA', '7.695', date(2029, 7, 31)),
        ('LIC Housing Finance Ltd - 7.7% - 16/05', 'CRISIL AAA', '7.875', date(2028, 5, 16))]),
    ('pgim-india-liquid', 'Liquid', [('8.15% Tata Steel Ltd.', 'CARE AA+', '5.935', None),
        ('8.95% Bharti Telecom Ltd.', 'CRISIL AAA', '7.1976', None)]),
])
def test_fixture_known_bonds(stem, sheet_name, bonds):
    filename = next(_FIXTURES.glob(stem + '_asof_*')).name
    sheet = _parsed_fixture(filename, filename)[sheet_name]
    assert sheet.error is None
    for prefix, rating, ytm, maturity in bonds:
        h = next(h for h in sheet.holdings if h.instrument_name.startswith(prefix))
        assert h.rating_raw == rating
        assert h.rating_bucket is (RatingBucket.SOVEREIGN if rating in {'SOV', 'SOVEREIGN'}
                                   else RatingBucket.AA if rating == 'CARE AA+' else RatingBucket.AAA_A1PLUS)
        assert h.ytm == Decimal(ytm)
        assert h.maturity_date == maturity


@pytest.mark.parametrize('stem,sheet_name,prefix,kind,ytm', [
    ('helios-overnight', 'HOF', 'TREPS', 'treps', '5.12971'),
    ('baroda-bnp-paribas-overnight-yr51', 'YR51', '91 Days Tbill', 'tbill', '5.2'),
    ('choice-overnight', 'Sheet', 'TREPS', 'treps', '5.11'),
    ('monarch-overnight-monthly', 'MNOVNFD', '5.30% Reverse Repo', 'treps', '5.30'),
])
def test_fixture_overnight_known_instruments(stem, sheet_name, prefix, kind, ytm):
    filename = next(_FIXTURES.glob(stem + '_asof_*')).name
    sheet = _parsed_fixture(filename, filename)[sheet_name]
    assert sheet.error is None
    h = next(h for h in sheet.holdings if h.instrument_name.startswith(prefix))
    assert h.instrument_kind == kind
    assert h.ytm == Decimal(ytm)
    if kind == 'treps':
        assert h.rating_raw is None
        assert h.rating_bucket is RatingBucket.UNRATED


def test_sniff_workbook_format_rejects_unknown():
    with pytest.raises(ValueError):
        sniff_workbook_format(b"not a workbook")


def test_market_value_multiplier_recognizes_units():
    assert market_value_multiplier("Market Value") == Decimal("1")
    assert market_value_multiplier("Market Value (Rs.)") == Decimal("1")
    assert market_value_multiplier("Market Value (₹)") == Decimal("1")
    assert market_value_multiplier("Market Value (Rs. in Lakhs)") == Decimal("100000")
    assert market_value_multiplier("Market Value (Rs. in Crores)") == Decimal("10000000")


def test_market_value_multiplier_raises_on_unrecognized_unit():
    # A future AMC's "(Rs. in '000s)" must not be silently treated as bare rupees --
    # the parenthetical names a scale this function doesn't recognize.
    with pytest.raises(ValueError):
        market_value_multiplier("Market Value (Rs. in '000s)")

# append to backend/tests/services/analytics/test_portfolio_disclosure_parsing.py
from app.models.enums import AssetType

_HOLDING_ROWS = [
    ["Name of the Instrument", "ISIN", "Industry", "Quantity", "Market Value (Rs. in Lakhs)", "% to NAV"],
    ["Equity & Equity Related", "", "", "", "", ""],
    ["HDFC Bank Ltd", "INE040A01034", "Banks", 1000, 15.00, 2.5],
    ["Reliance Industries Ltd", "INE002A01018", "Petroleum Products", 500, 20.00, 3.3],
    ["Sub Total", "", "", "", 35.00, 5.8],
    ["Money Market Instruments", "", "", "", "", ""],
    ["Net Receivables/Payables", "", "", "", 1.00, 0.2],
    ["Total", "", "", "", 36.00, 6.0],
]


def test_find_header_row_locates_header_below_a_title_banner():
    rows = [["Nippon India Large Cap Fund - Portfolio as on 31-Aug-2026"], [], *_HOLDING_ROWS]
    result = find_header_row(rows)
    assert result is not None
    row_index, columns = result
    assert row_index == 2
    assert columns["instrument_name"] == 0
    assert columns["isin"] == 1
    assert columns["market_value"] == 4
    assert columns["pct_to_nav"] == 5


def test_find_header_row_returns_none_for_a_non_holdings_sheet():
    assert find_header_row([["Index"], ["Scheme Code", "Scheme Name"], ["YB01", "Scheme A"]]) is None


def test_find_header_row_matches_pct_to_aum_header():
    # Choice and Aditya Birla Sun Life label this column "% to AUM", not "% to NAV".
    rows = [["Name of the Instrument", "ISIN", "Industry", "Quantity", "Market Value", "% to AUM"],
            ["HDFC Bank Ltd", "INE040A01034", "Banks", 1000, 15.00, 2.5]]
    result = find_header_row(rows)
    assert result is not None
    assert result[1]["pct_to_nav"] == 5


def _hsbc_nov2026_rows(title):
    # Shape of HSBC's Nov 2026 per-scheme workbooks: the weight column is spelled out
    # ("Percentage to Net Assets", no "%"), and the full title sits on row 2.
    return [["HSBC Mutual Fund"], [title],
            [f"{title}(An open ended fund of fund scheme investing in HSBC Global Investment Funds)"],
            ["Portfolio Statement as of November 30, 2026"], [],
            ["Name of the Instrument", "ISIN", "Rating/Industries", "Quantity", "Market Value\n (Rs in Lacs)",
             "Percentage to Net Assets", "Yield of the Instrument (%)", "YTC @"],
            ["Foreign Mutual Fund Units"],
            ["HSBC GIF Asia Pacific Ex Japan Equity High Dividend", "LU0000000001", "", 1000, 980.50, 98.05],
            ["TREPS", "", "", "", 19.50, 1.95],
            ["Grand Total", "", "", "", 1000.00, 100.00]]


def test_find_header_row_matches_spelled_out_percentage_to_net_assets():
    rows = _hsbc_nov2026_rows("HSBC Brazil Fund")
    result = find_header_row(rows)
    assert result is not None
    assert result[0] == 5
    assert result[1]["pct_to_nav"] == 5
    assert result[1]["market_value"] == 4


def test_hsbc_nov2026_workbook_parses_and_keeps_ex_japan_in_title():
    # "(Ex Japan)" is part of the name, not an "(ex: old name)" note: the title must not be cut
    # to "HSBC Asia Pacific".
    [sheet] = parse_workbook(_xlsx_bytes({"HOAPDF": _hsbc_nov2026_rows("HSBC Asia Pacific (Ex Japan) Dividend Yield Fund")}))
    assert sheet.error is None
    assert len(sheet.holdings) == 2
    assert sum(h.pct_to_nav for h in sheet.holdings) == Decimal("100.00")
    assert sheet.holdings[0].market_value == Decimal("98050000.00")
    assert sheet.title_candidates == ("HSBC Asia Pacific (Ex Japan) Dividend Yield Fund",)


def test_title_ex_former_name_note_still_cut_when_name_survives():
    [sheet] = parse_workbook(_xlsx_bytes({"S1": [["Fund A Flexi Cap Fund (ex: Fund A Multi Cap Fund)"], *_HOLDING_ROWS]}))
    assert sheet.title_candidates == ("Fund A Flexi Cap Fund",)


def test_parse_sheet_rows_stops_at_total_catches_sub_total_and_stamps_asset_type():
    _, columns = find_header_row(_HOLDING_ROWS)
    holdings = parse_sheet_rows(_HOLDING_ROWS[1:], columns, Decimal("100000"))
    # 2 equities + the cash/receivables line, not the "Sub Total" or "Total" rows --
    # the original exact-match terminator check would have ingested "Sub Total" as a
    # third equity holding, double-counting that section's weight.
    assert len(holdings) == 3
    assert holdings[0].instrument_name == "HDFC Bank Ltd"
    assert holdings[0].isin == "INE040A01034"
    assert holdings[0].market_value == Decimal("1500000.00")
    assert holdings[0].asset_type == AssetType.EQUITY_DOMESTIC
    assert holdings[1].asset_type == AssetType.EQUITY_DOMESTIC
    assert holdings[2].instrument_name == "Net Receivables/Payables"
    assert holdings[2].isin is None
    assert holdings[2].asset_type == AssetType.CASH_EQUIVALENT


def test_parse_sheet_rows_defaults_to_other_before_any_section_header():
    rows = [["Some Unlabeled Instrument", "", "", "", 1.00, 0.1], ["Total", "", "", "", 1.00, 0.1]]
    _, columns = find_header_row([_HOLDING_ROWS[0], *rows])
    holdings = parse_sheet_rows(rows, columns, Decimal("1"))
    assert holdings[0].asset_type == AssetType.OTHER


def test_parse_sheet_rows_handles_percent_values_written_as_text():
    rows = [["HDFC Bank Ltd", "INE040A01034", "Banks", 1000, "15.00", "2.50%"],
            ["Total", "", "", "", "15.00", "2.50%"]]
    _, columns = find_header_row([_HOLDING_ROWS[0], *rows])
    holdings = parse_sheet_rows(rows, columns, Decimal("1"))
    assert len(holdings) == 1
    assert holdings[0].pct_to_nav == Decimal("2.50")


def test_parse_workbook_skips_non_holdings_sheets_and_normalizes_crores():
    crore_rows = [
        ["Name of the Instrument", "ISIN", "Industry", "Quantity", "Market Value (Rs. in Crores)", "% to NAV"],
        ["Equity & Equity Related", "", "", "", "", ""],
        ["Infosys Ltd", "INE009A01021", "IT - Software", 2000, 1.50, 4.0],
    ]
    data = _xlsx_bytes({"Index": [["Scheme Code", "Scheme Name"], ["YB01", "Fund A"]], "Fund A": crore_rows})
    sheets = parse_workbook(data)
    names = {s.sheet_name for s in sheets}
    assert names == {"Fund A"}  # "Index" has no SEBI header row -- silently skipped, not an error
    fund_a = next(s for s in sheets if s.sheet_name == "Fund A")
    assert fund_a.error is None
    assert fund_a.holdings[0].market_value == Decimal("15000000.00")
    assert fund_a.holdings[0].asset_type == AssetType.EQUITY_DOMESTIC

# append to backend/tests/services/analytics/test_portfolio_disclosure_parsing.py
import zipfile
import re
from functools import lru_cache
from pathlib import Path

import xlrd

from app.services.analytics.portfolio_disclosure_parsing import extract_zip_members


def test_extract_zip_members_returns_only_workbook_files():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("Fund A.xlsx", _xlsx_bytes({"Sheet1": [["a"]]}))
        zf.writestr("Fund B.xls", _xls_bytes({"Sheet1": [["a"]]}))
        zf.writestr("readme.txt", "not a workbook")
    members = extract_zip_members(buf.getvalue())
    names = {name for name, _ in members}
    assert names == {"Fund A.xlsx", "Fund B.xls"}


def test_fraction_scale_is_detected_per_sheet_and_stops_at_grand_total():
    rows = [
        _HOLDING_ROWS[0],
        ["Equity & Equity Related"],
        ["Bank", "INE040A01034", "Banks", 10, 1, "0.925"],
        ["Sub Total", "", "", "", 1, "0.925"],
        [],
        ["Net Receivables / (Payables)", "", "", "", 1, "0.075"],
        ["GRAND TOTAL", "", "", "", 2, 1],
        ["Annexure Bank", "INE040A01034", "Banks", 10, 10000, 500],
    ]
    point_rows = [list(r) for r in rows[:7]]
    point_rows[2][-1] = "92.5"
    point_rows[5][-1] = "7.5"
    point_rows[6][-1] = "100"
    sheets = parse_workbook(_xlsx_bytes({"Fraction": rows, "Points": point_rows}))
    assert len(sheets) == 2
    for sheet in sheets:
        assert len(sheet.holdings) == 2
        assert sum((h.pct_to_nav for h in sheet.holdings), Decimal(0)) == Decimal(100)
        assert sheet.holdings[-1].asset_type == AssetType.CASH_EQUIVALENT


def test_header_positions_isin_first_and_shifted_isin_cells():
    rows = [
        ["", "ISIN Code", "Name of Instrument", "Industry", "Quantity", "Mkt Value Rs. in Lacs", "% of Net Asset"],
        ["", "Equity & Equity Related"],
        ["code", "**", "Bank", "Banks", 10, 1, 100, "INE040A01034"],
    ]
    sheet = parse_workbook(_xlsx_bytes({"Holding": rows}))[0]
    assert sheet.error is None
    assert sheet.holdings[0].isin == "INE040A01034"
    assert sheet.holdings[0].market_value == Decimal(100000)


@pytest.mark.parametrize("text", ["NaN", "Infinity", "-Infinity", "#VALUE!"])
def test_nonfinite_or_error_cells_never_become_holdings(text):
    rows = [["Bank", "INE040A01034", "Banks", 10, text, 100]]
    _, columns = find_header_row([_HOLDING_ROWS[0], *rows])
    assert parse_sheet_rows(rows, columns, Decimal(1)) == []


def test_merged_name_header_and_total_label_in_another_column():
    rows = [
        ["Name of Instrument", "", "", "ISIN", "Industry", "Quantity", "Market Value (Rs.in Lacs)", "% to NAV"],
        ["Equity & Equity Related"],
        ["", "", "Bank", "INE040A01034", "Banks", 10, 1, 0.95],
        ["", "", "Net Current Assets", "", "", "", 1, 0.05],
        ["", "", "", "", "Grand Total", "", 2, 1],
    ]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert [h.instrument_name for h in sheet.holdings] == ["Bank", "Net Current Assets"]
    assert sheet.holdings[0].pct_to_nav == Decimal(95)


def test_numeric_category_headers_are_not_positions_and_underscore_total_stops():
    rows = [
        _HOLDING_ROWS[0],
        ["Debt Instruments", "", "", "", 10, 0.95],
        ["Listed / Awaiting Listing On Stock Exchanges", "", "", "", 10, 0.95],
        ["Government Securities", "", "", "", 10, 0.95],
        ["Bond", "IN0020250018", "Sovereign", 10, 10, 0.95],
        ["Net Receivables", "", "", "", 1, 0.05],
        ["GRAND_TOTAL", "", "", "", 11, 1],
        ["Notes:", "", "", "", "", ""],
        ["Bond annexure", "IN0020250018", "Sovereign", 10, 10, 0.95],
    ]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert len(sheet.holdings) == 2
    assert sheet.holdings[0].asset_type == AssetType.DEBT
    assert sum((h.pct_to_nav for h in sheet.holdings), Decimal(0)) == Decimal(100)


def test_declared_total_is_scaled_but_derivative_positions_remain_disclosed():
    rows = [_HOLDING_ROWS[0], ["Equity & Equity Related"],
            ["Bank", "INE040A01034", "Banks", 10, 1, 0.9],
            ["Derivatives"], ["Bank Future", "", "Banks", -10, -1, -0.8],
            ["Net Current Assets", "", "", "", 1, 0.1],
            ["Grand Total", "", "", "", 2, 1]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert sheet.declared_total == Decimal(100)
    assert sheet.holdings[1].pct_to_nav == Decimal(-80)
    assert sheet.holdings[1].asset_type is AssetType.DERIVATIVE
    assert sum((h.pct_to_nav for h in sheet.holdings), Decimal(0)) == Decimal(20)


def test_sector_raw_is_not_normalized_and_cash_liabilities_override_previous_section():
    rows = [_HOLDING_ROWS[0], ["Equity & Equity Related"],
            ["Bank", "INE040A01034", "  Banks /\n Rating  ", 10, 1, 95],
            ["Foreign Securities"], ["NET CURRENT LIABILITIES", "", "", "", 1, 5]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert sheet.holdings[0].sector_raw == "  Banks /\n Rating  "
    assert sheet.holdings[1].asset_type is AssetType.CASH_EQUIVALENT


def test_scheme_marker_blocks_do_not_mix_portfolios_or_annexures():
    rows = []
    for code in ("001", "002"):
        rows += [[f"SCHEME CODE{code}STARTS"], [f"SCHEME: Fund {code}"], _HOLDING_ROWS[0],
                 ["Equity & Equity Related"], ["Bank", "INE040A01034", "Banks", 1, 1, 100],
                 [f"TOTAL : Fund {code}", "", "", "", 1, ""],
                 ["Defaulted Annexure", "INE040A01034", "Banks", 1, 1, 500],
                 [f"SCHEME CODE{code}ENDS"]]
    sheets = parse_workbook(_xlsx_bytes({"EXPOSURE": rows}))
    assert [s.sheet_name for s in sheets] == ["EXPOSURE:001", "EXPOSURE:002"]
    assert all(len(s.holdings) == 1 for s in sheets)
    assert all(s.declared_total is None for s in sheets)


def test_irs_section_is_derivative():
    rows = [_HOLDING_ROWS[0], ["IRS"], ["IRS - Contract", "", "", 1, 1, 5]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert sheet.holdings[0].asset_type is AssetType.DERIVATIVE


def test_zero_value_segregated_positions_with_tiny_weight_marker_are_retained():
    rows = [_HOLDING_ROWS[0], ["Debt Instruments"],
            ["Defaulted Bond", "INE528G08352", "ICRA-D", 950, 0, "*"],
            ["Net Current Assets", "", "", "", 0, "*"]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert len(sheet.holdings) == 2
    assert all(h.market_value == Decimal(0) and h.pct_to_nav == Decimal(0) for h in sheet.holdings)


def test_gold_silver_related_section_classifies_its_positions():
    rows = [_HOLDING_ROWS[0], ["Gold/Silver related"], ["Metal Position", "", "", 10, 1, 100]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert sheet.holdings[0].asset_type is AssetType.GOLD_SILVER


def test_invalid_declared_total_is_a_sheet_error_and_does_not_lose_other_sheets():
    good = [_HOLDING_ROWS[0], ["Bank", "INE040A01034", "Banks", 1, 1, 100]]
    bad = [*good, ["Grand Total", "", "", "", 1, "#VALUE!"]]
    sheets = {s.sheet_name: s for s in parse_workbook(_xlsx_bytes({"Good": good, "Bad": bad}))}
    assert sheets["Good"].error is None
    assert sheets["Good"].holdings
    assert sheets["Bad"].error is not None
    assert "declared total" in sheets["Bad"].error


_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "portfolio_disclosures"
_NON_HOLDINGS = {"index", "scheme", "sheet1-index", "derivative", "annexure", "f & o disclosure",
                 "common notes", "xdo_metadata"}
# Only legitimately exceptional totals may be listed here, with a reason per sheet.
REAL_SHEET_SUM_ALLOWLIST = {
    ('quant-all-schemes_asof_2026-09-30.xlsx', 'qMES'):
        ('Source-duplicated TREPS/NCA rows inflate the non-derivative sum.', Decimal('115.744795'), Decimal('100.000000')),
    ('quant-all-schemes_asof_2026-09-30.xlsx', 'qMAB'):
        ('Source-duplicated TREPS/NCA rows inflate the non-derivative sum.', Decimal('102.254827'), Decimal('100.000000')),
    ('quant-arbitrage_asof_2026-09-30.xlsx', 'quant_Arbitrage_Fund'):
        ('Source-duplicated TREPS/NCA rows inflate the non-derivative sum.', Decimal('102.254827'), Decimal('100.000000')),
    ('tata_asof_2026-09-30.xlsx', 'TMAOF'):
        ('Negative commodity hedges are memo; non-derivative rows total 94.73 against a 100 Grand Total.', Decimal('94.730000'), Decimal('100.000000')),
    ('uti-consolidated_asof_2026-09-30.zip', 'EXPOSURE:176'):
        ('Source numeric weights total 101.28%; NCA has a rounded-zero marker.', Decimal('101.280000'), None),
    ('uti-consolidated_asof_2026-09-30.zip', 'EXPOSURE:747'):
        ('Zero-NAV segregated YES Bank portfolio.', Decimal('0.000000'), None),
    ('uti-consolidated_asof_2026-09-30.zip', 'EXPOSURE:748'):
        ('Zero-NAV segregated YES Bank portfolio.', Decimal('0.000000'), None),
}

REAL_SHEET_PARSE_ERROR_ALLOWLIST = {
    ('the-wealth-company-gold-etf_asof_2026-09-30.xlsx', 'WCGE'):
        ('Source mixes percentage-point gold weights with fractional cash weights; no authorized reweighting.',
         Decimal('97.0894504019786352648'), Decimal('100')),
}


@lru_cache(maxsize=None)
def _fixture_workbooks(filename):
    data = (_FIXTURES / filename).read_bytes()
    if data.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if "[Content_Types].xml" not in archive.namelist():
                return [(n, archive.read(n)) for n in archive.namelist() if n.lower().endswith((".xls", ".xlsx"))]
    return [(filename, data)]


def _raw_sheets(data):
    if data.startswith(b"PK"):
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
        try:
            for ws in wb:
                if ws.title.lower() in _NON_HOLDINGS or ws.title.lower().startswith("derivative"):
                    continue
                rows = []
                for row in ws.iter_rows(values_only=True):
                    rows.append(list(row))
                    if any(re.match(r"grand\s+total", str(c or ""), re.I) for c in row):
                        break
                yield ws.title, rows
        finally:
            wb.close()
    else:
        wb = xlrd.open_workbook(file_contents=data)
        try:
            for ws in wb.sheets():
                yield ws.name, [ws.row_values(i) for i in range(ws.nrows)]
        finally:
            wb.release_resources()


def _fixture_cases():
    cases = []
    for path in sorted(_FIXTURES.iterdir()):
        if path.suffix.lower() not in {".xls", ".xlsx", ".zip"}:
            continue
        for member, data in _fixture_workbooks(path.name):
            for name, rows in _raw_sheets(data):
                if name.lower() in _NON_HOLDINGS or "performance" in name.lower():
                    continue
                # Independent SEBI-header inventory, so parser skips cannot hide a fixture.
                is_holdings = any(
                    re.search(r"name.*instrument|instrument.*name|company/issuer", " ".join(str(c or "") for c in row), re.I)
                    and any("%" in str(c) and re.search(r"nav|aum|asset", str(c), re.I) for c in row)
                    for row in rows[:40]
                )
                if is_holdings:
                    codes = [re.search(r"SCHEME CODE(\d+)STARTS", str(c)) for row in rows for c in row]
                    codes = [m.group(1) for m in codes if m]
                    if codes:
                        cases.extend((path.name, member, f"{name}:{code}") for code in codes)
                    else:
                        cases.append((path.name, member, name))
    return cases


@lru_cache(maxsize=None)
def _parsed_fixture(filename, member):
    data = dict(_fixture_workbooks(filename))[member]
    return {s.sheet_name: s for s in parse_workbook(data)}


@pytest.mark.parametrize("filename,member,name", _fixture_cases())
def test_every_real_holdings_sheet_parses_with_a_plausible_scaled_total(filename, member, name, request):
    parsed = _parsed_fixture(filename, member)
    assert name in parsed, f"Holdings sheet skipped: {filename}/{member}/{name}"
    sheet = parsed[name]
    key = (filename, name)
    if key in REAL_SHEET_PARSE_ERROR_ALLOWLIST:
        reason, expected_sum, expected_declared = REAL_SHEET_PARSE_ERROR_ALLOWLIST[key]
        assert reason and 'declared total scale disagrees' in sheet.error
        assert sum((h.pct_to_nav for h in sheet.holdings), Decimal(0)) == expected_sum
        assert sheet.declared_total == expected_declared
        import uuid
        from datetime import date
        from app.models.reference import Scheme, DisclosureBatch, SchemeHolding
        from app.models.enums import DisclosureBatchStatus
        from app.services.analytics.amfi_factsheet_client import build_families
        from app.services.analytics.portfolio_disclosure_writer import write_disclosure_batch
        db = request.getfixturevalue('db_session')
        scheme = Scheme(id=uuid.uuid4(), name=name, base_name=name, amc_name='Fixture AMC', sebi_category='Test')
        db.add(scheme); db.flush()
        write_disclosure_batch(db, build_families([scheme])[0], date(2026,9,30), 'Fixture AMC',
            'https://example.test/fixture', sheet.holdings, 'EXACT', Decimal(1),
            parse_errors=[{'error':sheet.error}], declared_total=sheet.declared_total)
        assert db.query(DisclosureBatch).one().status is DisclosureBatchStatus.FAILED
        assert db.query(SchemeHolding).count() == 4
        return
    assert sheet.error is None, sheet.error
    assert sheet.holdings, f"Empty holdings: {filename}/{name}"
    declared = sheet.declared_total
    all_sum = sum((h.pct_to_nav for h in sheet.holdings), Decimal(0))
    nd_sum = sum((h.pct_to_nav for h in sheet.holdings if h.asset_type != AssetType.DERIVATIVE), Decimal(0))
    # A Grand Total reconciles on either basis (derivatives are in NAV for some AMCs, memo for others).
    total = all_sum if declared is None else (all_sum if abs(all_sum - declared) <= abs(nd_sum - declared) else nd_sum)
    key = (filename, name)
    if key in REAL_SHEET_SUM_ALLOWLIST:
        reason, expected_sum, expected_declared = REAL_SHEET_SUM_ALLOWLIST[key]
        assert reason
        assert total.quantize(Decimal("0.000001")) == expected_sum.quantize(Decimal("0.000001")), f"{key}: {total}"
        assert (declared.quantize(Decimal("0.000001")) if declared is not None else None) == expected_declared
        # An exception to the fixture gate never becomes an exception to Write.
        import uuid
        from datetime import date
        from app.models.reference import Scheme, DisclosureBatch, SchemeHolding
        from app.models.enums import DisclosureBatchStatus
        from app.services.analytics.amfi_factsheet_client import build_families
        from app.services.analytics.portfolio_disclosure_writer import write_disclosure_batch
        db = request.getfixturevalue("db_session")
        scheme = Scheme(id=uuid.uuid4(), name=name, base_name=name, amc_name="Fixture AMC", sebi_category="Test")
        db.add(scheme)
        db.flush()
        write_disclosure_batch(db, build_families([scheme])[0], date(2026, 9, 30), "Fixture AMC",
                               "https://example.test/fixture", sheet.holdings, "EXACT", Decimal(1),
                               declared_total=declared)
        batch = db.query(DisclosureBatch).filter_by(scheme_id=scheme.id).one()
        assert batch.status is DisclosureBatchStatus.FAILED
        assert db.query(SchemeHolding).filter_by(batch_id=batch.id).count() == len(sheet.holdings)
    elif declared is not None:
        from app.services.analytics.portfolio_disclosure_writer import declared_total_reconciles
        assert declared_total_reconciles(sheet.holdings, declared), f"{key}: all={all_sum}, nonderiv={nd_sum}, declared={declared}"
    else:
        assert Decimal(90) <= total <= Decimal(101), f"{key}: sum={total}"


# FIX ROUND 1: regressions from the independent review.
def test_fix_h1_numeric_position_named_like_a_section_is_retained():
    rows = [_HOLDING_ROWS[0], ["Debt Instruments"],
            ["Government Securities", "IN0020250018", "Sovereign", 10, 28597, 3.56],
            ["Government Securities", "", "", 10, 5, 0.5]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert len(sheet.holdings) == 2
    assert sheet.holdings[0].isin == "IN0020250018"


def test_fix_h1_icici_banpsu_keeps_every_government_security_position():
    filename = "icici-prudential_asof_2026-09-30-trimmed.zip"
    member = "ICICI Prudential Banking and PSU Debt Fund.xlsx"
    sheet = _parsed_fixture(filename, member)["BANPSU"]
    rows = dict(_raw_sheets(dict(_fixture_workbooks(filename))[member]))["BANPSU"]
    header, columns = find_header_row(rows)
    source = [r for r in rows[header+1:] if str(r[columns["instrument_name"]]).strip() == "Government Securities"
              and re.fullmatch(r"IN[A-Z0-9]{10}", str(r[columns["isin"]]))]
    positions = [h for h in sheet.holdings if h.instrument_name == "Government Securities" and h.isin]
    assert len(source) >= 9
    assert len(positions) == len(source)
    assert any(h.isin == "IN0020250018" for h in positions)


@pytest.mark.parametrize("marker", ["^", "$", "*"])
def test_fix_m1_tiny_weight_markers_keep_nonzero_positions(marker):
    rows = [_HOLDING_ROWS[0], ["Equity & Equity Related"],
            ["Oil India", "INE274J01014", "Oil", 10, 157, marker]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert len(sheet.holdings) == 1
    assert sheet.holdings[0].market_value == Decimal(15700000)
    assert sheet.holdings[0].pct_to_nav == Decimal(0)


def test_fix_m2_fraction_rows_with_explicit_percent_total_are_scaled_from_rows():
    rows = [_HOLDING_ROWS[0], ["Equity & Equity Related"],
            ["Bank", "INE040A01034", "Banks", 10, 1, 0.95],
            ["Net Current Assets", "", "", "", 1, 0.05],
            ["Grand Total", "", "", "", 2, "100%"]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert sheet.error is None
    assert sheet.declared_total == Decimal(100)
    assert sum((h.pct_to_nav for h in sheet.holdings), Decimal(0)) == Decimal(100)


def test_fix_m2_inconsistent_numeric_total_scale_is_rejected():
    rows = [_HOLDING_ROWS[0], ["Bank", "INE040A01034", "Banks", 10, 1, 0.95],
            ["Net Current Assets", "", "", "", 1, 0.05],
            ["Grand Total", "", "", "", 2, 100]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert sheet.error is not None and "scale" in sheet.error.lower()
    assert sheet.holdings  # retained for FAILED-batch diagnostics


def test_fix_h3_arbitrage_keeps_long_equity_and_types_short_or_contract_rows():
    rows = [_HOLDING_ROWS[0], ["ARBITRAGE"],
            ["Tata Steel Limited", "INE081A01020", "Metals", 10, 1, 70],
            ["Tata Steel Limited Oct26", "", "Stock Futures", -10, -1, -60],
            ["Bank LTD^", "INE040A01034", "Banks", -10, -1, -5],
            ["Bank Oct2026", "", "Banks", 10, 1, 2],
            ["Index contract", "", "Index Options", 1, 1, 1]]
    holdings = parse_workbook(_xlsx_bytes({"Fund": rows}))[0].holdings
    assert holdings[0].asset_type is AssetType.EQUITY_DOMESTIC
    assert all(h.asset_type is AssetType.DERIVATIVE for h in holdings[1:])


@pytest.mark.parametrize("filename,member,name", [
    ("dsp_asof_2026-09-30.zip", "DSP Equity FOF ISIN Portfolio as on 30 Sep 2026.xlsx", "ARBITRAGE"),
    ("dsp_asof_2026-09-30.zip", "DSP Equity FOF ISIN Portfolio as on 30 Sep 2026.xlsx", "DAAF"),
    ("dsp_asof_2026-09-30.zip", "DSP Equity FOF ISIN Portfolio as on 30 Sep 2026.xlsx", "VALUE"),
    ("tata_asof_2026-09-30.xlsx", "tata_asof_2026-09-30.xlsx", "TAF"),
    ("tata_asof_2026-09-30.xlsx", "tata_asof_2026-09-30.xlsx", "TMAOF"),
])
def test_fix_h3_real_negative_equity_exposures_are_derivatives(filename, member, name):
    sheet = _parsed_fixture(filename, member)[name]
    negatives = [h for h in sheet.holdings if h.quantity is not None and h.quantity < 0]
    assert negatives
    assert all(h.asset_type is AssetType.DERIVATIVE for h in negatives)


def test_fix_h3_physical_gold_silver_do_not_inherit_equity():
    rows = [_HOLDING_ROWS[0], ["Equity & Equity Related"], ["COMMODITIES & COMMODITIES RELATED"],
            ["A) Physical Commodities"], ["SILVER (30 KG) COMMODITY", "", "", 10, 1, 100]]
    assert parse_workbook(_xlsx_bytes({"Fund": rows}))[0].holdings[0].asset_type is AssetType.GOLD_SILVER


def test_fix_l1_biff_skips_derivative_and_performance_sheets():
    data = _xls_bytes({"Holdings": _HOLDING_ROWS, "DerivativeMemo": _HOLDING_ROWS,
                       "Fund Performance": _HOLDING_ROWS})
    assert [s.sheet_name for s in parse_workbook(data)] == ["Holdings"]


def test_fix_l2_terminal_banner_before_header_does_not_truncate_xlsx():
    rows = [["Net Assets", "100"], *_HOLDING_ROWS]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert len(sheet.holdings) == 3


@pytest.mark.parametrize("fmt", ["xlsx", "xls"])
def test_fix_m2_percent_formatted_gross_position_over_one_with_negative_cash(fmt):
    rows = [_HOLDING_ROWS[0], ["Mutual Fund Units"],
            ["Gold ETF", "INF204KB17I5", "", 10, 1, 1.02],
            ["Net Current Assets", "", "", "", -1, -0.02],
            ["Grand Total", "", "", "", 1, 1]]
    if fmt == "xlsx":
        wb = openpyxl.Workbook()
        ws = wb.active
        for row in rows: ws.append(row)
        for row in (3, 4, 5): ws.cell(row, 6).number_format = "0.00%"
    else:
        wb = xlwt.Workbook()
        ws = wb.add_sheet("Fund")
        style = xlwt.easyxf(num_format_str="0.00%")
        for r, row in enumerate(rows):
            for c, cell in enumerate(row):
                ws.write(r, c, cell, style if r >= 2 and c == 5 else xlwt.Style.default_style)
    out = io.BytesIO()
    wb.save(out)
    sheet = parse_workbook(out.getvalue())[0]
    assert sheet.error is None
    assert sheet.holdings[0].pct_to_nav == Decimal(102)
    assert sheet.holdings[1].pct_to_nav == Decimal(-2)
    assert sheet.declared_total == Decimal(100)


def test_fix_h1_position_named_notes_does_not_end_a_live_isin_table():
    rows = [_HOLDING_ROWS[0], ["Debt Instruments"],
            ["Notes:", "IN000438C043", "Sovereign", 10, 1, 40],
            ["Bond", "IN000439C041", "Sovereign", 10, 1, 60],
            ["Grand Total", "", "", "", 2, 100]]
    sheet = parse_workbook(_xlsx_bytes({"Fund": rows}))[0]
    assert len(sheet.holdings) == 2


@pytest.mark.parametrize("name,member", [
    ("BAF", "ICICI Prudential Balanced Advantage Fund.xlsx"),
    ("ARBITRAGE", "ICICI Prudential Arbitrage Fund.xlsx"),
])
def test_fix_h1_icici_numeric_aggregate_summaries_do_not_duplicate_positions(name, member):
    sheet = _parsed_fixture("icici-prudential_asof_2026-09-30-trimmed.zip", member)[name]
    assert abs(sum((h.pct_to_nav for h in sheet.holdings), Decimal(0))-sheet.declared_total) <= Decimal("1.5")


def test_fix_h1_absl_notes_named_bond_does_not_drop_tail_positions():
    sheet = _parsed_fixture("aditya-birla-sun-life_asof_2026-09-30.zip", "30092026_ABSLMF_MonthlyDisclosure.xls")["BSLIF"]
    assert any(h.isin == "IN000438C043" for h in sheet.holdings)
    assert abs(sum((h.pct_to_nav for h in sheet.holdings), Decimal(0))-sheet.declared_total) <= Decimal("1.5")


# Frozen independent NAVAll base-name snapshot (local capture cache, 2026-10-14).
# Includes stale/segregated families; tests never depend on the ignored live cache.
_UTI_REALISTIC_FAMILY_NAMES = (
    'UTI - Arbitrage Fund',
    'UTI - BSE Sensex Next 50 Exchange Traded Fund',
    'UTI - Banking and Financial Services Fund',
    'UTI - Bond Fund ( Segregated - 17022020 )',
    'UTI - Capital Protection Oriented Scheme - Series IX-I (1467 Days)',
    'UTI - Capital Protection Oriented Scheme - Series IX-II (1462 Days)',
    'UTI - Capital Protection Oriented Scheme - Series IX-III (1389 Days)',
    'UTI - Capital Protection Oriented Scheme - Series VIII-II (1831 Days)',
    'UTI - Capital Protection Oriented Scheme - Series VIII-III (1281 Days)',
    'UTI - Capital Protection Oriented Scheme - Series VIII-IV (1996 Days)',
    'UTI - Capital Protection Oriented Scheme - Series X-II (1134 Days)',
    'UTI - Corporate Bond Fund',
    'UTI - Credit Risk Fund (Segregated - 06032020)',
    'UTI - Credit Risk Fund (Segregated - 07072020)',
    'UTI - Credit Risk Fund (Segregated - 17022019)',
    'UTI - Credit Risk Fund.',
    'UTI - Dividend Yield Fund',
    'UTI - Dual Advantage Fixed Term Fund Series II - I (1998 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series II-II (1997 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series II-III (1998 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series II-IV (1997 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series II-V (1997 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series III-I (1998 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series IV-I (1279 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series IV-II (1278 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series IV-III (1279 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series IV-IV (1997 Days)',
    'UTI - Dual Advantage Fixed Term Fund Series V - I (1103 Days)',
    'UTI - Dynamic Bond Fund ( Segregated - 17022020)',
    'UTI - Equity Savings Fund',
    'UTI - FIIF Annual Interval Plan II',
    'UTI - FIIF Annual Interval Plan IV',
    'UTI - FIIF Half Yearly Plan I',
    'UTI - FIIF Half Yearly Plan II',
    'UTI - FIIF Monthly Interval Plan I',
    'UTI - FIIF Monthly Interval Plan II',
    'UTI - FIIF Quarterly Interval Plan III',
    'UTI - FIIF Sr-2 Quarterly Interval Plan IV',
    'UTI - FIIF Sr-2 Quarterly Interval Plan VII',
    'UTI - FTIF - Series XXVI - Plan IX(1113 Days)',
    'UTI - FTIF - Series XXVI - Plan X (1107 Days)',
    'UTI - FTIF - Series XXVI - Plan XI (1105 Days)',
    'UTI - FTIF - Series XXVI - Plan XII (1096 Days)',
    'UTI - FTIF - Series XXVI - Plan XIII (1124 Days)',
    'UTI - FTIF - Series XXVI - Plan XIV (1105 Days)',
    'UTI - FTIF - Series XXVI - Plan XV (1097 Days)',
    'UTI - FTIF - Series XXVII - Plan I (1113 Days)',
    'UTI - FTIF - Series XXVII - Plan II (1161 Days)',
    'UTI - FTIF - Series XXVII - Plan III (1096 Days)',
    'UTI - FTIF - Series XXVII - Plan IV (1113 Days)',
    'UTI - FTIF - Series XXVII - Plan V (1097 Days)',
    'UTI - FTIF - Series XXVII - Plan VI (1113 Days)',
    'UTI - FTIF - Series XXVII - Plan VII (1104 Days)',
    'UTI - FTIF SERIES XXVII - PLAN IX (1160 DAYS)',
    'UTI - FTIF SERIES XXVII - PLAN VIII (1117 DAYS)',
    'UTI - FTIF SERIES XXVII - PLAN X (1118 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN I (1230 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN II (1210 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN III (1203 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN IV (1204 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN IX (1168 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN V (1190 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN VI (1190 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN VII (1169 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN VIII (1171 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN X (1153 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN XI (1161 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN XII (1154 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN XIII (1134 DAYS)',
    'UTI - FTIF SERIES XXVIII - PLAN XIV (1147 DAYS)',
    'UTI - FTIF Series XXIV - XIV (1831 Days)',
    'UTI - FTIF Series XXV-Plan-X (1229 Days)',
    'UTI - FTIF Series XXV-Plan-XI (1211 Days)',
    'UTI - FTIF Series XXV-Plan-XII (1198 Days)',
    'UTI - FTIF Series XXVI-Plan-I (1182 Days)',
    'UTI - FTIF Series XXVI-Plan-II (1176 Days)',
    'UTI - FTIF Series XXVI-Plan-III (1169 Days)',
    'UTI - FTIF Series XXVI-Plan-V (1160 Days)',
    'UTI - FTIF Series XXVI-Plan-VI (1146 Days)',
    'UTI - FTIF Series XXVI-Plan-VII (1140 Days)',
    'UTI - FTIF Series XXVI-Plan-VIII (1154 Days)',
    'UTI - Fixed Term Income Fund Series XXX-III (1106 Days)',
    'UTI - Fixed Term Income Fund Series XXX-IV (1125 Days)',
    'UTI - Fixed Term Income Fund Series XXX-IX (1266 Days)',
    'UTI - Fixed Term Income Fund Series XXX-V (1135 Days)',
    'UTI - Fixed Term Income Fund Series XXX-VI (1107 Days)',
    'UTI - Fixed Term Income Fund Series XXX-VIII (1286 Days)',
    'UTI - Fixed Term Income Fund Series XXX-X (1267 Days)',
    'UTI - Fixed Term Income Fund Series XXX-XI (1246 Days)',
    'UTI - Fixed Term Income Fund Series XXX-XII (1254 Days)',
    'UTI - Fixed Term Income Fund Series XXX-XIII (1224 Days)',
    'UTI - Fixed Term Income Fund Series XXX-XIV (1209 Days)',
    'UTI - Fixed Term Income Fund Series XXX-XV (1223 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-I (1209 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-II (1222 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-III (1174 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-IV (1204 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-IX (1168 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-V (1174 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-VI (1167 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-VII (1155 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-VIII (1153 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-X (1168 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-XI (1169 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-XII (1148 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-XIII (1127 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-XIV (1111 Days)',
    'UTI - Fixed Term Income Fund Series XXXI-XV (1099 Days)',
    'UTI - Fixed Term Income Fund Series XXXII-I(1126 Days)',
    'UTI - Fixed Term Income Fund Series XXXII-II(1111 Days)',
    'UTI - Fixed Term Income Fund Series XXXIII-I (1135 Days)',
    'UTI - Fixed Term Income fund - Series XXIX - I (1134 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - II (1118 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - III (1131 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - IV (1422 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - IX (1109 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - V (1113 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - VI (1135 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - VII (1135 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - VIII (1127 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - XI (1112 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - XIII (1122 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - XIV (1131 DAYS)',
    'UTI - Fixed Term Income fund - Series XXIX - XV (1124 DAYS)',
    'UTI - Fixed Term Income fund - Series XXX - I (1104 DAYS)',
    'UTI - Fixed Term Income fund - Series XXX - II (1107 DAYS)',
    'UTI - Flexi Cap Fund.',
    'UTI - Focussed Equity Fund - Series I ( 2195 Days)',
    'UTI - Focussed Equity Fund - Series IV (1104 Days)',
    'UTI - Focussed Equity Fund - Series V (1102 Days)',
    'UTI - Focussed Equity Fund - Series VI (1150 Days)',
    'UTI - Gilt Fund',
    'UTI - Gold Exchange Traded Fund',
    'UTI - Healthcare Fund',
    'UTI - India Consumer Fund',
    'UTI - Infrastructure Fund',
    'UTI - Large Cap Fund',
    'UTI - Liquid Fund',
    'UTI - Long Term Advantage Fund Series III',
    'UTI - Long Term Advantage Fund Series IV',
    'UTI - Long Term Advantage Fund Series V',
    'UTI - Long Term Advantage Fund Series VI',
    'UTI - Long Term Advantage Fund Series VII',
    'UTI - MNC Fund',
    'UTI - Master Equity Plan Unit Scheme',
    'UTI - Medium Term Fund ( Segregated - 06032020)',
    'UTI - Medium Term Fund (Segregated - 07072020)',
    'UTI - Medium Term Fund (Segregated - 17022020)',
    'UTI - Mid Cap Fund',
    'UTI - Money Market Fund',
    'UTI - Nifty Next 50 Exchange Traded Fund',
    'UTI - Nifty Next 50 Index Fund',
    'UTI - Overnight Fund',
    'UTI - Regular Saving Fund (Segregated - 17022020)',
    'UTI - Transportation and Logistics Fund',
    'UTI - Unit Linked Insurance Plan',
    'UTI 10 year Constant Maturity Gilt Fund',
    'UTI Aggressive Hybrid Fund',
    'UTI Annual Interval Fund - I',
    'UTI Annual Interval Fund - II',
    'UTI BSE Housing Index Fund',
    'UTI BSE India Sector Leaders Exchange Traded Fund',
    'UTI BSE India Sector Leaders Index Fund',
    'UTI BSE Low Volatility Index Fund',
    'UTI BSE Sensex ETF',
    'UTI BSE Sensex Index Fund',
    'UTI Balanced Advantage Fund',
    'UTI Balanced Hybrid Fund',
    'UTI Banking & PSU Debt Fund',
    'UTI CRISIL SDL Maturity April 2033 Index Fund',
    'UTI CRISIL SDL Maturity June 2027 Index Fund',
    "UTI Children's Equity Fund",
    "UTI Children's Hybrid Fund",
    'UTI Conservative Hybrid Fund',
    'UTI Dynamic Term Fund',
    'UTI ELSS Tax Saver Fund',
    'UTI Fixed Term Income Fund - Series XXXV-I (1260Days)',
    'UTI Fixed Term Income Fund - Series XXXV-II (1223 Days)',
    'UTI Fixed Term Income Fund - Series XXXV-III (1176 Days)',
    'UTI Fixed Term Income Fund Series XXXVI - I (1574 Days)',
    'UTI Floating Interest Rates Fund',
    'UTI Focused Fund (30 stocks)',
    'UTI Gold ETF Fund of Fund',
    'UTI Income Plus Arbitrage Active Fund of Fund',
    'UTI Innovation Fund',
    'UTI Large & Mid Cap Fund',
    'UTI Long Term Fund',
    'UTI Medium Term Fund',
    'UTI Medium to Long Term Fund',
    'UTI Multi Asset Allocation Fund',
    'UTI Multi Cap Fund',
    'UTI NIFTY SDL Plus AAA PSU Bond Apr 2026 75:25 Index Fund',
    'UTI NIFTY SDL Plus AAA PSU Bond Apr 2028- 75:25 Index Fund',
    'UTI Nifty 10 yr Benchmark G-Sec ETF',
    'UTI Nifty 1D Rate Liquid ETF - Growth',
    'UTI Nifty 200 Momentum 30 Index Fund',
    'UTI Nifty 200 Quality 30 Index Fund',
    'UTI Nifty 5 yr Benchmark G-Sec ETF',
    'UTI Nifty 50 ETF',
    'UTI Nifty 50 Index Fund',
    'UTI Nifty 500 Exchange Traded Fund',
    'UTI Nifty 500 Index Fund',
    'UTI Nifty 500 Value 50 Index Fund',
    'UTI Nifty Alpha Low-Volatility 30 Index Fund',
    'UTI Nifty Bank ETF',
    'UTI Nifty IT ETF',
    'UTI Nifty India Manufacturing Index Fund',
    'UTI Nifty Midcap 150 Exchange Traded Fund',
    'UTI Nifty Midcap 150 Index Fund',
    'UTI Nifty Midcap 150 Quality 50 Index Fund',
    'UTI Nifty Midsmallcap 400 Momentum Quality 100 Index Fund',
    'UTI Nifty Private Bank Index Fund',
    'UTI Nifty50 Equal Weight Index Fund',
    'UTI Nifty500 Shariah Index Fund',
    'UTI Quant Fund',
    'UTI Quarterly Interval Fund - I',
    'UTI Quarterly Interval Fund - II',
    'UTI Quarterly Interval Fund - III',
    'UTI Retirement Fund',
    'UTI Short Term Fund',
    'UTI Silver ETF Fund of Fund',
    'UTI Silver Exchange Traded Fund',
    'UTI Small Cap Fund',
    'UTI Ultra Short Term Fund',
    'UTI Ultra Short to Short Term Fund',
    'UTI Value Fund',
    'UTi - Credit Risk Fund (Segregated - 13092019)',
)

# Exact SCHEME: titles from the unchanged September fixture, frozen before reader implementation.
_UTI_CAPTURED_TITLES = (
    ('EXPOSURE:002', 'UTI - Unit Linked Insurance Plan'),
    ('EXPOSURE:017', 'UTI - Large Cap Fund'),
    ('EXPOSURE:042', 'UTI - Flexi Cap Fund.'),
    ('EXPOSURE:049', 'UTI Large & Mid Cap Fund'),
    ('EXPOSURE:055', "UTI Children's Hybrid Fund"),
    ('EXPOSURE:064', 'UTI Retirement Fund'),
    ('EXPOSURE:066', 'UTI Aggressive Hybrid Fund'),
    ('EXPOSURE:078', 'UTI - Money Market Fund'),
    ('EXPOSURE:101', 'UTI - MNC Fund'),
    ('EXPOSURE:103', 'UTI Medium to Long Term Fund'),
    ('EXPOSURE:118', 'UTI - Healthcare Fund'),
    ('EXPOSURE:125', 'UTI ELSS Tax Saver Fund'),
    ('EXPOSURE:128', 'UTI Nifty 50 Index Fund'),
    ('EXPOSURE:151', 'UTI - Master Equity Plan Unit Scheme'),
    ('EXPOSURE:153', 'UTI - Liquid Fund'),
    ('EXPOSURE:154', 'UTI Short Term Fund'),
    ('EXPOSURE:156', 'UTI - Overnight Fund'),
    ('EXPOSURE:157', "UTI Children's Equity Fund"),
    ('EXPOSURE:160', 'UTI - Mid Cap Fund'),
    ('EXPOSURE:161', 'UTI - Infrastructure Fund'),
    ('EXPOSURE:162', 'UTI - Transportation and Logistics Fund'),
    ('EXPOSURE:163', 'UTI - Banking and Financial Services Fund'),
    ('EXPOSURE:165', 'UTI Ultra Short to Short Term Fund'),
    ('EXPOSURE:171', 'UTI - Gilt Fund'),
    ('EXPOSURE:176', 'UTI Ultra Short Term Fund'),
    ('EXPOSURE:177', 'UTI Conservative Hybrid Fund'),
    ('EXPOSURE:190', 'UTI - Dividend Yield Fund'),
    ('EXPOSURE:193', 'UTI Value Fund'),
    ('EXPOSURE:209', 'UTI - Arbitrage Fund'),
    ('EXPOSURE:233', 'UTI - Gold Exchange Traded Fund'),
    ('EXPOSURE:251', 'UTI - India Consumer Fund'),
    ('EXPOSURE:253', 'UTI Annual Interval Fund - I'),
    ('EXPOSURE:322', 'UTI Multi Asset Allocation Fund'),
    ('EXPOSURE:340', 'UTI Dynamic Term Fund'),
    ('EXPOSURE:399', 'UTI - Credit Risk Fund.'),
    ('EXPOSURE:446', 'UTI Banking & PSU Debt Fund'),
    ('EXPOSURE:540', 'UTI Medium Term Fund'),
    ('EXPOSURE:561', 'UTI Nifty 50 ETF'),
    ('EXPOSURE:562', 'UTI BSE Sensex ETF'),
    ('EXPOSURE:656', 'UTI - Nifty Next 50 Exchange Traded Fund'),
    ('EXPOSURE:691', 'UTI - Nifty Next 50 Index Fund'),
    ('EXPOSURE:703', 'UTI - Corporate Bond Fund'),
    ('EXPOSURE:704', 'UTI - Equity Savings Fund'),
    ('EXPOSURE:713', 'UTI Floating Interest Rates Fund'),
    ('EXPOSURE:728', 'UTI - BSE Sensex Next 50 Exchange Traded Fund'),
    ('EXPOSURE:745', 'UTI Nifty Bank ETF'),
    ('EXPOSURE:747', 'UTI - Credit Risk Fund ( Segregated -06032020)'),
    ('EXPOSURE:748', 'UTI - Medium Term Fund ( Segregated - 06032020)'),
    ('EXPOSURE:751', 'UTI Small Cap Fund'),
    ('EXPOSURE:752', 'UTI Nifty 200 Momentum 30 Index Fund'),
    ('EXPOSURE:753', 'UTI Focused Fund (30 stocks)'),
    ('EXPOSURE:754', 'UTI BSE Sensex Index Fund'),
    ('EXPOSURE:755', 'UTI BSE Low Volatility Index Fund'),
    ('EXPOSURE:756', 'UTI Nifty Midcap 150 Quality 50 Index Fund'),
    ('EXPOSURE:757', 'UTI 10 year Constant Maturity Gilt Fund'),
    ('EXPOSURE:758', 'UTI Gold ETF Fund of Fund'),
    ('EXPOSURE:761', 'UTI CRISIL SDL Maturity April 2033 Index Fund'),
    ('EXPOSURE:762', 'UTI CRISIL SDL Maturity June 2027 Index Fund'),
    ('EXPOSURE:765', 'UTI Fixed Term Income Fund Series XXXVI - I (1574 Days)'),
    ('EXPOSURE:766', 'UTI NIFTY SDL Plus AAA PSU Bond Apr 2028- 75:25 Index Fund'),
    ('EXPOSURE:767', 'UTI Long Term Fund'),
    ('EXPOSURE:768', 'UTI Silver Exchange Traded Fund'),
    ('EXPOSURE:769', 'UTI Silver ETF Fund of Fund'),
    ('EXPOSURE:770', 'UTI Nifty 500 Value 50 Index Fund'),
    ('EXPOSURE:771', 'UTI Nifty50 Equal Weight Index Fund'),
    ('EXPOSURE:772', 'UTI BSE Housing Index Fund'),
    ('EXPOSURE:773', 'UTI Balanced Advantage Fund'),
    ('EXPOSURE:774', 'UTI Nifty Midcap 150 Exchange Traded Fund'),
    ('EXPOSURE:775', 'UTI Innovation Fund'),
    ('EXPOSURE:776', 'UTI Nifty IT ETF'),
    ('EXPOSURE:777', 'UTI Nifty 5 yr Benchmark G-Sec ETF'),
    ('EXPOSURE:778', 'UTI Nifty 10 yr Benchmark G-Sec ETF'),
    ('EXPOSURE:779', 'UTI Nifty 200 Quality 30 Index Fund'),
    ('EXPOSURE:780', 'UTI Nifty Private Bank Index Fund'),
    ('EXPOSURE:781', 'UTI Nifty Alpha Low-Volatility 30 Index Fund'),
    ('EXPOSURE:782', 'UTI Nifty Midcap 150 Index Fund'),
    ('EXPOSURE:783', 'UTI Quant Fund'),
    ('EXPOSURE:784', 'UTI Nifty Midsmallcap 400 Momentum Quality 100 Index Fund'),
    ('EXPOSURE:785', 'UTI Nifty India Manufacturing Index Fund'),
    ('EXPOSURE:786', 'UTI Income Plus Arbitrage Active Fund of Fund'),
    ('EXPOSURE:787', 'UTI Multi Cap Fund'),
    ('EXPOSURE:788', 'UTI Nifty500 Shariah Index Fund'),
    ('EXPOSURE:789', 'UTI Nifty 1D Rate Liquid ETF - Growth'),
    ('EXPOSURE:790', 'UTI Nifty 500 Exchange Traded Fund'),
    ('EXPOSURE:791', 'UTI Nifty 500 Index Fund'),
    ('EXPOSURE:792', 'UTI Balanced Hybrid Fund'),
    ('EXPOSURE:793', 'UTI BSE India Sector Leaders Exchange Traded Fund'),
    ('EXPOSURE:794', 'UTI BSE India Sector Leaders Index Fund'),
)

def test_run3b_uti_titles_and_realistic_family_coverage():
    import uuid
    from app.models.reference import Scheme
    from app.services.analytics.amfi_factsheet_client import build_families
    from app.services.analytics.portfolio_disclosure_matching import match_scheme_name
    from app.services.analytics.portfolio_disclosure_parsing import extract_zip_members, ParsedSheet
    data = dict(extract_zip_members((_FIXTURES / 'uti-consolidated_asof_2026-09-30.zip').read_bytes()))['Sebi Exposure as on 30 Sep 2026_FINAL.xlsx']
    sheets = parse_workbook(data)
    assert [(s.sheet_name, s.scheme_title) for s in sheets] == list(_UTI_CAPTURED_TITLES)
    families = build_families([Scheme(id=uuid.uuid4(), name=n+' - Direct - Growth', base_name=n,
                                     amc_name='UTI Mutual Fund') for n in _UTI_REALISTIC_FAMILY_NAMES])
    unmatched = [s.sheet_name for s in sheets if match_scheme_name(s.scheme_title, families) is None]
    assert len(sheets) == 88 and len(sheets)-len(unmatched) == 84
    assert unmatched == ['EXPOSURE:399', 'EXPOSURE:540', 'EXPOSURE:747', 'EXPOSURE:748']
    assert ParsedSheet('No title', [], None).scheme_title is None
def test_run4_edelweiss_real_index_names():
    from pathlib import Path
    from app.services.analytics.portfolio_disclosure_parsing import read_index_sheet
    data = (Path(__file__).parents[2] / 'fixtures/portfolio_disclosures/edelweiss_asof_2026-09-30.xlsx').read_bytes()
    assert read_index_sheet(data)['EEECRF'] == 'Edelweiss Flexi-Cap Fund'
@pytest.mark.parametrize('stem,name', [
    ('nasdaq-100-index-fund','NASDAQ'), ('overnight-fund','OVERNITE'),
    ('silver-etf-fof','SILFOF'), ('technology-fund','TECH'),
    ('us-bluechip-equity-fund','USBLUE'),
])
def test_run4b_icici_summary_blocks_not_positions(stem,name):
    from app.services.analytics.portfolio_disclosure_writer import declared_total_reconciles
    data=(_FIXTURES/f'icici-prudential-{stem}_asof_2026-09-30.xlsx').read_bytes()
    sheet=next(s for s in parse_workbook(data) if s.sheet_name==name)
    assert sheet.error is None
    total=sum((h.pct_to_nav for h in sheet.holdings),Decimal(0))
    assert abs(total-Decimal(100)) < Decimal('0.000001')
    assert declared_total_reconciles(sheet.holdings,sheet.declared_total)
    assert not any(h.instrument_name in {'Foreign Securities/Overseas ETFs','Equity shares','Units of Mutual Funds','Money Market Instruments','Reverse Repo'} for h in sheet.holdings)


@pytest.mark.parametrize('filename,title', [
    ('nippon-india_asof_2026-09-30.xls','Nippon India Growth Mid Cap Fund'),
    ('ppfas_asof_2026-09-30.xls','Parag Parikh Flexi Cap Fund'),
    ('helios-flexi-cap_asof_2026-09-30.xls','Helios Flexi Cap Fund'),
    ('samco-arbitrage_asof_2026-09-30.xlsx','SAMCO ARBITRAGE FUND'),
    ('zerodha-arbitrage_asof_2026-09-30.xlsx','ZERODHA ARBITRAGE FUND'),
    ('angel-one-nifty-50-etf_asof_2026-09-30.xlsx','Angel One Nifty 50 ETF'),
    ('old-bridge-arbitrage_asof_2026-09-30.xlsx','Old Bridge Arbitrage Fund'),
    ('capitalmind-arbitrage_asof_2026-09-30.xlsx','Capitalmind Arbitrage Fund'),
])
def test_run4b_real_title_candidates(filename,title):
    sheets=parse_workbook((_FIXTURES/filename).read_bytes())
    assert any(title.lower() in [t.lower() for t in s.title_candidates] for s in sheets)
    assert all(not re.fullmatch(r'.*Mutual Fund',t,re.I) for s in sheets for t in s.title_candidates)


def test_run4b_fixed_maturity_title_is_not_noise():
    sheet=next(s for s in parse_workbook((_FIXTURES/'nippon-india_asof_2026-09-30.xls').read_bytes()) if s.sheet_name=='G6')
    assert 'Nippon India Fixed Maturity Plan - XLI - Series 8' in sheet.title_candidates
def test_run4c_groww_title_code_prefix_removed():
    from app.services.analytics.portfolio_disclosure_parsing import _title_candidates
    assert _title_candidates([['IB01-Groww Large Cap Fund']]) == ('Groww Large Cap Fund',)


def test_run4c_dsp_former_name_description_cleaned():
    from app.services.analytics.portfolio_disclosure_parsing import _title_candidates
    assert _title_candidates([['DSP Liquid Fund (Ex DSP Liquidity Fund)']]) == ('DSP Liquid Fund',)
    assert _title_candidates([['DSP FMP Series - 270 - 1172 Days']]) == ('DSP FMP Series - 270 - 1172 Days',)


# Task 6: footer values are independent of holding-column units.
def _footer(rows):
    from app.services.analytics.portfolio_disclosure_parsing import read_debt_footer
    return read_debt_footer(rows)


def test_no_footer_returns_none():
    assert _footer([['Name of Instrument', 'Yield to Maturity (YTM)'], ['Bond', 7]]) is None


@pytest.mark.parametrize('value', ['NA (see note 1)', '-', 'N.A.', '6.42 (see note 1)'])
def test_footer_rejects_incomplete_numeric_cells(value):
    footer = _footer([['Portfolio YTM', value], ['Modified Duration', '1.9']])
    assert footer.portfolio_ytm is None
    assert footer.modified_duration == Decimal('1.9')


def test_footer_stops_at_the_next_metric_label():
    footer = _footer([['Portfolio YTM', '', 'Modified Duration', '1.9']])
    assert footer.portfolio_ytm is None
    assert footer.modified_duration == Decimal('1.9')


def test_footer_with_only_missing_value_keeps_unknown():
    footer = _footer([['Portfolio YTM', 'NA (see note 1)']])
    assert footer is not None and footer.portfolio_ytm is None


@pytest.mark.parametrize('filename,sheet_name,metric,expected', [
    ('mirae-asset-liquid_asof_2026-09-30.xlsx', 'MACMF', 'portfolio_ytm', Decimal('6.49')),
    ('mirae-asset-liquid_asof_2026-09-30.xlsx', 'MACMF', 'average_maturity', Decimal('62.2') / Decimal(365)),
    ('icici-prudential-overnight-fund_asof_2026-09-30.xlsx', 'OVERNITE', 'average_maturity', Decimal(0)),
    ('helios-overnight_asof_2026-09-30.xls', 'HOF', 'portfolio_ytm', Decimal('5.13')),
    ('helios-overnight_asof_2026-09-30.xls', 'HOF', 'average_maturity', Decimal(1) / Decimal(365)),
    ('pgim-india-liquid_asof_2026-09-30.xlsx', 'Liquid', 'portfolio_ytm', Decimal('6.19')),
    ('choice-overnight_asof_2026-09-30.xlsx', 'Sheet', 'portfolio_ytm', Decimal('5.06')),
    ('monarch-overnight-monthly_asof_2026-09-30.xls', 'MNOVNFD', 'portfolio_ytm', Decimal('5.25')),
])
def test_fixture_map_footer_answers(filename, sheet_name, metric, expected):
    sheets = parse_workbook((_FIXTURES / filename).read_bytes())
    footer = next(sheet.footer for sheet in sheets if sheet.sheet_name == sheet_name)
    assert getattr(footer, metric) == expected


def test_footer_read_for_canara_robeco_fixture():
    sheet = parse_workbook((_FIXTURES / 'canara-robeco-liquid_asof_2026-09-30.xlsx').read_bytes())[0]
    assert sheet.footer.portfolio_ytm == Decimal('6.42')
    assert sheet.footer.modified_duration == Decimal('0.1619')
    assert sheet.footer.macaulay_duration == Decimal('0.1722')
    assert sheet.footer.average_maturity == Decimal('0.1625')


def test_footer_read_for_unifi_fixture():
    # Map has no Unifi entry; these zero-year values are printed in rows 100/101.
    sheet = parse_workbook((_FIXTURES / 'unifi-liquid_asof_2026-09-30.xlsx').read_bytes())[0]
    assert sheet.footer.macaulay_duration == Decimal('0.00')
    assert sheet.footer.average_maturity == Decimal('0.00')


def test_footer_labels_case_and_spacing_insensitive():
    footer = _footer([['  mOdIfIeD   DuRaTiOn (years) ', None, '4.22'],
                      ['Potential Risk Class', 'B-III'], ['Scheme Riskometer', 'Low to Moderate']])
    assert footer.modified_duration == Decimal('4.22')
    assert footer.prc_cell == 'B-III'
    assert footer.riskometer == 'Low to Moderate'


@pytest.mark.parametrize('label,value', [('Macaulay Duration', '1 Day'),
    ('Residual Maturity (Average Maturity) (in Days)', '62.2')])
def test_days_converted_to_years_when_unit_is_days(label, value):
    footer = _footer([[label, value]])
    actual = footer.macaulay_duration if label.startswith('Macaulay') else footer.average_maturity
    assert actual == Decimal(value.split()[0]) / Decimal(365)


@pytest.mark.parametrize('value', ['4.22 Years', '9 Years', '0.00 years'])
def test_footer_value_with_unit_text(value):
    assert _footer([['Average Maturity', value]]).average_maturity == Decimal(value.split()[0])


def test_footer_label_and_value_in_one_cell():
    assert _footer([['(8) Annualised Portfolio YTM : 5.06%']]).portfolio_ytm == Decimal('5.06')


@pytest.mark.parametrize('house,code,expected', [('canara-robeco-liquid', 'LI', '6.42'),
    ('lic-consolidated-debt', 'LDBOND', '7.25')])
def test_footer_ytm_scale_independent_of_row_yield_scale(house, code, expected):
    sheets = parse_workbook((_FIXTURES / f'{house}_asof_2026-09-30.xlsx').read_bytes())
    assert next(s for s in sheets if s.sheet_name == code).footer.portfolio_ytm == Decimal(expected)


@pytest.mark.parametrize('house', ['sundaram-fixed-income', 'lic-consolidated-debt', 'bandhan-debt-funds'])
def test_footer_on_every_sheet_of_a_multi_sheet_file(house):
    data = (_FIXTURES / f'{house}_asof_2026-09-30.xlsx').read_bytes()
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        raw = {s.title: [list(r) for r in s.values] for s in wb}
    finally:
        wb.close()
    for sheet in parse_workbook(data):
        assert sheet.footer == _footer(raw[sheet.sheet_name])
    sheets = {s.sheet_name: s for s in parse_workbook(data)}
    if house == 'sundaram-fixed-income':
        assert sheets['SFRLTP'].footer.average_maturity == Decimal('2.7859511935755363')
        assert sheets['SFRSTP'].footer.portfolio_ytm == Decimal('7.589868706775871')
    elif house == 'lic-consolidated-debt':
        assert sheets['LDGETF'].footer.macaulay_duration == Decimal('6.95')
    else:
        assert all(s.footer is None for s in sheets.values())


# --- 9 Dec 2026 maturity / duration re-check against each house's real November (SBI: October) file ---------

@pytest.mark.parametrize('rows,metric,expected', [
    # SBI, every scheme sheet: the numbered sentence carries a "(Debt Schemes)" note before the value.
    ([['(G) The Average maturity period (Debt Schemes) :', '8.75 Years']], 'average_maturity', Decimal('8.75')),
    # PGIM: "(expressed in years)" note, value in the next cell (2.53).
    ([['6. Average Maturity period of the Portfolio (expressed in years)', '2.53']], 'average_maturity', Decimal('2.53')),
    # The Wealth Company: spaced unit notes and a fraction YTM after a plan note.
    ([['Macaulay Duration ( Years )', 0.10392289542487657]], 'macaulay_duration', Decimal('0.10392289542487657')),
    ([['Residual Maturity ( Years )', 0.10406714721737541]], 'average_maturity', Decimal('0.10406714721737541')),
    ([['Annualised Portfolio YTM* : (Regular & Direct Plan)', 0.0723]], 'portfolio_ytm', Decimal('7.23')),
    # A days note in the label still converts.
    ([['Average Maturity ( in days )', '73']], 'average_maturity', Decimal('73') / Decimal(365)),
])
def test_footer_labels_with_wordy_notes_in_brackets(rows, metric, expected):
    assert getattr(_footer(rows), metric) == expected


def test_footer_prose_with_a_bracket_note_still_sets_nothing():
    footer = _footer([['(7) The average maturity (debt portion) is computed on a weighted basis.']])
    assert footer is None or footer.average_maturity is None


def _twc_like_sheet(maturity_cells):
    header = ['ISIN', 'Name of Instrument', 'Rating/Industry', 'Quantity', 'Market Value (In Rs. lakh)',
              '% To Net Assets', 'Maturity Date', 'Put/Call Option', 'Yield']
    rows = [['Monthly Portfolio Statement for the period ended 30 November 2026'], header, ['DEBT INSTRUMENTS'],
            ['(d) Government Securities / SDL']]
    names = ['7.20% Tamil Nadu SDL', '7.15% Karnataka SDL', 'Example Finance Ltd CP']
    for name, cell in zip(names, maturity_cells):
        rows.append(['IN0000000001', name, 'SOVEREIGN', 100, 50, 0.5, cell, None, '5.89%'])
    rows.append(['Grand Total', None, None, None, 150, 1.5])
    return rows


def test_maturity_date_column_is_read_per_holding():
    from datetime import datetime
    data = _xlsx_bytes({'WCLQ': _twc_like_sheet([datetime(2027, 1, 25), '11-JAN-2027', 'NA'])})
    holdings = parse_workbook(data)[0].holdings
    assert [h.maturity_date for h in holdings] == [date(2027, 1, 25), date(2027, 1, 11), None]


def test_maturity_date_column_wins_over_a_date_in_the_name():
    from datetime import datetime
    rows = _twc_like_sheet([datetime(2027, 1, 25)])
    rows[4][1] = '7.20% Tamil Nadu SDL - 25-Jan-2030'
    assert parse_workbook(_xlsx_bytes({'WCLQ': rows}))[0].holdings[0].maturity_date == date(2027, 1, 25)


@pytest.mark.parametrize('header', ['Yield to Maturity', 'Maturity/Next Interest Fixing', 'Residual Maturity (Years)'])
def test_other_maturity_words_are_not_a_maturity_date_column(header):
    from app.services.analytics.portfolio_disclosure_parsing import find_header_row
    _, columns = find_header_row([['Name of Instrument', 'ISIN', 'Market Value (Rs. lakh)', '% to NAV', header]])
    assert 'maturity_date' not in columns


def test_uti_average_maturity_after_the_scheme_total_is_read_but_annexure_is_not_a_holding():
    # UTI's consolidated sheet prints "(f)Average Portfolio maturity (years):6.5328" after each
    # scheme's TOTAL line and its defaulted-securities annexure (November 2026 file).
    rows = []
    for code, maturity in (("001", "6.5328"), ("002", "0.0027")):
        rows += [[f"SCHEME CODE{code}STARTS"], [f"SCHEME: Fund {code}"], _HOLDING_ROWS[0],
                 ["Debt Instruments"], ["Bond", "INE040A07034", "CRISIL AAA", 1, 1, 100],
                 [f"TOTAL : Fund {code}", "", "", "", 1, ""],
                 ["Defaulted Annexure", "INE040A01034", "Banks", 1, 1, 500],
                 [f"(f)Average Portfolio maturity (years):{maturity}"],
                 [f"SCHEME CODE{code}ENDS"]]
    sheets = parse_workbook(_xlsx_bytes({"EXPOSURE": rows}))
    assert [len(s.holdings) for s in sheets] == [1, 1]
    assert [s.footer.average_maturity for s in sheets] == [Decimal("6.5328"), Decimal("0.0027")]


@pytest.mark.parametrize("text,expected", [
    ("Portfolio as on : 30th November, 2026", date(2026, 11, 30)),
    ("as on 30 November, 2026", date(2026, 11, 30)),
    ("NAV as on 01-Dec-2026", None),
])
def test_as_on_with_a_comma_and_never_a_nav_date(text, expected):
    from app.services.analytics.portfolio_disclosure_parsing import read_as_on
    assert read_as_on([[text]]) == expected


@pytest.mark.parametrize("margin,receivable,total", [(30.13, 1022.87, 1053.0), (0, -13.91, -13.91),
                                                     (16.63, -21.27, -4.64)])
def test_net_receivables_total_row_after_margin_is_not_counted_twice(margin, receivable, total):
    # Mahindra Manulife (Nov 2026) prints margin, then net receivables, then a row with the same label
    # carrying their total. The total was read as a third holding (MMF04: 102.1% against 100).
    rows = [_HOLDING_ROWS[0], ["Debt Instruments"],
            ["Bond", "INE040A07034", "CRISIL AAA", 1, 10000 - total, (10000 - total) / 100],
            ["Margin placed with CCIL & ARCL", None, None, None, margin, margin / 100],
            ["Net Receivables / (Payables)", None, None, None, receivable, receivable / 100],
            ["Net Receivables / (Payables)", None, None, None, total, total / 100],
            ["GRAND TOTAL", None, None, None, 10000, 100]]
    sheet = parse_workbook(_xlsx_bytes({"MMF04": rows}))[0]
    assert [h.instrument_name for h in sheet.holdings][1:] == [
        "Margin placed with CCIL & ARCL", "Net Receivables / (Payables)"]
    assert abs(sum(h.pct_to_nav for h in sheet.holdings) - 100) < Decimal("0.001")


def test_two_net_receivables_rows_that_are_not_a_total_both_stay():
    rows = [_HOLDING_ROWS[0], ["Debt Instruments"], ["Bond", "INE040A07034", "CRISIL AAA", 1, 9400, 94],
            ["Margin placed with CCIL & ARCL", None, None, None, 100, 1],
            ["Net Receivables / (Payables)", None, None, None, 200, 2],
            ["Net Receivables / (Payables)", None, None, None, 300.5, 3.005],
            ["GRAND TOTAL", None, None, None, 10000, 100]]
    sheet = parse_workbook(_xlsx_bytes({"MMF04": rows}))[0]
    assert len(sheet.holdings) == 4
    assert sum(h.pct_to_nav for h in sheet.holdings) == Decimal("100.005")


@pytest.mark.parametrize("net_current,kept", [(-20.0523, False), (-20.0, True)])
def test_net_current_assets_total_of_the_rows_above_is_not_counted_twice(net_current, kept):
    # Bandhan Multi-Factor (30 Nov 2026) read 96.64 against 100: the last row totals the three above it.
    parts = [("Cash Margin - CCIL", 0.2148), ("Cash Margin - Derivatives", 1.0), ("Cash / Bank Balance", 0.1615),
             ("Net Receivables/Payables", -21.2138)]
    held = 10000 - sum(v for _, v in parts) - net_current * kept
    rows = [_HOLDING_ROWS[0], ["Debt Instruments"], ["Bond", "INE040A07034", "CRISIL AAA", 1, held, held / 100],
            *[[name, None, None, None, value, value / 100] for name, value in parts],
            ["Net Current Assets", None, None, None, net_current, net_current / 100],
            ["GRAND TOTAL", None, None, None, 10000, 100]]
    sheet = parse_workbook(_xlsx_bytes({"IDF314": rows}))[0]
    assert ("Net Current Assets" in [h.instrument_name for h in sheet.holdings]) is kept
