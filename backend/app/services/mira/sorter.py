"""Sort uploaded drawer papers by reading and text lines."""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Literal

from app.services.vault.reading import Reading

PaperPlace = Literal['portfolio', 'vault', 'gold', 'property', 'left_out', 'question']

_DEVANAGARI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_INDIAN_AMOUNT_RE = re.compile(
    r'(?:₹|rs\.?|inr)\s*([0-9०-९][0-9०-९,]*(?:\.[0-9०-९]+)?)\s*(lakh|lac|cr|crore|k)?',
    re.IGNORECASE,
)

_KIND_RULES: tuple[tuple[str, PaperPlace, tuple[str, ...]], ...] = (
    ('demat statement', 'vault', ('demat', 'depository', 'nsdl', 'cdsl', 'dp id', 'boid')),
    ('gains report', 'vault', ('capital gain', 'capital gains', 'stcg', 'ltcg', 'realised gain', 'realized gain')),
    ('nominee letter', 'vault', ('nominee', 'nomination', 'nomination registration')),
    ('jewellery bill', 'vault', ('jewellery', 'jewelry', 'hallmark', 'huid', 'making charges', 'tanishq', 'malabar', 'kalyan', 'bullion', '22k', '24k', 'karat', 'carat')),
    ('sale deed', 'vault', ('sale deed', 'conveyance', 'stamp duty', 'sub-registrar', 'immovable property', 'title deed', 'vendee')),
    ('deposit receipt', 'vault', ('fixed deposit', 'term deposit', 'deposit receipt', 'maturity amount', 'maturity date', 'fdr', 'fd no')),
    ('loan statement', 'vault', ('home loan', 'loan statement', 'loan account', 'emi', 'principal outstanding', 'repayment schedule', 'sanction letter')),
    ('rent agreement', 'vault', ('rent agreement', 'lease deed', 'tenancy', 'leave and license', 'monthly rent', 'landlord', 'tenant')),
    ('policy', 'vault', ('policy', 'insurance', 'sum assured', 'policyholder', 'premium', 'term plan', 'endowment', 'lic')),
    ('statement', 'portfolio', ('consolidated account statement', 'mutual fund', 'cams', 'kfintech', 'folio', 'statement of account')),
)


@dataclass(frozen=True)
class Sorted:
    kind: str
    place: PaperPlace
    person: str | None
    sure: bool
    note: str
    amount: str | None = None
    amount_unsure: bool = False


def normalize_indian_digits(text: str) -> str:
    """Convert Devanagari digits (०-९) to ASCII digits."""
    return text.translate(_DEVANAGARI_DIGITS)


def _line_texts(lines: Sequence[str | Mapping]) -> list[str]:
    out: list[str] = []
    for item in lines:
        if isinstance(item, Mapping):
            value = str(item.get('text', '')).strip()
        else:
            value = str(item).strip()
        if value:
            out.append(value)
    return out


def extract_amount(lines: Sequence[str]) -> tuple[str | None, bool]:
    """Extract an Indian-formatted or Hindi-digit amount. Marks Hindi/scaled amounts to check."""
    for raw in lines:
        has_hindi = any('०' <= ch <= '९' for ch in raw)
        normalized = normalize_indian_digits(raw)
        match = _INDIAN_AMOUNT_RE.search(normalized)
        if not match:
            continue
        number_text = match.group(1).replace(',', '')
        suffix = (match.group(2) or '').lower()
        try:
            value = Decimal(number_text)
        except InvalidOperation:
            continue
        scale_unsure = False
        if suffix in ('lakh', 'lac'):
            value *= Decimal('100000')
            scale_unsure = True
        elif suffix in ('cr', 'crore'):
            value *= Decimal('10000000')
            scale_unsure = True
        elif suffix == 'k':
            value *= Decimal('1000')
            scale_unsure = True
        formatted = format(value.normalize(), 'f') if value == value.to_integral_value() else str(value.quantize(Decimal('0.01')))
        return formatted, (has_hindi or scale_unsure)
    return None, False


def sort_paper(reading: Reading | None, lines: Sequence[str | Mapping]) -> Sorted:
    """Classify a paper from its Vault Reading and extracted text lines."""
    texts = _line_texts(lines)
    amount, amount_unsure = extract_amount(texts)
    joined = ' '.join(normalize_indian_digits(t).lower() for t in texts)

    if reading is not None:
        if reading.doc_class == 'cas':
            if any(kw in joined for kw in ('demat', 'nsdl', 'cdsl', 'boid', 'dp id')):
                return Sorted('demat statement', 'vault', reading.investor_name, True, '', amount, amount_unsure)
            return Sorted('statement', 'portfolio', reading.investor_name, True, '', amount, amount_unsure)
        if reading.doc_class == 'gains':
            return Sorted('gains report', 'vault', reading.investor_name, True, '', amount, amount_unsure)

    if not texts and (reading is None or reading.doc_class == 'unreadable'):
        return Sorted('photo of something else', 'left_out', None, False, 'papers.left_out.unreadable', None, False)

    for kind, place, keywords in _KIND_RULES:
        if any(kw in joined for kw in keywords):
            person = reading.investor_name if reading else None
            return Sorted(kind, place, person, True, '', amount, amount_unsure)

    if reading is not None and reading.doc_class == 'soa':
        return Sorted('statement', 'portfolio', reading.investor_name, True, '', amount, amount_unsure)

    return Sorted('photo of something else', 'left_out', None, False, 'papers.left_out.other', amount, amount_unsure)
