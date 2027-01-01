"""Convert on-device OCR lines into a checked holdings table."""
from __future__ import annotations

import re
import math
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from statistics import median

MIN_CONFIDENCE = 0.85

_DEVANAGARI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_PAN_WORD_RE = re.compile(r'\b[A-Z]{5}\d{4}[A-Z]\b', re.IGNORECASE)
_PAN_ATTACHED_RE = re.compile(r'[A-Z]{5}\d{4}[A-Z]')
_PAN_SPACED_RE = re.compile(r'(?<![A-Za-z0-9])(?:[A-Z] ?){5}(?:\d ?){4}[A-Z](?![A-Za-z0-9])')
_CODE_HINT_RE = re.compile(r'\b(?:otp(?:\s+code)?|pin(?:\s+code)?|(?:security|verification)\s+code|enter\s+(?:the\s+)?code)\b|ओटीपी|सुरक्षा\s+कोड', re.I)
_SPACED_CODE_RE = re.compile(r'(?<![\d.,])\d(?: ?\d){3,7}(?!\d|[.,]\d)')
_CODE_PROMPT_RE = re.compile(r'\benter\s+(?:the\s+)?code\b|\bverify\s+your\s+payment\b|^\s*(?:code|कोड)\s*:?\s*$', re.I)
_CARD_GROUPS_RE = re.compile(r'(?<!\d)\d{4}(?:[ -]\d{4}){3}(?!\d)')
_AMEX_RE = re.compile(r'(?<!\d)3[47]\d{2}[ -]\d{6}[ -]\d{5}(?!\d)')
_LONG_DIGITS_RE = re.compile(r'(?<!\d)\d{13,19}(?!\d)')
_ACCOUNT_KEYWORD_RE = re.compile(r'(?:account|acct|a/c|खाता)', re.IGNORECASE)
_OTHER_LABEL_RE = re.compile(r'folio|phone|mobile|फ़ोलियो|फोलियो|फ़ोन|फोन|मोबाइल', re.IGNORECASE)
_ACCOUNT_NUM_RE = re.compile(r'(?<!\d)(?:\d{9,18}|\d{3,6}(?:[ -]\d{3,6}){2,4})(?!\d)')
# An Indian mobile number, unless the word folio stands before it: ten-digit folio numbers look the same.
_MOBILE_RE = re.compile(r'(?<![\d₹])(?<!\d[.,])(?<!₹ )(?:(?:\+?91[ -]?|0)?[6-9]\d{9}|\+91[ -]?[6-9](?:[ -]?\d){9})(?!\d|[.,]\d)')
# Written in groups it could also be two amounts, so it needs a word for a phone before it, or the line to itself.
_MOBILE_GROUPS_RE = re.compile(r'(?<![\d₹])(?<!\d[.,])0?[6-9](?:[ -]?\d){9}(?!\d|[.,]\d)')
_PHONE_WORD_RE = re.compile(r'(?<![a-z])(?:phone|mobile|mob|ph|tel|call|contact|whatsapp)(?![a-z])|फ़ोन|फोन|मोबाइल', re.IGNORECASE)
_FOLIO_WORD_RE = re.compile(r'folio|फ़ोलियो|फोलियो', re.IGNORECASE)
_PRIVATE_LABEL_WORDS = frozenset(unicodedata.normalize('NFC', word) for word in (
    'pan phone mobile mob ph tel call contact whatsapp account acct a c ac bank card credit debit customer client id no number my '
    'registered linked pin with पैन फ़ोन फोन मोबाइल खाता खाते बैंक कार्ड संख्या नंबर नं मेरा का की').split())
_MONEY_RE = re.compile(r'^[₹rs.\s]*([0-9][0-9,]*(?:\.[0-9]+)?)\s*(lakh|lac|cr|crore|l|k|लाख|करोड़)?$', re.IGNORECASE)
_NUMBER_RE = re.compile(r'^([0-9][0-9,]*(?:\.[0-9]+)?)\s*(lakh|lac|cr|crore|l|k|लाख|करोड़)?$', re.IGNORECASE)
_VALID_WESTERN_COMMA_RE = re.compile(r'^\d{1,3}(?:,\d{3})+$')
_VALID_INDIAN_COMMA_RE = re.compile(r'^\d{1,2}(?:,\d{2})*,\d{3}$')

# Tried in this order: "Invested value" and "Current NAV" are not the value of today.
_HEADING_RULES: tuple[tuple[str, frozenset[str]], ...] = (
    ('invested', frozenset({'invested', 'investment', 'cost', 'निवेशित', 'निवेश'})),
    ('pnl', frozenset({'p&l', 'pnl', 'gain', 'gains', 'profit', 'loss', 'return', 'returns', 'लाभ', 'मुनाफ़ा', 'रिटर्न'})),
    ('nav', frozenset({'nav', 'price', 'एनएवी', 'दाम'})),
    ('units', frozenset({'units', 'unit', 'यूनिट्स', 'यूनिट'})),
    ('value', frozenset({'current', 'market', 'value', 'मूल्य', 'कीमत'})),
    ('fund', frozenset({'scheme', 'fund', 'funds', 'name', 'फंड', 'स्कीम'})),
)
_HEADING_EXTRA = frozenset({'amount', 'total', 'inr', 'rs', 'in', 'of', 'the', 'वर्तमान', 'मौजूदा', 'का', 'की', 'नाम', 'रकम', 'कुल'})
_HEADING_WORDS = _HEADING_EXTRA.union(*(words for _, words in _HEADING_RULES))
_NUMERIC_COLS = frozenset({'units', 'nav', 'invested', 'value', 'pnl'})


@dataclass(frozen=True)
class OcrBoxLine:
    text: str
    x: float
    y: float
    w: float
    h: float
    sure: bool


@dataclass(frozen=True)
class Table:
    columns: list[str]
    rows: list[dict]
    unclear: list[str]


def normalize_indian_digits(text: str) -> str:
    """Convert Devanagari digits (०-९) to ASCII digits."""
    return text.translate(_DEVANAGARI_DIGITS)


def _passes_luhn(digits: str) -> bool:
    total = 0
    alt = False
    for ch in reversed(digits):
        n = int(ch)
        if alt:
            n *= 2
            if n > 9:
                n -= 9
        total += n
        alt = not alt
    return total % 10 == 0


def _follows_account_word(before: str, prev_has_keyword: bool) -> bool:
    parts = _ACCOUNT_KEYWORD_RE.split(before)
    if len(parts) == 1 and not prev_has_keyword:
        return False
    return not _OTHER_LABEL_RE.search(parts[-1])


def _mask_single_line(line: str, prev_line: str | None = None) -> str:
    out = _PAN_SPACED_RE.sub('••••••••••', line)
    out = _PAN_WORD_RE.sub('••••••••••', out)
    out = _PAN_ATTACHED_RE.sub('••••••••••', out)
    out = _CARD_GROUPS_RE.sub('•••• •••• ••••', out)
    out = _AMEX_RE.sub('•••• •••• ••••', out)
    out = _LONG_DIGITS_RE.sub(lambda m: '•••• •••• ••••' if _passes_luhn(m.group(0)) else m.group(0), out)
    prev_has_keyword = bool(prev_line and _ACCOUNT_KEYWORD_RE.search(prev_line))

    def _replace_acct(match: re.Match[str]) -> str:
        before = out[:match.start()]
        if _follows_account_word(before, prev_has_keyword):
            return '••••••••••'
        return match.group(0)

    out = _ACCOUNT_NUM_RE.sub(_replace_acct, out)
    folio_line = bool(prev_line and _FOLIO_WORD_RE.search(prev_line) and not _OTHER_LABEL_RE.search(out))

    def _replace_mobile(match: re.Match[str]) -> str:
        before = match.string[:match.start()]
        # The word that stands last decides: "Folio 12 Mobile 98..." is a phone number.
        words = [*_FOLIO_WORD_RE.finditer(before), *_PHONE_WORD_RE.finditer(before)]
        folio = _FOLIO_WORD_RE.fullmatch(max(words, key=lambda w: w.start()).group(0)) if words else folio_line
        return match.group(0) if folio else '••••••••••'

    out = _MOBILE_RE.sub(_replace_mobile, out)
    if _PHONE_WORD_RE.search(out) or _MOBILE_GROUPS_RE.fullmatch(out.strip()):
        first = _PHONE_WORD_RE.search(out)
        start = first.end() if first else 0
        out = out[:start] + _MOBILE_GROUPS_RE.sub('••••••••••', out[start:])
    return _mask_codes(out, prev_line)


_SECRET_RE = re.compile(r'(?<![\w\u0900-\u097f])(?:otp|one[- ]time\s+(?:password|code|pin)|m?pin|cvv|passcode|ओटीपी|पिन)(?![\w\u0900-\u097f])', re.I)
# A bare "code" counts only when it is no scheme, bank or offer code, and no fund of that name.
_A_CODE = (r'(?<!scheme )(?<!amfi )(?<!ifsc )(?<!micr )(?<!bank )(?<!branch )(?<!isin )(?<!arn )(?<!referral )(?<!promo )(?<!coupon )(?<!offer )'
           r'(?<![\w\u0900-\u097f])(?:code|कोड)(?![\w\u0900-\u097f])(?!\s+fund)')
_LINK = r'(?:\s*(?:\b(?:is|hai|no|number)\b\.?|है|[:=#(\-–]))*\s*'
_CODE_BEFORE_RE = re.compile(r'(?:' + _A_CODE + r'|\bverif(?:y|ication)\s+(?:with|using))' + _LINK + '$', re.I)
_CODE_AFTER_RE = re.compile(r'^\)?\s*(?:is|hai|है)\s+(?:your|the|aapka|आपका)\b.*(?:' + _A_CODE + r'|password|otp|pin)', re.I)
_CODE_LINE_RE = re.compile(_A_CODE + r'|\bverify\s+your\s+payment\b', re.I)
# Money, units, folios and years stay, also on a line that speaks of a code.
_KEEP_BEFORE_RE = re.compile(r'(?:folio|फ़ोलियो|फोलियो|units?|यूनिट|qty|quantity|nav|₹|\brs\.?|\binr|amount|राशि|रकम|invest|since|scheme\s+code|\|)'
                             r'\s*(?:no\.?|number|of|is)?\s*[:=\-–#]?\s*$', re.I)
_KEEP_AFTER_RE = re.compile(r'^\s*(?:units?\b|यूनिट|rupees?\b|रुपये|/-|\||grams?\b|%)', re.I)


def _mask_codes(line: str, prev_line: str | None) -> str:
    secret = bool(_SECRET_RE.search(line))
    asked = bool(prev_line and (_SECRET_RE.search(prev_line) or _CODE_LINE_RE.search(prev_line)) and not _SPACED_CODE_RE.search(prev_line))

    def hide(match: re.Match[str]) -> str:
        before, after = line[:match.start()], line[match.end():]
        if _KEEP_BEFORE_RE.search(before) or _KEEP_AFTER_RE.match(after):
            return match.group(0)
        alone = not re.search(r'[^\W_]', before + after)
        return '••••' if secret or _CODE_BEFORE_RE.search(before) or _CODE_AFTER_RE.match(after) or asked and alone else match.group(0)

    return _SPACED_CODE_RE.sub(hide, line)


def _is_private_line(text: str) -> bool:
    """"PAN ••••••••••" is nobody's fund: hidden digits with nothing but labels around them."""
    if '••••' not in text:
        return False
    words = re.findall(r'[^\W\d_][^\s•\d.:/,()+-]*', unicodedata.normalize('NFC', text.casefold()))
    return all(word in _PRIVATE_LABEL_WORDS for word in words)


def mask_sensitive_digits(text: str, prev_line: str | None = None) -> str:
    """Mask PAN, payment card, bank account and mobile numbers on the server."""
    normalized = normalize_indian_digits(text)
    if '\n' not in normalized:
        return _mask_single_line(normalized, normalize_indian_digits(prev_line) if prev_line else None)
    lines = normalized.split('\n')
    prev_norm = normalize_indian_digits(prev_line) if prev_line else None
    return '\n'.join(
        _mask_single_line(ln, lines[idx - 1] if idx > 0 else prev_norm)
        for idx, ln in enumerate(lines)
    )


def _coerce_line(raw: Mapping, prev_text: str | None) -> OcrBoxLine | None:
    text = str(raw.get('text', '')).strip()
    if not text:
        return None
    masked = mask_sensitive_digits(text, prev_text)

    if 'sure' in raw:
        sure = bool(raw['sure'])
    elif 'confidence' in raw and raw['confidence'] is not None:
        sure = float(raw['confidence']) >= MIN_CONFIDENCE
    else:
        sure = True

    box = raw.get('box')
    if isinstance(box, Sequence) and len(box) == 4 and isinstance(box[0], Sequence):
        xs = [float(p[0]) for p in box]
        ys = [float(p[1]) for p in box]
        x, y = min(xs), min(ys)
        w, h = max(xs) - x, max(ys) - y
    elif isinstance(box, Sequence) and len(box) == 4 and not isinstance(box[0], Sequence):
        x, y, w, h = float(box[0]), float(box[1]), float(box[2]), float(box[3])
    else:
        x = float(raw.get('x', 0.0))
        y = float(raw.get('y', 0.0))
        w = float(raw.get('w', 0.0))
        h = float(raw.get('h', 20.0))
    return OcrBoxLine(text=masked, x=x, y=y, w=w, h=h, sure=sure)


def validate_picture_line(raw: Mapping, language='en') -> int:
    from app.services.mira.errors import MiraError
    try:
        if not isinstance(raw, Mapping):
            raise ValueError()
        pic = raw.get('picture')
        index = int(pic) if pic is not None else 0
        if index < 0 or (pic is not None and str(index) != str(pic)):
            raise ValueError()
        box = raw.get('box')
        if box is not None and (not isinstance(box, (list, tuple)) or len(box) != 4):
            raise ValueError()
        coerced = _coerce_line(raw, None)
        if coerced and not all(math.isfinite(v) for v in (coerced.x, coerced.y, coerced.w, coerced.h)):
            raise ValueError()
        if raw.get('confidence') is not None and not math.isfinite(float(raw['confidence'])):
            raise ValueError()
        return index
    except (ValueError, TypeError, OverflowError, IndexError, KeyError):
        raise MiraError('bad_file', language) from None


def _parse_amount(text: str) -> tuple[Decimal | None, bool, bool]:
    """Parse an amount or number. Returns (value, is_money, comma_unsure)."""
    raw = normalize_indian_digits(text).strip()
    if not raw:
        return None, False, False
    is_money = '₹' in raw or bool(re.match(r'^(?:rs\.?|inr)\b', raw, re.IGNORECASE))
    cleaned = re.sub(r'^(?:₹|rs\.?|inr)\s*', '', raw, flags=re.IGNORECASE).strip()
    match = _MONEY_RE.match(raw) or _NUMBER_RE.match(cleaned)
    if not match:
        return None, False, False
    num_part = match.group(1)
    suffix = (match.group(2) or '').lower()
    if suffix:
        is_money = True
    int_part = num_part.split('.', 1)[0]
    comma_unsure = ',' in int_part and not (
        _VALID_WESTERN_COMMA_RE.match(int_part) or _VALID_INDIAN_COMMA_RE.match(int_part)
    )
    try:
        value = Decimal(num_part.replace(',', ''))
    except InvalidOperation:
        return None, False, False
    if suffix in ('lakh', 'lac', 'l', 'लाख'):
        value *= Decimal('100000')
    elif suffix in ('cr', 'crore', 'करोड़'):
        value *= Decimal('10000000')
    elif suffix == 'k':
        value *= Decimal('1000')
    return value, is_money, comma_unsure


def _heading_kind(text: str) -> str | None:
    """A heading is made of heading words only. "Alpha Flexi Cap Fund" and "Navi Nifty 50" are names."""
    words = set(re.sub(r'[()₹%:./*|-]', ' ', text.casefold()).split())
    if not words or words - _HEADING_WORDS:
        return None
    return next((col for col, own in _HEADING_RULES if words & own), None)


def _is_header(cells: list[OcrBoxLine]) -> bool:
    return bool(cells) and all(_heading_kind(c.text) is not None for c in cells)


def _x_center(cell: OcrBoxLine) -> float:
    return cell.x + (cell.w / 2.0 if cell.w > 0 else 0.0)


def _picture_rows(pic_lines: Sequence[Mapping]) -> list[dict]:
    parsed: list[OcrBoxLine] = []
    prev_raw: str | None = None
    for raw in pic_lines:
        item = _coerce_line(raw, prev_raw)
        if item is not None:
            parsed.append(item)
            prev_raw = str(raw.get('text', ''))

    if not parsed:
        return []

    heights = [item.h for item in parsed if item.h > 0]
    med_h = median(heights) if heights else 20.0
    y_tol = max(6.0, med_h * 0.55)

    sorted_lines = sorted(parsed, key=lambda item: (item.y, item.x))
    visual_rows: list[list[OcrBoxLine]] = []
    for item in sorted_lines:
        if visual_rows and abs(item.y - visual_rows[-1][0].y) <= y_tol:
            visual_rows[-1].append(item)
        else:
            visual_rows.append([item])

    for row in visual_rows:
        row.sort(key=lambda item: item.x)

    numeric_headers: list[tuple[str, float]] = []
    table_rows: list[dict] = []

    for row_cells in visual_rows:
        if _is_header(row_cells):
            found = []
            for cell in row_cells:
                col = _heading_kind(cell.text)
                if col in _NUMERIC_COLS:
                    found.append((col, _x_center(cell)))
            # One heading alone may be a label on a card; only a row of them says what the columns are.
            if found and len(row_cells) >= 2:
                # Whatever stood above the first headings without a figure was a title, not a fund.
                while not numeric_headers and table_rows and not table_rows[-1]['has_figures']:
                    table_rows.pop()
                numeric_headers = found
            continue

        text_cells: list[OcrBoxLine] = []
        numeric_cells: list[tuple[OcrBoxLine, Decimal, bool, bool]] = []

        for cell in row_cells:
            if _is_private_line(cell.text):
                continue
            num, is_money, comma_unsure = _parse_amount(cell.text)
            if num is not None:
                numeric_cells.append((cell, num, is_money, comma_unsure))
            else:
                text_cells.append(cell)

        # Continuation line: wrapped fund name in the left column with no numeric cells.
        if text_cells and not numeric_cells and table_rows:
            prev = table_rows[-1]
            if prev['fund'] and not prev.get('is_total'):
                prev['fund'] = f"{prev['fund']} {' '.join(c.text for c in text_cells)}".strip()
                if any(not c.sure for c in text_cells):
                    prev['unsure_fund'] = True
                    prev['unsure'] = True
                continue

        if not text_cells and not numeric_cells:
            continue

        fund_name = ' '.join(c.text for c in text_cells).strip()
        unsure_fund = any(not c.sure for c in text_cells)
        if not fund_name and table_rows and table_rows[-1]['fund'] and not table_rows[-1].get('is_total') and not table_rows[-1]['has_figures']:
            prev = table_rows.pop()
            fund_name = prev['fund']
            unsure_fund = unsure_fund or bool(prev.get('unsure_fund'))
        elif text_cells and numeric_cells and table_rows and table_rows[-1]['fund'] and not table_rows[-1].get('is_total') and not table_rows[-1]['has_figures']:
            prev = table_rows.pop()
            fund_name = f"{prev['fund']} {fund_name}".strip()
            unsure_fund = unsure_fund or bool(prev.get('unsure_fund'))

        is_total = fund_name.lower() in ('total', 'grand total', 'कुल') or fund_name.lower().startswith('total ')

        value_str: str | None = None
        units_str: str | None = None
        unsure_units = False
        unsure_value = False

        if numeric_headers:
            assigned_cols: set[str] = set()
            has_value_col = any(col == 'value' for col, _ in numeric_headers)
            if not has_value_col and not is_total:
                unsure_value = True
            for cell, num, _, comma_unsure in numeric_cells:
                cx = _x_center(cell)
                dists = sorted(((abs(cx - hx), col) for col, hx in numeric_headers), key=lambda p: p[0])
                best_dist, best_col = dists[0]
                ambiguous = len(dists) > 1 and abs(dists[1][0] - best_dist) <= max(15.0, cell.w * 0.25)
                if best_col in assigned_cols:
                    ambiguous = True
                assigned_cols.add(best_col)

                if best_col == 'units':
                    units_str = str(num)
                    if not cell.sure or comma_unsure or ambiguous:
                        unsure_units = True
                elif best_col == 'value':
                    value_str = str(num.quantize(Decimal('0.01')))
                    if not cell.sure or comma_unsure or ambiguous:
                        unsure_value = True
                elif ambiguous:
                    near_cols = {best_col, dists[1][1]} if len(dists) > 1 else {best_col}
                    if 'value' in near_cols:
                        unsure_value = True
                    if 'units' in near_cols:
                        unsure_units = True
        else:
            # Without headings, mark numeric assignments unsure.
            if len(numeric_cells) >= 2:
                units_str = str(numeric_cells[0][1])
                value_str = str(numeric_cells[-1][1].quantize(Decimal('0.01')))
                unsure_units = True
                unsure_value = True
            elif len(numeric_cells) == 1:
                value_str = str(numeric_cells[0][1].quantize(Decimal('0.01')))
                unsure_value = True
            else:
                unsure_value = True

        row_unsure = unsure_fund or unsure_units or unsure_value
        table_rows.append({
            'fund': fund_name,
            'units': units_str,
            'value': value_str,
            'unsure': row_unsure,
            'unsure_fund': unsure_fund,
            'unsure_units': unsure_units,
            'unsure_value': unsure_value,
            'is_total': is_total,
            # A figure we do not use, such as the money invested, still closes the row: the next name is another fund.
            'has_figures': bool(numeric_cells),
        })

    # Verify total row if present.
    total_rows = [r for r in table_rows if r.get('is_total') and r.get('value') is not None]
    item_rows = [r for r in table_rows if not r.get('is_total') and r.get('value') is not None]
    if total_rows and item_rows:
        expected = sum((Decimal(r['value']) for r in item_rows), Decimal('0.00'))
        for r in table_rows:
            if r.get('is_total') and r.get('value') is not None:
                if abs(expected - Decimal(r['value'])) > Decimal('0.01'):
                    r['unsure'] = True
                    r['unsure_value'] = True

    for r in table_rows:
        del r['has_figures']
    return table_rows


def rows_to_table(lines: Sequence[Mapping]) -> Table:
    """Group OCR lines by picture and coordinates into a holdings table, merging wrapped fund names."""
    by_picture: dict[int, list[Mapping]] = {}
    for raw in lines:
        pic_idx = validate_picture_line(raw)
        by_picture.setdefault(pic_idx, []).append(raw)

    table_rows: list[dict] = []
    for pic_idx in sorted(by_picture):
        table_rows.extend(_picture_rows(by_picture[pic_idx]))

    unclear = [f'row_{idx}' for idx, r in enumerate(table_rows) if r.get('unsure')]
    return Table(columns=['fund', 'units', 'value'], rows=table_rows, unclear=unclear)
