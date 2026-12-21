# backend/app/services/analytics/portfolio_disclosure_matching.py
"""Normalize stage: match a disclosure sheet's raw scheme/fund name to a locally known
scheme family. Reuses the hybrid layered pattern already established for fund-manager
attribution (amfi_factsheet_client.match_scheme_page): exact-first, scoped fuzzy
fallback, an ambiguity guard, and a persisted confidence -- not a new one-off matcher
(feedback_matching_design_philosophy). A separate, locally-owned canonicalizer (not an
import of attribute 04's private `_canonical_fund_name`) keeps this module independent
of sub-project 1's closed, intern-owned code while applying the identical rule set."""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Collection, Iterable
from datetime import date, timedelta
from decimal import Decimal
from difflib import SequenceMatcher

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory
from app.services.analytics.amfi_factsheet_client import FundFamily

MATCH_METHOD_EXACT = "EXACT"
MATCH_METHOD_FUZZY = "FUZZY"

MIN_MATCH_CONFIDENCE = Decimal("0.80")
AMBIGUITY_MARGIN = Decimal("0.05")

_BOILERPLATE_RE = re.compile(
    r"\b(FUND|SCHEME|PLAN|DIRECT|REGULAR|GROWTH|IDCW|DIVIDEND|REINVESTMENT|PAYOUT)\b", re.IGNORECASE,
)
# Rename notes are not part of a scheme's identity. Kotak's November 2026 index writes
# "(Erst with known as Kotak Bond Fund)" (once "knowm"), so a bare ERST word counts too.
# Invesco's November 2026 index writes "Invesco India BSE Sensex ETF (Scrip Code: NSE - IVZSENSEX;
# BSE - 544878)": an exchange listing code is not identity either.
_NAME_NOTE_RE = re.compile(
    r"[\[(][^\])]*(?:ERSTWHILE|\bERST\b|FORMERLY|SEGREGATED|\bSCRIP\s*CODE)[^\])]*[\])]+", re.I)
_MONTH_WORDS = frozenset({"JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"})
# Full month names read as their short form (ABSL's sheet "Gilt APR 2033" vs AMFI's "Gilt April 2033").
_FULL_MONTH_RE = re.compile(
    r"\b(JAN)UARY\b|\b(FEB)RUARY\b|\b(MAR)CH\b|\b(APR)IL\b|\b(JUN)E\b|\b(JUL)Y\b|\b(AUG)UST\b"
    r"|\b(SEP)T(?:EMBER)?\b|\b(OCT)OBER\b|\b(NOV)EMBER\b|\b(DEC)EMBER\b")
# A month written against its year (Edelweiss's index "SDL Apr2027 50 50 Index") is still a month word.
_GLUED_MONTH_RE = re.compile(
    r"\b(JAN(?:UARY)?|FEB(?:RUARY)?|MAR(?:CH)?|APR(?:IL)?|MAY|JUNE?|JULY?|AUG(?:UST)?|SEPT?(?:EMBER)?"
    r"|OCT(?:OBER)?|NOV(?:EMBER)?|DEC(?:EMBER)?)(?=\d)")


def _canonical_name(name: str) -> str:
    s = _NAME_NOTE_RE.sub(" ", name).upper()
    s = _GLUED_MONTH_RE.sub(r"\1 ", s)
    s = _FULL_MONTH_RE.sub(lambda m: next(g for g in m.groups() if g), s)
    # "&" and "AND" are one word (Baroda's "Large & Mid Cap" vs AMFI's "Large and Mid Cap"), and a
    # spelled-out fund of funds is an FOF (Baroda's "Active FOF" vs AMFI's "Active Fund of Funds").
    s = re.sub(r"\s*&\s*", " AND ", s)
    s = re.sub(r"\bFUNDS?\s+OF\s+FUNDS?\b", "FOF", s)
    s = _BOILERPLATE_RE.sub("", s)
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _identity_tokens(name: str) -> tuple[frozenset[str], frozenset[str]]:
    identity_name = _NAME_NOTE_RE.sub(" ", name).upper()
    identity_name = re.sub(r"\bFUNDS?\s+OF\s+FUNDS?\b", "FOF", identity_name)
    identity_name = re.sub(r"\bEXCHANGE\s+TRADED\s+FUNDS?\b", "ETF", identity_name)
    canonical = _canonical_name(identity_name)
    tokens = set(canonical.split())
    numbers = frozenset(re.findall(r"\d+", canonical))
    # Month words are identity too: "Index Fund - Jun 2027" and "- Sep 2027" are different
    # target-maturity funds that share every number and most letters.
    identity = frozenset(tokens & ({"GOLD", "SILVER", "ETF", "INDEX", "FOF", "NEXT"} | _MONTH_WORDS))
    return numbers, identity


# A scheme counts as live for a disclosure month when it has a NAV from four months before the
# month end to one month after it: wound-up twins stop pricing, a live fund prices every day.
LIVE_NAV_LOOKBACK = timedelta(days=120)
LIVE_NAV_LOOKAHEAD = timedelta(days=31)


def live_scheme_ids(db: Session, families: Iterable[FundFamily], as_of: date) -> set:
    """Ids of the families' schemes that have a NavHistory row near `as_of`."""
    ids = [s.id for f in families for s in f.schemes if s.id is not None]
    if not ids:
        return set()
    found: set = set()
    for start in range(0, len(ids), 1000):
        found.update(db.execute(
            select(NavHistory.scheme_id).where(
                NavHistory.scheme_id.in_(ids[start:start + 1000]),
                NavHistory.date >= as_of - LIVE_NAV_LOOKBACK,
                NavHistory.date <= as_of + LIVE_NAV_LOOKAHEAD,
            ).distinct()
        ).scalars())
    return found


def disclosure_families(families: Iterable[FundFamily],
                        live_scheme_ids: Collection | None = None) -> list[FundFamily]:
    """Disclosure-matching view of `build_families` (which the fund-manager path keeps as is).

    1. Families of one house whose base names differ only by whitespace are one scheme
       (AMFI lists "Bandhan Money  Market Fund" beside "Bandhan Money Market Fund").
    2. When families still tie on the canonical name ("JM Short Term Fund" vs "JM Short Term
       Fund..") and exactly one of them has a live scheme, only that one is offered, so the
       tie no longer vetoes the match. With no live ids given, step 2 is skipped."""
    grouped: dict[tuple[str, str], list[FundFamily]] = defaultdict(list)
    for family in families:
        grouped[(family.amc_name, " ".join(family.base_name.split()))].append(family)
    merged = [
        group[0] if len(group) == 1 else FundFamily(
            amc, base, group[0].sebi_category,
            tuple(s for f in group for s in f.schemes), frozenset().union(*(f.isins for f in group)))
        for (amc, base), group in grouped.items()
    ]
    if live_scheme_ids is None:
        return merged
    by_key: dict[tuple[str, str], list[FundFamily]] = defaultdict(list)
    for family in merged:
        by_key[(family.amc_name, _canonical_name(family.base_name))].append(family)
    out: list[FundFamily] = []
    for group in by_key.values():
        live = [f for f in group if any(s.id in live_scheme_ids for s in f.schemes)]
        out.extend(live if len(group) > 1 and len(live) == 1 else group)
    return out


def match_scheme_name(raw_name: str, families: list[FundFamily], *,
                      full_title: bool = False) -> tuple[FundFamily, str, Decimal] | None:
    """`families` must already be scoped to one AMC -- never search across AMCs.
    Returns None when no confident, unambiguous match exists (Review Focus #2).

    `full_title` marks a name read from the workbook's own title cell (never a
    link label, file name or code). Such a title is the scheme's complete name,
    so a longer family that differs by an identity word (ETF vs "ETF Fund of
    Fund") is a different scheme, not a series of this one."""
    wanted = _canonical_name(raw_name)
    # Both sides through this module's own canonicalizer, so "&"/"and" and FOF spellings agree.
    keys = {id(f): _canonical_name(f.base_name) for f in families}
    if not wanted:
        return None
    # A shortened sheet label cannot distinguish a base fund from its series.
    if not re.search(r"\b(fund|scheme)\b", raw_name, re.I):
        prefixed = [f for f in families if keys[id(f)] == wanted or keys[id(f)].startswith(wanted + " ")]
        if full_title:
            # First run 7 Dec 2026: HDFC's own "HDFC Gold ETF" / "HDFC SILVER ETF" workbook
            # titles were vetoed because "HDFC Gold ETF Fund of Fund" also starts with them.
            wanted_identity = _identity_tokens(raw_name)
            prefixed = [f for f in prefixed if _identity_tokens(f.base_name) == wanted_identity]
        if len(prefixed) > 1:
            return None
    exact = [f for f in families if keys[id(f)] == wanted]
    if len(exact) == 1:
        return exact[0], MATCH_METHOD_EXACT, Decimal("1.0")
    if len(exact) > 1:
        return None

    eligible = [f for f in families if _identity_tokens(raw_name) == _identity_tokens(f.base_name)]
    scored = sorted(
        ((f, Decimal(str(round(SequenceMatcher(None, wanted, keys[id(f)]).ratio(), 3)))) for f in eligible),
        key=lambda pair: pair[1], reverse=True,
    )
    if not scored or scored[0][1] < MIN_MATCH_CONFIDENCE:
        return None
    if len(scored) > 1 and scored[0][1] - scored[1][1] < AMBIGUITY_MARGIN:
        return None
    return scored[0][0], MATCH_METHOD_FUZZY, scored[0][1]
