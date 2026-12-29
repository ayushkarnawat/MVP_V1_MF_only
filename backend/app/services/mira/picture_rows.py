"""Convert on-device OCR lines into a checked holdings table."""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from statistics import median

MIN_CONFIDENCE = 0.85

_DEVANAGARI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_PAN_WORD_RE = re.compile(r'\b[A-Z]{5}\d{4}[A-Z]\b', re.IGNORECASE)
_PAN_ATTACHED_RE = re.compile(r'[A-Z]{5}\d{4}[A-Z]')
_CARD_GROUPS_RE = re.compile(r'(?<!\d)\d{4}(?:[ -]\d{4}){3}(?!\d)')
_AMEX_RE = re.compile(r'(?<!\d)3[47]\d{2}[ -]\d{6}[ -]\d{5}(?!\d)')
_LONG_DIGITS_RE = re.compile(r'(?<!\d)\d{13,19}(?!\d)')
_ACCOUNT_KEYWORD_RE = re.compile(r'(?:account|acct|a/c|खाता)', re.IGNORECASE)
_OTHER_LABEL_RE = re.compile(r'folio|phone|mobile|फ़ोलियो|फोलियो|फ़ोन|फोन|मोबाइल', re.IGNORECASE)
_ACCOUNT_NUM_RE = re.compile(r'(?<!\d)(?:\d{9,18}|\d{3,6}(?:[ -]\d{3,6}){2,4})(?!\d)')
_MONEY_RE = re.compile(r'^[₹rs.\s]*([0-9][0-9,]*(?:\.[0-9]+)?)$', re.IGNORECASE)
_NUMBER_RE = re.compile(r'^([0-9][0-9,]*(?:\.[0-9]+)?)$')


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
    out = _PAN_WORD_RE.sub('••••••••••', line)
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

    return _ACCOUNT_NUM_RE.sub(_replace_acct, out)


def mask_sensitive_digits(text: str, prev_line: str | None = None) -> str:
    """Mask PAN, payment card numbers, and bank account numbers on the server."""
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


def _parse_decimal(text: str) -> Decimal | None:
    cleaned = text.strip().replace('₹', '').replace(',', '').strip()
    if not cleaned:
        return None
    match = _MONEY_RE.match(text.strip()) or _NUMBER_RE.match(cleaned)
    if not match:
        return None
    try:
        return Decimal(match.group(1).replace(',', ''))
    except InvalidOperation:
        return None


def _is_header(cells: list[OcrBoxLine]) -> bool:
    joined = ' '.join(c.text.lower() for c in cells)
    return any(w in joined for w in ('scheme', 'fund', 'units', 'current value', 'invested', 'nav')) and not any(
        _parse_decimal(c.text) is not None for c in cells
    )


def rows_to_table(lines: Sequence[Mapping]) -> Table:
    """Group OCR lines by coordinates into a holdings table, merging wrapped fund names."""
    parsed: list[OcrBoxLine] = []
    prev_raw: str | None = None
    for raw in lines:
        item = _coerce_line(raw, prev_raw)
        if item is not None:
            parsed.append(item)
            prev_raw = str(raw.get('text', ''))

    if not parsed:
        return Table(columns=['fund', 'units', 'value'], rows=[], unclear=[])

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

    table_rows: list[dict] = []
    unclear: list[str] = []

    for row_cells in visual_rows:
        if _is_header(row_cells):
            continue
        text_parts: list[str] = []
        numeric_parts: list[tuple[str, Decimal, bool]] = []
        row_unsure = False

        for cell in row_cells:
            num = _parse_decimal(cell.text)
            if num is not None:
                numeric_parts.append((cell.text, num, cell.sure))
                if not cell.sure:
                    row_unsure = True
            else:
                text_parts.append(cell.text)
                if not cell.sure and any(ch.isdigit() for ch in cell.text):
                    row_unsure = True

        # Continuation line: wrapped fund name in the left column with no numeric cells.
        if text_parts and not numeric_parts and table_rows:
            prev = table_rows[-1]
            if prev['fund'] and not prev.get('is_total'):
                prev['fund'] = f"{prev['fund']} {' '.join(text_parts)}".strip()
                if row_unsure:
                    prev['unsure'] = True
                continue

        if not text_parts and not numeric_parts:
            continue

        fund_name = ' '.join(text_parts).strip()
        is_total = fund_name.lower() in ('total', 'grand total', 'कुल') or fund_name.lower().startswith('total ')

        value_str: str | None = None
        units_str: str | None = None
        if len(numeric_parts) >= 2:
            units_str = str(numeric_parts[0][1])
            value_str = str(numeric_parts[-1][1].quantize(Decimal('0.01')))
        elif len(numeric_parts) == 1:
            value_str = str(numeric_parts[0][1].quantize(Decimal('0.01')))

        row_idx = len(table_rows)
        if row_unsure:
            unclear.append(f'row_{row_idx}')

        table_rows.append({
            'fund': fund_name,
            'units': units_str,
            'value': value_str,
            'unsure': row_unsure,
            'is_total': is_total,
        })

    # Verify total row if present.
    total_rows = [r for r in table_rows if r.get('is_total') and r.get('value') is not None]
    item_rows = [r for r in table_rows if not r.get('is_total') and r.get('value') is not None]
    if total_rows and item_rows:
        expected = sum((Decimal(r['value']) for r in item_rows), Decimal('0.00'))
        for idx, r in enumerate(table_rows):
            if r.get('is_total') and r.get('value') is not None:
                if abs(expected - Decimal(r['value'])) > Decimal('0.01'):
                    r['unsure'] = True
                    key = f'row_{idx}'
                    if key not in unclear:
                        unclear.append(key)

    return Table(columns=['fund', 'units', 'value'], rows=table_rows, unclear=unclear)
