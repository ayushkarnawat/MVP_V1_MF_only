"""Canonical names and variant identity for Explore's scheme search."""
import re
from typing import Literal


OptionKind = Literal["growth", "idcw_payout", "idcw_reinvest", "bonus", "other"]

_SYNONYMS = {"dir": "direct", "reg": "regular", "idcw": "dividend", "cumulative": "growth"}
_NOISE = {"fund", "scheme", "plan", "option"}
_VARIANT_WORDS = {
    "direct", "regular", "growth", "dividend", "payout", "reinvest", "reinvestment", "bonus",
    "daily", "weekly", "fortnightly", "monthly", "quarterly", "half", "yearly", "annual", "annually",
}


def normalise_name(raw: str) -> str:
    text = re.sub(r"[^\w\s]|_", " ", raw.lower().replace("&", " and "))
    text = re.sub(r"\bincome\s+distribution\s+cum\s+capital\s+withdrawal\b", "idcw", text)
    text = re.sub(r"\bre\s+invest(ment)?\b", r"reinvest\1", text)
    text = re.sub(r"\b(payout|reinvestment)\s+of\s+idcw\b", r"dividend \1", text)
    return " ".join(_SYNONYMS.get(word, word) for word in text.split() if word not in _NOISE)


def _name_and_variant(raw: str) -> tuple[str, str]:
    markers = list(re.finditer(r"\b(?:fund|scheme|etf)\b", raw, re.I))
    if markers:
        end = markers[-1].end()
        return raw[:end], raw[end:]
    # Names already reduced to a base may have no Fund marker. Keep their
    # identity intact and split only where a separated variant sequence starts.
    for separator in re.finditer(r"\s+-\s+", raw):
        suffix = raw[separator.end():]
        words = normalise_name(suffix).split()
        if words and set(words) <= _VARIANT_WORDS:
            return raw[:separator.start()], suffix
    return raw, ""


def base_name(scheme_name: str) -> str:
    name, variant = _name_and_variant(scheme_name)
    words = normalise_name(variant).split()
    while words and words[-1] in _VARIANT_WORDS:
        words.pop()
    return normalise_name(" ".join((name, *words)))


def option_kind(scheme_name: str, option_text: str | None) -> OptionKind:
    _, variant = _name_and_variant(scheme_name)
    name = normalise_name(option_text or variant)
    if re.search(r"\bdividend\b(?!\s+yield\b)", name):
        return "idcw_reinvest" if re.search(r"\breinvest(?:ment)?\b", name) else "idcw_payout"
    if re.search(r"\bbonus\b", name):
        return "bonus"
    if re.search(r"\bgrowth\b", name):
        return "growth"
    return "other"


def family_key(amc_key: str, base: str) -> str:
    return f"{normalise_name(amc_key)}:{normalise_name(base)}"


def search_key(scheme_name: str, amc_name: str) -> str:
    return normalise_name(f"{scheme_name} {amc_name}")
