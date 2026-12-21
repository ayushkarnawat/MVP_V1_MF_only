"""Encode debt disclosure names and published risk classes."""

import re
from datetime import date


_MATURITY = re.compile(
    r"\b(?P<day>\d{1,2})(?:/(?P<month>\d{1,2})/|"
    r"-(?P<abbr>[A-Za-z]{3})-|\s+(?P<word>[A-Za-z]{3})\s+)"
    r"(?P<year>\d{4})\b"
)
_MONTHS = {month: number for number, month in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"),
    start=1,
)}
_KINDS = tuple(
    (kind, re.compile(pattern, re.IGNORECASE))
    for kind, pattern in (
        ("tbill", r"\b(?:t[ -]?bills?|treasury\s+bills?)\b"),
        ("sdl", r"\b(?:sdl|state\s+development\s+loans?)\b"),
        ("gsec", r"\b(?:goi|government\s+of\s+india|g[ -]?secs?|government\s+securities)\b"),
        ("cp", r"\b(?:cp|commercial\s+papers?)\b"),
        ("cd", r"\b(?:cd|certificates?\s+of\s+deposit)\b"),
        ("ncd", r"\b(?:ncd|non[ -]convertible\s+debentures?)\b"),
        ("ptc", r"\b(?:ptc|pass[ -]through\s+certificates?)\b"),
        ("treps", r"\b(?:treps|repo|reverse\s+repo)\b"),
        ("cash", r"\b(?:cash|receivables?|payables?)\b"),
        ("bond", r"\b(?:bonds?|debentures?)\b|\d+(?:\.\d+)?\s*%"),
    )
)
_RATE_CLASSES = {"I": 1, "II": 2, "III": 3}
_CREDIT_CLASSES = {"A": 1, "B": 2, "C": 3}
_RISKOMETER = {
    "low": 1,
    "low to moderate": 2,
    "moderate": 3,
    "moderately high": 4,
    "high": 5,
    "very high": 6,
}


def parse_maturity(name: str) -> date | None:
    """Read a complete date only; never invent a day for a year-only name."""
    match = _MATURITY.search(name)
    if match is None:
        return None
    month = match["month"]
    month_number = int(month) if month else _MONTHS.get(
        (match["abbr"] or match["word"]).lower(), 0
    )
    try:
        return date(int(match["year"]), month_number, int(match["day"]))
    except ValueError:
        return None


def instrument_kind(name: str, section: str | None) -> str:
    """Prefer the instrument's name, then its disclosure section."""
    for text in (name, section or ""):
        for kind, pattern in _KINDS:
            if pattern.search(text):
                return kind
    return "other_debt"


def prc_cell_to_numbers(cell: str) -> tuple[int, int] | None:
    match = re.fullmatch(r"\s*([ABC])\s*-\s*(I{1,3})\s*", cell.upper())
    if match is None:
        return None
    return _RATE_CLASSES[match[2]], _CREDIT_CLASSES[match[1]]


def riskometer_to_number(text: str) -> int | None:
    return _RISKOMETER.get(" ".join(text.lower().split()))
