"""Parse public SEBI portfolio workbooks by actual format and header positions.

Weights are percentage points; money is bare INR. Index-name translation and
network discovery belong to later tasks. Original source rows are never mutated.
"""
from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

import openpyxl
import xlrd

from app.models.enums import AssetType
from app.services.analytics.debt_instruments import instrument_kind, parse_maturity
from app.services.analytics.debt_ratings import RatingBucket, normalise_rating

_XLS_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
_XLSX_MAGIC = b"PK\x03\x04"
SUM_CHECK_MIN = Decimal("90")
SUM_CHECK_MAX = Decimal("101")
# Unit detection is independent of the writer's plausibility/reconciliation gates.
FRACTION_SUM_TOLERANCE = Decimal("0.20")
_ISIN = re.compile(r"^(?:IN[A-Z0-9]{10}|IDIA[0-9]{8})$")
_HEADER_PATTERNS = {
    "instrument_name": re.compile(r"name of (the )?instrument|instrument name|company/issuer/instrument", re.I),
    "isin": re.compile(r"\bisin\b", re.I),
    "sector_raw": re.compile(r"industry|sector|rating", re.I),
    "rating": re.compile(r"^rating\s*[$#*^~]*$", re.I),
    "ytm": re.compile(r"^(?!.*\b(?:call|ytc)\b)(?:ytm\b|%?\s*yield\b)", re.I),
    "quantity": re.compile(r"\bquantity\b", re.I),
    "market_value": re.compile(r"(?:market|mkt)[ /-]*(?:fair[ /-]*)?val(?:ue)?", re.I),
    # HSBC (Nov 2026) spells the symbol out: "Percentage to Net Assets".
    "pct_to_nav": re.compile(r"(?:%|\bpercent(?:age)?)\s*(?:to|of)?\s*(?:net\s*)?(?:asset|nav|aum)", re.I),
    # A per-holding date column (DSP and The Wealth Company, Nov 2026). Anchored, so "Yield to
    # Maturity", "Residual Maturity (Years)" and swap tables' "Maturity/Next Interest Fixing" stay out.
    "maturity_date": re.compile(r"^(?:maturity\s*date|date\s+of\s+maturity|maturity)\s*[*#@^~]*$", re.I),
}
_REQUIRED_FIELDS = ("instrument_name", "market_value", "pct_to_nav")
_SECTION_PATTERNS = [
    (AssetType.DERIVATIVE, re.compile(r"^(?:irs\b|derivatives?|(?:index / stock |stock |commodity )?(?:futures?|options?)|interest rate swaps?|exchange traded commodity derivatives)", re.I)),
    (AssetType.EQUITY_INTERNATIONAL, re.compile(r"foreign securities|overseas securit|international mutual fund|equity.*foreign", re.I)),
    (AssetType.EQUITY_DOMESTIC, re.compile(r"^arbitrage$|^equity(?: &| and| shares| instruments|$)", re.I)),
    (AssetType.DERIVATIVE, re.compile(r"^listed on commodities exchange", re.I)),
    (AssetType.OTHER, re.compile(r"^commodities(?: & commodities related)?$", re.I)),
    (AssetType.GOLD_SILVER, re.compile(r"^physical commodities$", re.I)),
    (AssetType.REIT_INVIT, re.compile(r"^(?:reits?|invits?|real estate investment trust|infrastructure investment trust|units.*(?:reit|invit|infrastructure investment trust))", re.I)),
    (AssetType.GOLD_SILVER, re.compile(r"^(?:gold|silver)(?:\s*/\s*(?:gold|silver))?(?: related| bullion|$)", re.I)),
    (AssetType.DEBT, re.compile(r"^(?:compulsory convertible debentures?|debt instruments?|corporate debt(?! market)|government securities|govt securities|central government securities|state government securities|government bonds|g-sec|bonds? & ncd|non convertible debentures?|securiti[sz]ed debt)", re.I)),
    (AssetType.CASH_EQUIVALENT, re.compile(r"^(?:money market|cash|net current (?:assets|liabilities)|nca-net current assets|net receiv|other current assets|other receiv|call, cash|treps|tri[ -]?party|reverse ?repo|cblo|repo$|short term deposits|margin money|margin on derivatives)", re.I)),
    (AssetType.OTHER, re.compile(r"^(?:others?$|units of mutual fund|mutual funds?(?: units?)?$|exchange traded funds?$|alternative investment fund|investment in mutual fund|corporate debt market development fund)", re.I)),
]
_SECTION_ONLY = re.compile(r"^(?:equity(?: &| and).*(?:related|instruments?)|debt instruments?|money market instruments?|others?|derivatives?|index / stock futures|index / stock options|mutual fund units?|exchange traded funds?|reits?/invits? instruments|listed\s*/\s*awaiting listing on stock exchanges?|government securities|non-convertible debentures\s*/\s*bonds|securiti[sz]ed debt instruments?|certificate of deposits?|commercial papers?|treasury bills?|units of an alternative investment fund(?: \(aif\))?)\s*(?:\(.*\))?$", re.I)
_TERMINAL = re.compile(r"^(?:grand[\s_]+total|total net assets|net assets)\b", re.I)
_SUBTOTAL = re.compile(r"^(?:sub\s*total|total(?:\b|:)|gross total)|\btotal$", re.I)
_NON_HOLDINGS = {"index", "scheme", "common notes", "xdo_metadata", "annexure", "f & o disclosure", "derivative"}
_AGGREGATE_CATEGORY = re.compile(
    r"^(?:units of mutual fund|units of real estate investment trusts?|units of infrastructure investment trusts?|compulsory convertible debentures?)\s*(?:\(.*\))?$", re.I,
)
_ICICI_AGGREGATE_CATEGORY = re.compile(r'^(?:units of mutual funds?|equity shares|foreign securities/overseas ETFs|reverse repo)$', re.I)


class _SheetRows(list):
    # Cell formatting is a source unit cue for >100% gross FoF/ETF positions.
    percent_weight_format = False
    # Rows after a code-delimited scheme's TOTAL line (UTI): never holdings, but UTI prints its
    # "(f)Average Portfolio maturity (years):..." there, so the footer reader still sees them.
    trailer = ()


def _uses_percent_format(number_format):
    visible = re.sub(r'"[^\"]*"|\[[^\]]*\]', "", number_format)
    return re.search(r"(?<!\\)%", visible) is not None


def _text(cell):
    return re.sub(r"\s+", " ", str("" if cell is None else cell)).strip()


def sniff_workbook_format(data: bytes) -> str:
    if data.startswith(_XLS_MAGIC):
        return "xls"
    if data.startswith(_XLSX_MAGIC):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if "[Content_Types].xml" in archive.namelist() and "xl/workbook.xml" in archive.namelist():
                return "xlsx"
        raise ValueError("ZIP archive is not an OOXML workbook")
    raise ValueError(f"not a recognized workbook: first bytes {data[:8]!r}")


def market_value_multiplier(header_text: str) -> Decimal:
    lowered = header_text.lower()
    for pattern, multiplier in [(r"\bcrores?\b", "10000000"), (r"\b(?:lakhs?|lacs?)\b", "100000")]:
        if re.search(pattern, lowered):
            return Decimal(multiplier)
    for inner in re.findall(r"\(([^)]*)\)", lowered):
        remainder = re.sub(r"\b(?:rounded|rupees|inr|rs)\b|₹|[., ]", "", inner)
        if remainder:
            raise ValueError(f"unrecognized market-value unit: {header_text!r}")
    # Also reject explicit unknown non-parenthetical scales.
    if re.search(r"\bin\s+\S", lowered):
        raise ValueError(f"unrecognized market-value unit: {header_text!r}")
    return Decimal("1")


def find_header_row(rows: list[list], max_scan: int = 40) -> tuple[int, dict[str, int]] | None:
    for index, row in enumerate(rows[:max_scan]):
        columns = {}
        for col, cell in enumerate(row):
            for field, pattern in _HEADER_PATTERNS.items():
                if field not in columns and pattern.search(_text(cell)):
                    columns[field] = col
        if all(field in columns for field in _REQUIRED_FIELDS):
            return index, columns
    return None


def read_as_on(rows: list[list]) -> date | None:
    header = find_header_row(rows)
    limit = min(15, header[0]) if header else 15
    phrase = re.compile(r'\b(?:as\s*on|as\s+at|as\s+of|period\s+ended|month\s+ended)\b\s*(?:date\b)?\s*[:\-]?\s*', re.I)
    date_text = re.compile(r'^(?:[A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?\s*,?\s+\d{4}|[A-Za-z]+\s+\d{1,2},\d{4}|\d{1,2}(?:st|nd|rd|th)?[\s./-]+(?:[A-Za-z]+|\d{1,2})[\s,./-]+\d{4})(?!\d)', re.I)
    for row in rows[:limit]:
        for col, cell in enumerate(row):
            for match in phrase.finditer(_text(cell)):
                if re.search(r'\bNAV\b[^:]*$', _text(cell)[:match.start()], re.I):
                    continue  # a price date, often the first of the next month
                value = _text(cell)[match.end():].strip()
                if not value:
                    value = next((c for c in row[col + 1:] if _text(c)), None)
                if isinstance(value, (date, int, float)) and not isinstance(value, bool):
                    parsed = _maturity_cell([value], {'maturity_date': 0})
                else:
                    token = date_text.match(_text(value))
                    parsed = None
                    if token:
                        text = re.sub(r'(\d)(?:st|nd|rd|th)\b', r'\1', token[0], flags=re.I)
                        text = re.sub(r'[\s,./-]+', ' ', text).strip()
                        for fmt in ('%B %d %Y', '%b %d %Y', '%d %B %Y', '%d %b %Y', '%d %m %Y'):
                            try:
                                parsed = datetime.strptime(text, fmt).date()
                                break
                            except ValueError:
                                continue
                if parsed is not None:
                    return parsed
    return None


def _to_decimal(cell):
    if cell is None or isinstance(cell, bool):
        return None
    text = str(cell).replace(",", "").replace("%", "").replace("$", "").strip().rstrip("#* ")
    try:
        value = Decimal(text)
        return value if value.is_finite() else None
    except InvalidOperation:
        return None


def _cell(row, columns, field):
    col = columns.get(field)
    return _text(row[col]) or None if col is not None and col < len(row) else None


_DATE_CELL = re.compile(r"(\d{4})-(\d{2})-(\d{2})(?:[ T]00:00:00)?|(\d{1,2})[-./](\d{1,2})[-./](\d{4})")
_EXCEL_SERIAL_MIN, _EXCEL_SERIAL_MAX = 36526, 65745  # 1 Jan 2000 .. 31 Dec 2079


def _maturity_cell(row, columns) -> date | None:
    """The file's own per-holding maturity date, when it prints a date column.

    Only an unambiguous date counts: a real date cell, an xls date serial, ISO text, day-first
    numeric text (Indian files) or the name reader's "11-JAN-2027" forms. "NA", "Perpetual" or
    anything else stays unknown (None) rather than guessed."""
    col = columns.get("maturity_date")
    if col is None or col >= len(row):
        return None
    cell = row[col]
    if isinstance(cell, datetime):
        return cell.date()
    if isinstance(cell, date):
        return cell
    if isinstance(cell, (int, float)) and not isinstance(cell, bool):
        # xlrd returns xls dates as Excel serials (1900 system).
        if _EXCEL_SERIAL_MIN <= cell <= _EXCEL_SERIAL_MAX and float(cell).is_integer():
            return date(1899, 12, 30) + timedelta(days=int(cell))
        return None
    text = _text(cell)
    match = _DATE_CELL.fullmatch(text)
    try:
        if match and match.group(1):
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        if match:
            return date(int(match.group(6)), int(match.group(5)), int(match.group(4)))
    except ValueError:
        return None
    parsed = parse_maturity(text)
    return parsed if parsed is not None and re.fullmatch(r"[\w/ -]+", text) else None


def _label(name):
    return re.sub(r"^(?:\([a-z0-9iv]+\)|[a-ziv]+\))\s*", "", name, flags=re.I).strip()


def _section_asset_type(name, current):
    for asset_type, pattern in _SECTION_PATTERNS:
        if pattern.search(_label(name)):
            return asset_type
    return current


@dataclass(frozen=True)
class ParsedHolding:
    instrument_name: str
    isin: str | None
    sector_raw: str | None
    asset_type: AssetType
    quantity: Decimal | None
    market_value: Decimal
    pct_to_nav: Decimal
    rating_raw: str | None = None
    rating_bucket: RatingBucket | None = None
    ytm: Decimal | None = None
    maturity_date: date | None = None
    instrument_kind: str | None = None


@dataclass(frozen=True)
class DebtFooter:
    portfolio_ytm: Decimal | None = None
    modified_duration: Decimal | None = None
    macaulay_duration: Decimal | None = None
    average_maturity: Decimal | None = None
    prc_cell: str | None = None
    riskometer: str | None = None


_THOUSANDS = re.compile(r'(?<=\d),(?=\d{2,3}\b)')  # Indian (1,00,000) and western (1,032) grouping


def read_debt_footer(rows: list[list]) -> DebtFooter | None:
    """Read labelled fund metrics, retaining unknowns and converting days to years."""
    header = find_header_row(rows)
    if header is not None:
        index, columns = header
        positions = _parse_unscaled_rows(rows[index + 1:], columns, Decimal(1))
        if positions:
            last = positions[-1].instrument_name
            index = next(i for i in range(index + 1, len(rows))
                         if _row_label(rows[i], columns) == last)
        rows = rows[index + 1:]
    fields = {}
    labels = (
        ('portfolio_ytm', r'^(?:annualised |annualized )?(?:portfolio ytm|yield to maturity|ytm)\b'),
        ('modified_duration', r'^modified duration\b'),
        ('macaulay_duration', r'^macaulay duration\b'),
        ('average_maturity', r'^(?:average (?:portfolio )?maturity|residual maturity(?: / average maturity period for debt portion of the portfolio)?|residual \(average\) maturity)\b'),
        ('prc_cell', r'^(?:potential risk class|prc)\b'),
        ('riskometer', r'^(?:scheme )?risk[ -]?(?:o[ -]?)?meter\b'),
    )
    for row in rows:
        for col, cell in enumerate(row):
            text = _text(cell)
            label = re.sub(r'^\s*(?:\([a-z0-9iv]+\)|[a-z0-9iv]+[.)])\s*', '', text, flags=re.I)
            # Baroda BNP Paribas writes its metrics as numbered sentences:
            # "(11) The Average Maturity period of the portfolio has been 32 days."
            sentence = re.match(r'^the\s+', label, re.I) is not None
            label = re.sub(r'^the\s+', '', label, flags=re.I)
            for field, pattern in labels:
                match = re.match(pattern, label, re.I)
                if not match or field in fields:
                    continue
                # A value may follow the label itself or sit past merged blank cells.
                tail = label[match.end():]
                # Any bracketed note without digits is a note, not the value: "(in years)", "( Years )",
                # SBI's "(Debt Schemes)", PGIM's "(expressed in years)", TWC's "(Regular & Direct Plan)".
                # The label keeps the original text, so a "(in days)" note still converts below.
                tail = re.sub(r'\([^()\d]*\)', '', tail)
                # "@@" is DSP's footnote marker ("Macaulay Duration@@"), like "*" or "#" elsewhere.
                tail = re.sub(r'^\s*(?:period\s*)?(?:of the portfolio\s*)?(?:has been|is|was)?\s*(?:years?|days?|yrs?)?\b',
                              '', tail.strip(' :*#~%@'), flags=re.I).strip(' :*#~%@').rstrip('.')
                tail = _THOUSANDS.sub('', tail)  # "1,032 days" is 1032 days
                value_form = r'[+-]?\d+(?:\.\d+)?\s*(?:%|days?|years?|yrs?)?'
                if sentence and tail.strip() and not re.fullmatch(value_form, tail.strip(), re.I):
                    continue  # prose that merely mentions a metric ("The average maturity is computed ...")
                candidates = [tail]
                for following in row[col + 1:]:
                    following = _THOUSANDS.sub('', _text(following))
                    next_label = re.sub(r'^\s*(?:\([a-z0-9iv]+\)|[a-z0-9iv]+[.)])\s*', '', following, flags=re.I)
                    if any(re.match(pattern, next_label, re.I) for _, pattern in labels):
                        break
                    if following:
                        candidates.append(following)
                if sentence and not tail.strip():
                    # "The YTM" | "7.1%": the value sits in the next cell. Only a plain value there counts, so
                    # prose after a "The ..." label neither sets nor blocks the metric.
                    first = next((c.strip() for c in candidates if c.strip()), '')
                    if not re.fullmatch(value_form, first.strip(' :*#~').rstrip('.'), re.I):
                        continue
                if field in {'prc_cell', 'riskometer'}:
                    pattern = (r'\b[ABC]\s*-\s*I{1,3}\b' if field == 'prc_cell' else
                               r'\b(?:Very High|Low to Moderate|Moderately High|Moderate|High|Low)\b')
                    for candidate in candidates:
                        found = re.fullmatch(r'[: *#~]*(' + pattern + r')[: *#~]*', candidate, re.I)
                        if found:
                            fields[field] = found.group(1)
                            break
                    continue
                for candidate in candidates:
                    candidate = candidate.strip()
                    if not candidate:
                        continue
                    fields[field] = None
                    found = re.fullmatch(r'([+-]?\d+(?:\.\d+)?)\s*(%|days?|years?|yrs?)?', candidate, re.I)
                    if not found:
                        break
                    value = Decimal(found.group(1))
                    if field == 'portfolio_ytm':
                        if value < 1:
                            value *= Decimal(100)
                    elif re.search(r'\bdays?\b', candidate + ' ' + label, re.I):
                        value /= Decimal(365)
                    fields[field] = value
                    break
    return DebtFooter(**fields) if fields else None


@dataclass(frozen=True)
class ParsedSheet:
    sheet_name: str
    holdings: list[ParsedHolding]
    error: str | None
    declared_total: Decimal | None = None
    scheme_title: str | None = None
    title_candidates: tuple[str, ...] = ()
    footer: DebtFooter | None = None
    as_on: date | None = None


def _title_candidates(rows):
    candidates = []
    for row in rows:
        for cell in row:
            text = _text(cell)
            text = re.sub(r'^[A-Z]{1,4}\d{1,3}\s*[-–]\s*', '', text)
            text = re.sub(r'^SCHEME\s*(?:NAME)?\s*:\s*', '', text, flags=re.I)
            # Kotak titles each sheet "Portfolio of Kotak Silver ETF as on 30-Nov-2026" (Nov 2026):
            # the workbook's own full name, needed to tell the ETF from "Silver ETF Fund of Fund".
            statement = (re.match(r'^MONTHLY PORTFOLIO STATEMENT OF\s+(.+?)\s+(?:AS ON|FOR)\b', text, re.I)
                         or re.match(r'^PORTFOLIO OF\s+(.+?)\s+AS ON\b', text, re.I))
            if statement:
                text = statement.group(1)
            text = re.split(r'\s*(?:\(|[-–]\s*)?\bAn?\s+open[- ]ended\b', text, maxsplit=1, flags=re.I)[0].strip(' -–(')
            cut = re.split(r'\s*\(\s*(?:formerly|erstwhile|erst\b|an?\b|ex\b\s*:?)', text, maxsplit=1, flags=re.I)[0].strip()
            # "(Ex Japan)" is part of a name, not a former name: "HSBC Asia Pacific (Ex Japan) Dividend
            # Yield Fund" (Nov 2026) would be cut to "HSBC Asia Pacific". Keep the cut only when what
            # is left still reads as a scheme name.
            text = cut if re.search(r'\b(?:fund|ETF|FOF|FMP|plan|scheme)\b', cut, re.I) else text
            text = re.split(r'\s+\b(?:AS ON|FOR THE (?:MONTH|PERIOD)|PORTFOLIO AS)\b', text, maxsplit=1, flags=re.I)[0].strip()
            if (not text or not re.search(r'[A-Za-z]', text)
                    or re.search(r'\bmutual fund\b', text, re.I)
                    or re.match(r'^(?:monthly|portfolio|scheme name|market value|name of)', text, re.I)
                    or not re.search(r'\b(?:fund|ETF|FOF|FMP|plan|scheme)\b', text, re.I)):
                continue
            if text not in candidates:
                candidates.append(text)
    return tuple(candidates)


def read_index_sheet(data: bytes) -> dict[str, str]:
    """Read explicit scheme tables, irrespective of the worksheet's name.

    Prefer codes which actually name a worksheet (SBI has both numeric codes and
    short codes). Conflicting names for one code are deliberately left unmapped.
    """
    fmt = sniff_workbook_format(data)
    wb = (openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
          if fmt == 'xlsx' else xlrd.open_workbook(file_contents=data))
    sheet_names = set(wb.sheetnames if fmt == 'xlsx' else wb.sheet_names())
    result, conflicts = {}, set()
    code_headers = {'schemecode', 'schemeshortcode', 'shortname', 'acronym', 'scheme', 'code', 'abbreviations', 'fundid'}
    try:
        for ws in (wb if fmt == 'xlsx' else wb.sheets()):
            rows = (list(ws.iter_rows(max_row=40, values_only=True)) if fmt == 'xlsx'
                    else [ws.row_values(i) for i in range(min(40, ws.nrows))])
            for index, row in enumerate(rows):
                labels = [re.sub(r'[^a-z0-9]', '', _text(c).lower()) for c in row]
                name_col = next((i for i, label in enumerate(labels) if label in {'schemename', 'schemenames', 'schemefullname', 'funddesc'}), None)
                code_cols = [i for i, label in enumerate(labels) if label in code_headers]
                if name_col is None or not code_cols:
                    continue
                data_rows = (ws.iter_rows(min_row=index + 2, values_only=True) if fmt == 'xlsx'
                             else (ws.row_values(i) for i in range(index + 1, ws.nrows)))
                for item in data_rows:
                    codes = [_text(item[i]) for i in code_cols if i < len(item) and _text(item[i])]
                    code = next((c for c in codes if c in sheet_names), codes[-1] if codes else None)
                    if not code or name_col >= len(item) or not _text(item[name_col]):
                        continue
                    name = str(item[name_col]).splitlines()[0].strip()
                    name = re.sub(r'\s*\((?:an?\s+)?open[- ]ended.*$', '', name, flags=re.I).strip()
                    if not name or code in conflicts:
                        continue
                    if code in result and result[code] != name:
                        result.pop(code)
                        conflicts.add(code)
                    else:
                        result[code] = name
                break
    finally:
        wb.close() if fmt == 'xlsx' else wb.release_resources()
    return result


def _row_label(row, columns):
    name = _cell(row, columns, "instrument_name")
    if name:
        return name
    # Merged headers can span several cells; total labels may sit in the rating cell.
    for cell in row[:columns["market_value"]]:
        text = _text(cell)
        if text and _to_decimal(cell) is None and not _ISIN.fullmatch(text):
            return text
    return None


def _declared_total(rows, columns):
    for row in rows:
        label = _row_label(row, columns) or ""
        if _TERMINAL.search(label):
            total = _to_decimal(_cell(row, columns, "pct_to_nav"))
            if total is None:
                raise ValueError(f"invalid declared total: {label!r}")
            return total
    return None


def _weight_decimal(cell):
    # These are the source's rounded-zero conventions, including nonzero values.
    return Decimal(0) if _text(cell) in {"^", "$", "*"} else _to_decimal(cell)


_CONTRACT = re.compile(
    r"\b(?:future|futures|option|options)\b|\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)[ /-]*(?:20)?\d{2}\b",
    re.I,
)


def _repeats_as_total(name, market_value, holdings, value_multiplier):
    """Mahindra Manulife (Nov 2026) prints "Margin placed with CCIL", then "Net Receivables /
    (Payables)", then a second row with that same label holding the total of the two. Only that exact
    shape counts, and the amounts must add up (to 0.02 in the file's own unit)."""
    if len(holdings) >= 2 and re.match(r"net\s+current\s+assets", name, re.I):
        # Bandhan (Nov 2026): "Net Current Assets" totals the margin, bank and receivables rows above it.
        total, seen_receivable = Decimal("0"), False
        for count, row in enumerate(reversed(holdings), 1):
            if row.isin is not None or row.quantity is not None:
                break
            total += row.market_value
            seen_receivable |= bool(re.match(r"net\s+receiv", row.instrument_name, re.I))
            if count >= 2 and seen_receivable and abs(market_value - total) <= Decimal("0.02") * value_multiplier:
                return True
    if len(holdings) < 2 or not re.match(r"net\s+(?:receiv|current)", name, re.I):
        return False
    margin, detail = holdings[-2], holdings[-1]
    return (detail.instrument_name == name and detail.isin is None and detail.quantity is None
            and margin.instrument_name.lower().startswith("margin")
            and abs(market_value - margin.market_value - detail.market_value) <= Decimal("0.02") * value_multiplier)


def _parse_unscaled_rows(rows: list[list], columns: dict[str, int], value_multiplier: Decimal, *, icici_summary_blocks=False) -> list[ParsedHolding]:
    current = AssetType.OTHER
    section = None
    holdings = []
    for row_index, row in enumerate(rows):
        name = _row_label(row, columns)
        if not name:
            continue
        if _TERMINAL.search(name):
            break
        if _SUBTOTAL.search(name):
            continue
        market = _to_decimal(_cell(row, columns, "market_value"))
        pct = _weight_decimal(_cell(row, columns, "pct_to_nav"))
        isin = next((_text(c) for c in row if _ISIN.fullmatch(_text(c))), None)
        quantity = _to_decimal(_cell(row, columns, "quantity"))
        numeric_position = market is not None and pct is not None
        if re.match(r"^notes?\s*[:(]?$", name, re.I) and not isin and not numeric_position:
            break
        category = (_SECTION_ONLY.fullmatch(_label(name)) or _AGGREGATE_CATEGORY.fullmatch(_label(name))
                    or (icici_summary_blocks and _ICICI_AGGREGATE_CATEGORY.fullmatch(_label(name))))
        # Explicit numeric aggregate summaries precede detailed positions in ICICI/Jio.
        # An ISIN-bearing position (even one named Government Securities) never enters here.
        aggregate = category and not isin and quantity is None and numeric_position and any(
            (any(_ISIN.fullmatch(_text(c)) for c in following)
             or (icici_summary_blocks and (_to_decimal(_cell(following, columns, 'quantity')) is not None
                 or (_label(name).lower() == 'reverse repo' and re.match(r'^REVERSE REPO\s*\(', _row_label(following, columns) or '', re.I))))) or (
                not _TERMINAL.search(_row_label(following, columns) or "")
                and not _SUBTOTAL.search(_row_label(following, columns) or "")
                and _to_decimal(_cell(following, columns, "market_value")) == market
                and _weight_decimal(_cell(following, columns, "pct_to_nav")) == pct
            )
            for following in (rows[row_index + 1:] if icici_summary_blocks else rows[row_index + 1:row_index + 6])
            if not _TERMINAL.search(_row_label(following, columns) or '')
        )
        if aggregate:
            current = _section_asset_type(name, current)
            if not re.match(r'^listed\s*/', _label(name), re.I):
                section = name
            continue
        if category and not isin and not numeric_position:
            current = _section_asset_type(name, current)
            if not re.match(r'^listed\s*/', _label(name), re.I):
                section = name
            continue
        if market is None or pct is None:
            next_type = _section_asset_type(name, current)
            if next_type != current:
                section = name
            current = next_type
            continue
        # Cash labels carry their own classification even inside an equity block.
        asset_type = current
        if isin is None:
            asset_type = _section_asset_type(name, current)
        sector_col = columns.get("sector_raw")
        sector = str(row[sector_col]) if sector_col is not None and sector_col < len(row) and row[sector_col] not in (None, "") else None
        if (isin is None and _CONTRACT.search(f"{name} {sector or ''}")
            and (current not in {AssetType.DEBT, AssetType.CASH_EQUIVALENT}
                 or re.search(r'\b(?:futures?|options?)\b', name, re.I))) or (
            quantity is not None and quantity < 0
            and current in {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL}
        ):
            asset_type = AssetType.DERIVATIVE
        elif current is not AssetType.DERIVATIVE and re.search(r"\b(?:gold|silver)\b.*\bcommodity\b", name, re.I):
            asset_type = AssetType.GOLD_SILVER
        if isin is None and quantity is None and _repeats_as_total(name, market * value_multiplier,
                                                                  holdings, value_multiplier):
            continue
        holding = ParsedHolding(name, isin, sector, asset_type,
                                quantity, market * value_multiplier, pct)
        if asset_type in {AssetType.DEBT, AssetType.CASH_EQUIVALENT}:
            rating_col = columns.get('rating', columns.get('sector_raw'))
            raw = row[rating_col] if rating_col is not None and rating_col < len(row) else None
            rating = str(raw) if raw is not None and _text(raw) else None
            kind_section = re.sub(r'\bdeposits\b', 'deposit', section or '', flags=re.I)
            if isin is None and _section_asset_type(name, None) is AssetType.CASH_EQUIVALENT:
                kind_section = 'cash'
            holding = replace(holding, rating_raw=rating, rating_bucket=normalise_rating(rating),
                              ytm=_to_decimal(_cell(row, columns, 'ytm')),
                              maturity_date=_maturity_cell(row, columns) or parse_maturity(name),
                              instrument_kind=instrument_kind(name, kind_section))
        holdings.append(holding)
    yields = [h.ytm for h in holdings if h.ytm is not None]
    if yields and all(value < Decimal(1) for value in yields):
        holdings = [replace(h, ytm=h.ytm * Decimal(100)) if h.ytm is not None else h for h in holdings]
    return holdings


def _weight_scale(holdings, percent_weight_format=False):
    if not holdings:
        return Decimal(1)
    signed = sum((h.pct_to_nav for h in holdings), Decimal(0))
    # Memo shorts may be outside NAV. They inform unit detection, never disappear
    # from the signed sum used by Write's independent reconciliation.
    without_memo_shorts = sum((h.pct_to_nav for h in holdings
                              if not (h.asset_type is AssetType.DERIVATIVE and h.pct_to_nav < 0)), Decimal(0))
    near_one = any(abs(total - Decimal(1)) <= FRACTION_SUM_TOLERANCE
                   for total in (signed, without_memo_shorts))
    bounded = max(abs(h.pct_to_nav) for h in holdings) <= Decimal(1)
    return Decimal(100) if near_one and (bounded or percent_weight_format) else Decimal(1)


def parse_sheet_rows(rows: list[list], columns: dict[str, int], value_multiplier: Decimal) -> list[ParsedHolding]:
    holdings = _parse_unscaled_rows(rows, columns, value_multiplier)
    scale = _weight_scale(holdings, getattr(rows, "percent_weight_format", False))
    return [replace(h, pct_to_nav=h.pct_to_nav * scale) for h in holdings]


def _read_xlsx_sheets(data):
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        for ws in wb:
            if ws.title.lower() in _NON_HOLDINGS or ws.title.lower().startswith("derivative") or "performance" in ws.title.lower():
                continue
            rows = _SheetRows()
            weight_col = None
            for cells in ws.iter_rows():
                row = [c.value for c in cells]
                rows.append(list(row))
                header = find_header_row([row])
                if header is not None:
                    weight_col = header[1]["pct_to_nav"]
                elif weight_col is not None and weight_col < len(cells) and not any(_TERMINAL.match(_text(c)) for c in row):
                    value = _weight_decimal(row[weight_col])
                    if value is not None and value != 0:
                        rows.percent_weight_format |= _uses_percent_format(getattr(cells[weight_col], "number_format", "General"))
            yield ws.title, rows
    finally:
        wb.close()


def _read_xls_sheets(data):
    wb = xlrd.open_workbook(file_contents=data, formatting_info=True)
    try:
        for ws in wb.sheets():
            if ws.name.lower() not in _NON_HOLDINGS and not ws.name.lower().startswith("derivative") and "performance" not in ws.name.lower():
                rows = _SheetRows(ws.row_values(i) for i in range(ws.nrows))
                header = find_header_row(rows)
                if header is not None:
                    start, columns = header
                    col = columns["pct_to_nav"]
                    for index, row in enumerate(rows[start + 1:], start + 1):
                        if _TERMINAL.search(_row_label(row, columns) or ""):
                            break
                        value = _weight_decimal(row[col]) if col < len(row) else None
                        if value is not None and value != 0:
                            key = wb.xf_list[ws.cell_xf_index(index, col)].format_key
                            rows.percent_weight_format |= _uses_percent_format(wb.format_map[key].format_str)
                yield ws.name, rows
    finally:
        wb.release_resources()


def _logical_sheets(sheets):
    """Code-delimited portfolios share one worksheet in the captured UTI file.

    Preserve code identities and the SCHEME: title for explicit name translation.
    A named portfolio total ends its positions before a defaulted-security annexure.
    """
    for name, rows in sheets:
        if not any(re.fullmatch(r"SCHEME CODE\d+STARTS", _text(c)) for row in rows for c in row):
            yield name, rows
            continue
        code = None
        block = []
        scheme = None
        ended = False
        for row in rows:
            text = next((_text(c) for c in row if _text(c)), "")
            start = re.fullmatch(r"SCHEME CODE(\d+)STARTS", text)
            finish = re.fullmatch(r"SCHEME CODE(\d+)ENDS", text)
            if start:
                code, block, scheme, ended = start.group(1), _SheetRows(), None, False
                block.trailer = []
            elif finish and code == finish.group(1):
                yield f"{name}:{code}", block
                code = None
            elif code is not None and ended:
                block.trailer.append(row)
            elif code is not None and not ended:
                if text.startswith("SCHEME:"):
                    scheme = text.split(":", 1)[1].strip()
                if scheme and re.fullmatch(r"TOTAL\s*:\s*" + re.escape(scheme), text, re.I):
                    ended = True
                else:
                    block.append(row)


def parse_workbook(data: bytes) -> list[ParsedSheet]:
    fmt = sniff_workbook_format(data)
    sheets = _read_xlsx_sheets(data) if fmt == "xlsx" else _read_xls_sheets(data)
    parsed = []
    for name, rows in _logical_sheets(sheets):
        header = find_header_row(rows)
        if header is None:
            continue
        index, columns = header
        as_on = read_as_on(rows[:index])
        scheme_title = next((m.group(1).strip() for row in rows[:index] for cell in row
                             if (m := re.match(r'^SCHEME\s*:\s*(.+)$', _text(cell), re.I))), None)
        titles = _title_candidates(rows[:index])
        holdings = []
        total = None
        try:
            unit_text = str(rows[index][columns["market_value"]])
            if not re.search(r"lakh|lac|crore", unit_text, re.I):
                # UTI puts the scale in its title, not the MARKET-VALUE cell.
                title = " ".join(_text(c) for row in rows[:index] for c in row)
                unit_match = re.search(r"market value in (lacs?|lakhs?|crores?)", title, re.I)
                if unit_match:
                    unit_text += f" ({unit_match.group(1)})"
            multiplier = market_value_multiplier(unit_text)
            icici = any(re.fullmatch(r'ICICI Prudential Mutual Fund', _text(c), re.I)
                        for row in rows[:index] for c in row)
            unscaled = _parse_unscaled_rows(rows[index + 1:], columns, multiplier, icici_summary_blocks=icici)
            scale = _weight_scale(unscaled, getattr(rows, "percent_weight_format", False))
            holdings = [replace(h, pct_to_nav=h.pct_to_nav * scale) for h in unscaled]
            total = _declared_total(rows[index + 1:], columns)
            if total is not None:
                total_row = next(r for r in rows[index + 1:] if _TERMINAL.search(_row_label(r, columns) or ""))
                explicit_percent = "%" in (_cell(total_row, columns, "pct_to_nav") or "")
                declared_scale = Decimal(1) if explicit_percent or abs(total) > Decimal("1.5") else Decimal(100)
                total *= declared_scale
                if not explicit_percent and declared_scale != scale and any(h.pct_to_nav for h in unscaled):
                    raise ValueError("declared total scale disagrees with row weights")
            parsed.append(ParsedSheet(name, holdings, None, total, scheme_title, titles, read_debt_footer(list(rows) + list(getattr(rows, "trailer", ()))), as_on))
        except Exception as exc:
            parsed.append(ParsedSheet(name, holdings, f"{type(exc).__name__}: {exc}", total, scheme_title, titles, as_on=as_on))
    return parsed


MAX_UNPACKED_BYTES = 500 * 1024 * 1024  # the worker container has 3 GB for everything


def check_unpacked_size(data: bytes) -> None:
    """Refuse a ZIP or .xlsx (itself a ZIP) that would unpack to more than the worker can hold."""
    if not zipfile.is_zipfile(io.BytesIO(data)):
        return
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(info.file_size for info in archive.infolist()) > MAX_UNPACKED_BYTES:
            raise ValueError("The file unpacks to more than 500 MB")


def extract_zip_members(data: bytes) -> list[tuple[str, bytes]]:
    check_unpacked_size(data)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = [(n, archive.read(n)) for n in archive.namelist()
                   if n.lower().endswith((".xls", ".xlsx")) and not n.endswith("/")]
    for _, body in members:
        check_unpacked_size(body)
    return members
