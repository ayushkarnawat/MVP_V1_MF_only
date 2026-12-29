"""Rule-based claim finder in English, Hindi, and Hinglish with UTF-16 character offsets."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

ClaimKind = Literal['double', 'guaranteed', 'tax_free', 'deadline', 'seller', 'past_returns', 'payment_id']

_HINDI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')

_RULES: tuple[tuple[ClaimKind, re.Pattern[str]], ...] = (
    ('double', re.compile(
        r'(?:double\s+your\s+money|doubles?\s+(?:in\s+\d+\s+years?)?|2x\s+return|पैसा\s+(?:दोगुना|डबल)|दोगुना|paisa\s+dugna|double\s+ho\s+jayega)',
        re.I,
    )),
    ('guaranteed', re.compile(
        r'(?:\bguaranteed?\b|\bassured\s+returns?\b|\brisk[\s-]*free\b|\b100%\s+safe\b|गारंटी|पक्का\s+रिटर्न|pakka\s+return|guarantee\s+hai)',
        re.I,
    )),
    ('tax_free', re.compile(
        r'(?:\btax[\s-]*free\b|\bzero\s+tax\b|\bno\s+tax\b|टैक्स\s*(?:फ\u093c?|\u095e)्री|बिना\s+टैक्स|tax\s+nahi)',
        re.I,
    )),
    ('deadline', re.compile(
        r'(?:\blast\s+date\b|\bonly\s+till\b|\boffer\s+ends\b|\bcloses?\s+(?:on|today|soon)\b|\blimited\s+period\b|\btoday\s+only\b|'
        r'आख़िरी\s+तारीख़|आखिरी\s+तारीख|सिर्फ\s+आज|aakhiri\s+tarikh|jaldi\s+karo)',
        re.I,
    )),
    ('seller', re.compile(
        r'(?:\bARN[-\s]?\d{4,7}\b|\bINA\d{9}\b|\b(?:SEBI|AMFI)\s+registered\b|'
        # A name is written with capitals. Without that, "by the way" would be a seller, and "from ARN-123" the name ARN.
        r'(?:advisor|distributor|agent|seller|from|by)\s+(?!ARN\b)(?-i:[A-Z][A-Za-z]+(?:\s+[A-Z][A-Za-z]+){0,5}))',
        re.I,
    )),
    ('past_returns', re.compile(
        r'(?:\b\d+(?:\.\d+)?\s*(?:%|percent)\s*(?:per\s+month|p\.?m\.?|a\s+month|monthly|p\.?a\.?|per\s+annum|returns?|रिटर्न)(?:\s+(?:last\s+year|in\s+\d+\s+years?|पिछले\s+साल))?|'
        r'\breturns?\s+of\s+\d+(?:\.\d+)?%|'
        r'(?:last\s+year|पिछले\s+साल|pichhle\s+saal)\s+\d+(?:\.\d+)?%)',
        re.I,
    )),
    ('payment_id', re.compile(
        r'(?:(?:[A-Za-z0-9._-]+|•+)@[A-Za-z]{2,}|\bIFSC\s*[:=]?\s*[A-Z]{4}0[A-Z0-9]{6}\b|'
        r'\b(?:pay\s+to|send\s+to)\s+(?:UPI|account)\b)',
        re.I,
    )),
)
_NEGATED_GUARANTEE_PREFIX_RE = re.compile(r'(?:\b(?:not|no|without|never|non)\s*(?:a\s+)?|\b(?:not|no|non)[-\s]+|कोई\s+|नहीं\s+)$', re.I)
_NEGATED_GUARANTEE_SUFFIX_RE = re.compile(r'^\s*(?:नहीं|nahi\b|not\b)', re.I)


@dataclass(frozen=True)
class Claim:
    kind: ClaimKind
    words: str
    start: int
    end: int


def _utf16_offset(text: str, py_index: int) -> int:
    return len(text[:py_index].encode('utf-16-le')) // 2


def find_claims(text: str) -> list[Claim]:
    """Find claims in `text` with [start, end) counted in UTF-16 code units."""
    if not text:
        return []
    # Keep original `text` for UTF-16 offsets and `words`; normalize only Hindi digits for matching.
    normalized = text.translate(_HINDI_DIGITS)
    raw_matches: list[tuple[int, int, ClaimKind]] = []
    for kind, pattern in _RULES:
        for match in pattern.finditer(normalized):
            if kind in ('guaranteed', 'tax_free'):
                prefix = normalized[max(0, match.start() - 25):match.start()]
                suffix = normalized[match.end():min(len(normalized), match.end() + 15)]
                if _NEGATED_GUARANTEE_PREFIX_RE.search(prefix) or _NEGATED_GUARANTEE_SUFFIX_RE.match(suffix):
                    continue
            raw_matches.append((match.start(), match.end(), kind))

    raw_matches.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    selected: list[Claim] = []
    last_end = -1
    for py_start, py_end, kind in raw_matches:
        if py_start < last_end:
            continue
        last_end = py_end
        selected.append(
            Claim(
                kind=kind,
                words=text[py_start:py_end],
                start=_utf16_offset(text, py_start),
                end=_utf16_offset(text, py_end),
            )
        )
    return selected
