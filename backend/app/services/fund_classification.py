"""Shared category rules for fund asset class, debt type and tax class."""

from __future__ import annotations

import logging
import re
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Literal

from app.services.analytics.scheme_universe import canonical_category

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class AssetClass(StrEnum):
    EQUITY = "equity"
    DEBT = "debt"
    HYBRID = "hybrid"
    ARBITRAGE = "arbitrage"
    GOLD = "gold"
    SILVER = "silver"
    OVERSEAS = "overseas"
    OTHER = "other"


class DebtType(StrEnum):
    OVERNIGHT_LIQUID = "overnight_liquid"
    MONEY_MARKET = "money_market"
    SHORT_TERM = "short_term"
    MEDIUM_LONG = "medium_long"
    GOVERNMENT = "government"
    CREDIT_RISK = "credit_risk"
    TARGET_MATURITY = "target_maturity"
    FIXED_MATURITY = "fixed_maturity"


class ClassSource(StrEnum):
    CATEGORY = "category"
    NAME = "name"
    LOOK_THROUGH = "look_through"
    OVERRIDE = "override"
    UNKNOWN_HEADING = "unknown_heading"


@dataclass(frozen=True)
class FundClass:
    asset_class: AssetClass
    debt_type: DebtType | None
    tax_class: str
    source: ClassSource
    low_confidence: bool
    scenario_class: str | None = field(default=None, compare=False)


@dataclass(frozen=True)
class LookThroughMix:
    equity_pct: Decimal
    debt_pct: Decimal
    arbitrage_pct: Decimal
    as_of: date
    # Legacy mix callers supply total equity alone. Stored disclosures always
    # provide the domestic share separately, without changing total allocation.
    equity_domestic_pct: Decimal | None = field(default=None, compare=False)
    # Share of NAV the file's rows were read into a known asset class (equity, debt, cash, gold/silver,
    # REIT/InvIT); OTHER and DERIVATIVE rows do not count. None for legacy callers: equity + debt is used.
    classified_pct: Decimal | None = field(default=None, compare=False)

    @property
    def coverage_pct(self) -> Decimal:
        if self.classified_pct is not None:
            return self.classified_pct
        return self.equity_pct + self.debt_pct + self.arbitrage_pct


# Asset types that count as "read" for the coverage test. Derivatives are left out because their notional
# overlaps the equity they hedge (it would double count); OTHER rows are by definition not understood.
_CLASSIFIED_ASSET_TYPES = frozenset({
    "equity_domestic", "equity_international", "debt", "cash_equivalent", "gold_silver", "reit_invit",
})


def look_through_mix(db: Session, scheme_id: uuid.UUID, *, on: date | None = None) -> LookThroughMix | None:
    """Read the newest finished disclosure, without rebasing."""
    return look_through_mixes(db, [scheme_id], on=on).get(scheme_id)


def look_through_mixes(
    db: Session, scheme_ids: Iterable[uuid.UUID], *, on: date | None = None,
) -> dict[uuid.UUID, LookThroughMix]:
    """Load every requested scheme's newest eligible batch in one query."""
    from sqlalchemy import func
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, SchemeHolding

    ids = set(scheme_ids)
    if not ids:
        return {}
    query = db.query(
        DisclosureBatch.id, DisclosureBatch.scheme_id, DisclosureBatch.as_of_date,
        func.row_number().over(partition_by=DisclosureBatch.scheme_id,
                               order_by=DisclosureBatch.as_of_date.desc()).label('rank'),
    ).filter(DisclosureBatch.scheme_id.in_(ids),
             DisclosureBatch.status == DisclosureBatchStatus.WRITTEN)
    if on is not None:
        query = query.filter(DisclosureBatch.as_of_date <= on)
    newest = query.subquery()
    rows = db.query(newest.c.scheme_id, newest.c.as_of_date,
                    SchemeHolding.asset_type, SchemeHolding.pct_to_nav).outerjoin(
        SchemeHolding, SchemeHolding.batch_id == newest.c.id,
    ).filter(newest.c.rank == 1)
    mixes: dict[uuid.UUID, LookThroughMix] = {}
    classified: dict[uuid.UUID, Decimal] = {}
    for sid, as_of, kind, pct in rows:
        if pct is None or pct <= 0 or kind is None or AssetType(kind).value not in _CLASSIFIED_ASSET_TYPES:
            continue
        classified[sid] = classified.get(sid, Decimal('0')) + pct
        if kind not in {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL,
                        AssetType.DEBT, AssetType.CASH_EQUIVALENT}:
            continue  # gold/REIT rows only count towards coverage; a file of only those still gives no mix
        mix = mixes.get(sid, LookThroughMix(Decimal('0'), Decimal('0'), Decimal('0'), as_of, Decimal('0')))
        mixes[sid] = replace(
            mix,
            equity_pct=mix.equity_pct + (pct if kind in {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL} else 0),
            debt_pct=mix.debt_pct + (pct if kind in {AssetType.DEBT, AssetType.CASH_EQUIVALENT} else 0),
            equity_domestic_pct=mix.equity_domestic_pct + (pct if kind == AssetType.EQUITY_DOMESTIC else 0),
        )
    return {sid: replace(mix, classified_pct=classified[sid]) for sid, mix in mixes.items()}


# The tax-class thresholds, in one place. Rule as the owner's CA (Pratik) stated it on 9 Dec 2026, mapped to the
# Income-tax Act as this code reads it (the CA confirms the mapping; see
# Docs/orchestration/2026-12-09-debt-tax-class-explained.md):
# - equity-oriented: about 65% or more in equity shares of Indian companies (the "equity oriented fund" test of
#   section 112A); only the domestic share counts, so a fund heavy in foreign shares does not qualify.
# - specified: a "specified mutual fund" under section 50AA as amended by the Finance (No. 2) Act 2024: more than
#   65% in debt and money-market instruments, or, for a fund of funds, 65% or more in such funds. Units bought on
#   or after 1 Apr 2023 are then taxed at slab rates; units bought earlier keep the older long-term rules. That
#   purchase-date split happens per lot in tax/classes.py lot_tax_class, not here.
# - anything in between is "hybrid".
EQUITY_ORIENTED_MIN_DOMESTIC_EQUITY_PCT = Decimal("65")
SPECIFIED_MIN_DEBT_PCT = Decimal("65")
# A holdings file may override a hybrid category's own tax class only when at least this share of NAV was read
# into a known asset class (LookThroughMix.coverage_pct). Why: debt_pct counts only rows typed debt or cash, so a
# partly read file (e.g. equity 20% + TREPS 4%, the bonds left as unrecognised OTHER rows) would otherwise
# "prove" a Conservative Hybrid is not 65% debt and under-tax units bought after 1 Apr 2023. 90% leaves room for
# net receivables, small derivative legs and rounding, yet no file missing its bond section can pass.
MIX_MIN_COVERAGE_PCT = Decimal("90")


def tax_class_from_mix(mix: LookThroughMix, *, fund_of_funds: bool) -> str:
    domestic = mix.equity_pct if mix.equity_domestic_pct is None else mix.equity_domestic_pct
    if mix.equity_pct >= EQUITY_ORIENTED_MIN_DOMESTIC_EQUITY_PCT:
        return "equity_oriented" if domestic >= EQUITY_ORIENTED_MIN_DOMESTIC_EQUITY_PCT else "hybrid"
    if mix.debt_pct > SPECIFIED_MIN_DEBT_PCT or (fund_of_funds and mix.debt_pct == SPECIFIED_MIN_DEBT_PCT):
        return "specified"
    return "hybrid"


_DEBT_CATEGORIES: dict[DebtType | None, tuple[str, ...]] = {
    DebtType.OVERNIGHT_LIQUID: ("Overnight Fund", "Liquid Fund"),
    DebtType.MONEY_MARKET: ("Money Market Fund", "Ultra Short Duration Fund"),
    DebtType.SHORT_TERM: (
        "Ultra Short to Short Term Fund", "Low Duration Fund", "Short Duration Fund",
        "Floater Fund", "Floating Interest Rates Fund", "Banking and PSU Fund",
    ),
    DebtType.MEDIUM_LONG: (
        "Corporate Bond Fund", "Medium Duration Fund", "Medium to Long Duration Fund",
        "Long Duration Fund", "Dynamic Bond",
    ),
    DebtType.GOVERNMENT: ("Gilt Fund", "10-year Constant Maturity Gilt Fund"),
    DebtType.CREDIT_RISK: ("Credit Risk Fund",),
    DebtType.FIXED_MATURITY: ("Fixed Term Plan", "Fixed Maturity Plans"),
    None: ("Sectoral Fund", "Sectoral Debt Fund", "Other Debt Scheme"),
}

_CATEGORY_RULES: dict[str, tuple[AssetClass, DebtType | None, str]] = {
    canonical_category(f"Debt Scheme - {category}"): (AssetClass.DEBT, debt_type, "specified")
    for debt_type, categories in _DEBT_CATEGORIES.items()
    for category in categories
}
_CATEGORY_RULES.update({
    canonical_category(f"Equity Scheme - {category}"): (AssetClass.EQUITY, None, "equity_oriented")
    for category in (
        "Contra Fund", "Dividend Yield Fund", "ELSS", "Flexi Cap Fund", "Focused Fund",
        "Large & Mid Cap Fund", "Large Cap Fund", "Mid Cap Fund", "Multi Cap Fund",
        "Sectoral/ Thematic", "Small Cap Fund", "Value Fund",
    )
})
_CATEGORY_RULES.update({
    "Hybrid Scheme - Arbitrage Fund": (AssetClass.ARBITRAGE, None, "equity_oriented"),
    "Hybrid Scheme - Equity Savings": (AssetClass.HYBRID, None, "equity_oriented"),
    "Hybrid Scheme - Aggressive Hybrid Fund": (AssetClass.HYBRID, None, "equity_oriented"),
    "Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage": (AssetClass.HYBRID, None, "equity_oriented"),
    # SEBI requires 75-90% debt here, so by the 65% debt test in tax_class_from_mix it is a specified mutual fund
    # (CA rule 9 Dec 2026). A written disclosure, when one is supplied, re-applies the test (_MIX_TAXED_HYBRIDS).
    "Hybrid Scheme - Conservative Hybrid Fund": (AssetClass.HYBRID, None, "specified"),
    "Hybrid Scheme - Balanced Hybrid Fund": (AssetClass.HYBRID, None, "hybrid"),
    "Hybrid Scheme - Multi Asset Allocation": (AssetClass.HYBRID, None, "hybrid"),
    "Index Funds - Debt Funds": (AssetClass.DEBT, DebtType.TARGET_MATURITY, "specified"),
    "Index Funds - Equity Funds": (AssetClass.EQUITY, None, "equity_oriented"),
    "Index Funds - Hybrid Fund": (AssetClass.HYBRID, None, "hybrid"),
    "Exchange Traded Funds (ETFs) - Debt ETF": (AssetClass.DEBT, None, "specified"),
    "Exchange Traded Funds (ETFs) - Equity ETF": (AssetClass.EQUITY, None, "equity_oriented"),
    "Exchange Traded Funds (ETFs) - Hybrid ETF": (AssetClass.HYBRID, None, "hybrid"),
    "Exchange Traded Funds (ETFs) - Gold ETF": (AssetClass.GOLD, None, "gold"),
    "Exchange Traded Funds (ETFs) - Silver ETF": (AssetClass.SILVER, None, "gold"),
    "Exchange Traded Funds (ETFs) - ETFs investing overseas": (AssetClass.OVERSEAS, None, "international"),
    "Other Scheme - Gold ETF": (AssetClass.GOLD, None, "gold"),
    "Other Scheme - FoF Overseas": (AssetClass.OVERSEAS, None, "international"),
    "Overseas Fund of Funds - Fund of Funds investing overseas": (AssetClass.OVERSEAS, None, "international"),
    "Other Scheme - Index Funds": (AssetClass.OTHER, None, "other"),
    "Other Scheme - Other ETFs": (AssetClass.OTHER, None, "other"),
    "Exchange Traded Funds (ETFs) - Other ETF": (AssetClass.OTHER, None, "other"),
    "Other Scheme - FoF Domestic": (AssetClass.OTHER, None, "fof"),
    "Fund of Funds Scheme (Domestic) - Fund of Funds Scheme (Domestic)": (AssetClass.OTHER, None, "fof"),
    "Solution Oriented Scheme - Children's Fund": (AssetClass.HYBRID, None, "hybrid"),
    "Children's Fund - Childrens' Fund": (AssetClass.HYBRID, None, "hybrid"),
    "Solution Oriented Scheme - Retirement Fund": (AssetClass.HYBRID, None, "hybrid"),
    "Gilt": (AssetClass.DEBT, DebtType.GOVERNMENT, "specified"),
    "Income": (AssetClass.DEBT, None, "specified"),
    "ELSS": (AssetClass.EQUITY, None, "equity_oriented"),
    "Growth": (AssetClass.EQUITY, None, "equity_oriented"),
    # Further pre-2018 AMFI scheme types that mfapi still returns for older schemes; the debt ones
    # ("Money Market", "Liquid", "Floating Rate"...) are caught by _DEBT_HEADING_WORDS below.
    "Balanced": (AssetClass.HYBRID, None, "hybrid"),
    "Gold ETFs": (AssetClass.GOLD, None, "gold"),
    "Other ETFs": (AssetClass.OTHER, None, "other"),
    "Fund of Funds": (AssetClass.OTHER, None, "fof"),
})
_CATEGORY_RULES.update({
    f"Life Cycle Funds - Life Cycle Fund with Maturity of {years} Years":
        (AssetClass.HYBRID, None, "hybrid")
    for years in (5, 10, 15, 30)
})

_GENERIC_CATEGORIES = {
    "Other Scheme - Index Funds", "Other Scheme - Other ETFs",
    "Exchange Traded Funds (ETFs) - Other ETF", "Other Scheme - FoF Domestic",
    "Fund of Funds Scheme (Domestic) - Fund of Funds Scheme (Domestic)",
    "Solution Oriented Scheme - Children's Fund", "Children's Fund - Childrens' Fund",
    "Solution Oriented Scheme - Retirement Fund", "Debt Scheme - Sectoral Fund",
    "Debt Scheme - Sectoral Debt Fund", "Debt Scheme - Other Debt Scheme",
    "Exchange Traded Funds (ETFs) - Debt ETF", "Income", "Balanced", "Other ETFs", "Fund of Funds",
    *(f"Life Cycle Funds - Life Cycle Fund with Maturity of {years} Years" for years in (5, 10, 15, 30)),
}
# Passive wrappers track one index, so an equity-heavy disclosure makes them equity funds, not hybrids.
_PASSIVE_CATEGORIES = {
    "Other Scheme - Index Funds", "Other Scheme - Other ETFs", "Exchange Traded Funds (ETFs) - Other ETF", "Other ETFs",
}
# Hybrid categories without an equity-oriented SEBI mandate: a written disclosure decides their tax class.
_MIX_TAXED_HYBRIDS = {
    "Hybrid Scheme - Conservative Hybrid Fund", "Hybrid Scheme - Balanced Hybrid Fund",
    "Hybrid Scheme - Multi Asset Allocation", "Index Funds - Hybrid Fund", "Exchange Traded Funds (ETFs) - Hybrid ETF",
}
# Headings that carry no class at all (casparser writes "N/A" for a fund missing from its ISIN master): the name
# decides, then a disclosure, without a daily CLASS_UNKNOWN_HEADING alert.
_NO_CLASS_HEADINGS = {"n/a", "na"}
# A heading outside the table that plainly names a debt type, bare (old AMFI types such as "Money Market") or under
# a debt prefix (e.g. "Debt Scheme - Gilt Fund with 10 year constant duration"). First match wins.
_DEBT_HEADING_WORDS: tuple[tuple[re.Pattern[str], DebtType], ...] = (
    (re.compile(r"\bultra short (?:to|-) short\b"), DebtType.SHORT_TERM),
    (re.compile(r"\b(?:overnight|liquid)\b"), DebtType.OVERNIGHT_LIQUID),
    (re.compile(r"\b(?:money market|ultra short)\b"), DebtType.MONEY_MARKET),
    (re.compile(r"\btarget maturity\b"), DebtType.TARGET_MATURITY),
    (re.compile(r"\b(?:fixed (?:maturity|term)|fmp|interval)\b"), DebtType.FIXED_MATURITY),
    (re.compile(r"\bcredit risk\b"), DebtType.CREDIT_RISK),
    (re.compile(r"\b(?:gilt|g-sec|gsec|government|constant (?:maturity|duration))\b"), DebtType.GOVERNMENT),
    (re.compile(r"\b(?:low duration|short (?:term|duration)|floater|floating|banking (?:and|&) psu)\b"),
     DebtType.SHORT_TERM),
    (re.compile(r"\b(?:corporate bond|medium(?: to long)? (?:duration|term)|medium|long (?:duration|term)"
                r"|dynamic (?:bond|term))\b"), DebtType.MEDIUM_LONG),
)
# A bare heading (no "Debt Scheme - " prefix) has nothing else saying it is debt, so these matched words are too
# vague on their own ("Long Term" could be an equity plan, "Interval Fund" an equity interval scheme, "Government
# Securities" a heading of anything): they count only beside a debt word. A bare heading that names a SEBI debt
# type outright ("Money Market", "Liquid", "Overnight", "Gilt Fund", "Floater", "Medium Duration") still matches;
# anything else falls through to Other with the CLASS_UNKNOWN_HEADING alert.
_BARE_AMBIGUOUS_DEBT_WORDS = frozenset({
    "interval", "government", "short term", "long term", "medium", "medium term", "medium to long term",
    "dynamic term",
})
_BARE_DEBT_WORD = re.compile(r"\b(?:debt|bonds?|income|gilt)\b")
_FIXED_MATURITY_NAME = re.compile(r"\b(?:fmp|series)\b", re.IGNORECASE)

# Shared name rules for the category and scenario projections.
_SILVER = re.compile(r"\bsilver\b")
_GOLD = re.compile(r"\bgold\b")
_OVERSEAS = re.compile(
    r"\b(nasdaq|s&p|hang seng|msci|nyse|fang\+?|global|world|international|overseas|china|japan|taiwan|us|asia|europe|developed markets?|emerging markets?)\b"
)
_DEBT_SHORT = re.compile(r"\b(liquid|overnight|1d rate|money market|arbitrage)\b")
_DEBT = re.compile(r"\b(gilt|g-sec|gsec|sdl|bonds?|crisil ibx|ibx|target maturity|t-bill|treasury|debt)\b")
_EQUITY_HINT = re.compile(r"\b(equity|nifty\w*|bse|sensex|etf)\b")
# An Indian equity index named outright; AMFI glues some ("NIFTY50", "Nifty200", "NiftyIT").
_EQUITY_INDEX = re.compile(r"\b(?:nifty\w*|sensex|bse)\b|\bmsci\s+india\b")
# Debt words specific enough to decide before a disclosure ("debt" and "income" alone are not: "Income Plan").
_DEBT_INDEX = re.compile(r"\b(?:bonds?|crisil[ -]ibx|ibx|t-bill|treasury)\b")
_HYBRID = re.compile(r"\b(multi asset|multi-asset|balanced|hybrid|asset allocation)\b")
_TARGET_MATURITY = re.compile(r"\b(?:target maturity|crisil[ -]ibx|ibx|bharat bond)\b")
_GOVERNMENT = re.compile(r"\b(?:gilt|g-sec|gsec|sdl|treasury|t-bill)\b")
_INCOME = re.compile(r"\bincome\b")
_ARBITRAGE = re.compile(r"\barbitrage\b")
_FOF = re.compile(r"\b(?:fof|fund of funds)\b")
_ETF_OR_INDEX_NAME = re.compile(r"\b(?:etfs?|index)\b|\b(?:nifty\w*|sensex|bse)\b")
_COARSE_CATEGORIES = {"", "debt", "equity", "unclassified"}
_PLAN_CATEGORIES = {
    "Solution Oriented Scheme - Children's Fund", "Children's Fund - Childrens' Fund",
    "Solution Oriented Scheme - Retirement Fund",
    *(f"Life Cycle Funds - Life Cycle Fund with Maturity of {years} Years" for years in (5, 10, 15, 30)),
}


def _classify_name(heading: str, scheme_name: str) -> tuple[FundClass, bool]:
    """Classify from the fund's name; the flag says whether the name clearly names the asset.

    A clear name (an index such as Nifty, Sensex, S&P or Nasdaq; gilt, G-Sec, SDL, a bond index, liquid, gold,
    silver) decides before a written disclosure; a vague one ("Income Plan", "Equity Plan", "Hybrid") does not
    (owner and CA decision, 9 Dec 2026).
    """
    name = " ".join(scheme_name.lower().split())
    name = re.sub(r"\b1d[ -]+rate\b", "1d rate", name)
    is_fof = bool(_FOF.search(heading.lower()) or _FOF.search(name))
    # "MSCI India" and "S&P BSE" indices are Indian equity, not overseas.
    overseas_name = re.sub(r"\bmsci\s+india(?:\s+domestic\s*&\s*world)?\b|\bs&p\s+bse\b", "", name)
    clear = True
    if is_fof and _ARBITRAGE.search(name) and (_DEBT.search(name) or _INCOME.search(name)):
        # The name cannot tell us the relative debt/arbitrage weights.
        rule, clear = (AssetClass.DEBT, None, "fof"), False
    elif _SILVER.search(name):
        rule = (AssetClass.SILVER, None, "gold")
    elif _GOLD.search(name):
        rule = (AssetClass.GOLD, None, "gold")
    elif _OVERSEAS.search(overseas_name):
        rule = (AssetClass.OVERSEAS, None, "international")
    elif _TARGET_MATURITY.search(name):
        rule = (AssetClass.DEBT, DebtType.TARGET_MATURITY, "specified")
    elif _ARBITRAGE.search(name):
        rule, clear = (AssetClass.ARBITRAGE, None, "equity_oriented"), False
    elif _DEBT_SHORT.search(name):
        debt_type = DebtType.MONEY_MARKET if "money market" in name else DebtType.OVERNIGHT_LIQUID
        rule = (AssetClass.DEBT, debt_type, "specified")
    elif _FIXED_MATURITY_NAME.search(name) and ("fmp" in name or _INCOME.search(name) or _DEBT.search(name)):
        rule = (AssetClass.DEBT, DebtType.FIXED_MATURITY, "specified")
    elif _GOVERNMENT.search(name):
        rule = (AssetClass.DEBT, DebtType.GOVERNMENT, "specified")
    elif _DEBT.search(name) or _INCOME.search(name):
        debt_type = DebtType.TARGET_MATURITY if "index" in name or heading == "Other Scheme - Index Funds" else None
        rule, clear = (AssetClass.DEBT, debt_type, "specified"), bool(_DEBT_INDEX.search(name))
    elif heading in _PLAN_CATEGORIES:
        tax_class = "equity_oriented" if _EQUITY_HINT.search(name) else "hybrid"
        rule, clear = (AssetClass.HYBRID, None, tax_class), False
    elif _HYBRID.search(name):
        rule, clear = (AssetClass.HYBRID, None, "hybrid"), False
    elif _EQUITY_HINT.search(name) or _EQUITY_INDEX.search(name):
        rule, clear = (AssetClass.EQUITY, None, "equity_oriented"), bool(_EQUITY_INDEX.search(name))
    elif heading in _GENERIC_CATEGORIES:
        rule, clear = _CATEGORY_RULES[heading], False
    else:
        rule, clear = (AssetClass.OTHER, None, "fof" if is_fof else "other"), False
    if heading == "Fund of Funds" and rule[2] == "equity_oriented" and not _ETF_OR_INDEX_NAME.search(name):
        # Section 112A: a fund of funds is equity-oriented only if 90%+ sits in listed ETFs that are themselves
        # equity-oriented; a FoF of active equity funds is not. Under this old bare heading the name is the only
        # hint, so without an ETF or index in it the asset class stays equity but the tax class stays "fof" (what
        # tax returned before this heading had a rule). The modern "FoF Domestic" headings are not changed here.
        rule = (rule[0], rule[1], "fof")
    return FundClass(*rule, ClassSource.NAME, True), clear


def _classify_by_mix(heading: str, mix: LookThroughMix) -> FundClass:
    tax_class = tax_class_from_mix(mix, fund_of_funds=bool(_FOF.search(heading.lower())))
    if tax_class == "specified":
        asset_class = AssetClass.DEBT
    elif heading in _PASSIVE_CATEGORIES and mix.equity_pct >= EQUITY_ORIENTED_MIN_DOMESTIC_EQUITY_PCT:
        # An index fund or ETF that is mostly shares tracks an equity index: Indian, or overseas when the
        # domestic share is under the equity-oriented line.
        asset_class = AssetClass.EQUITY if tax_class == "equity_oriented" else AssetClass.OVERSEAS
        tax_class = tax_class if tax_class == "equity_oriented" else "international"
    else:
        asset_class = AssetClass.HYBRID
    return FundClass(asset_class, None, tax_class, ClassSource.LOOK_THROUGH, False)


def _classify_debt_heading(heading: str) -> FundClass | None:
    prefix, sep, _ = heading.partition(" - ")
    if sep and prefix != "Debt Scheme":
        return None
    text = heading.lower()
    vague_ok = bool(sep) or _BARE_DEBT_WORD.search(text) is not None
    for pattern, debt_type in _DEBT_HEADING_WORDS:
        found = pattern.search(text)
        if found and (vague_ok or found.group(0) not in _BARE_AMBIGUOUS_DEBT_WORDS):
            return FundClass(AssetClass.DEBT, debt_type, "specified", ClassSource.CATEGORY, True)
    return None


def _classify_fund(
    sebi_category: str | None,
    scheme_name: str = "",
    *,
    mix: LookThroughMix | None = None,
    override: FundClass | None = None,
) -> FundClass:
    """Use specific category rules; for generic headings a clear name, then a disclosure, then a vague name."""
    heading = canonical_category(sebi_category or "")
    no_class = heading.lower() in _NO_CLASS_HEADINGS
    by_name = None
    if scheme_name.strip() and (heading in _GENERIC_CATEGORIES or heading.lower() in _COARSE_CATEGORIES or no_class):
        by_name, clear = _classify_name(heading, scheme_name)
        if clear:
            return by_name
    if mix is not None and (heading in _GENERIC_CATEGORIES or no_class):
        return _classify_by_mix(heading, mix)
    if by_name is not None:
        return by_name
    if no_class:
        return FundClass(AssetClass.OTHER, None, "other", ClassSource.NAME, True)
    rule = _CATEGORY_RULES.get(heading)
    if rule is None:
        by_heading = _classify_debt_heading(heading)
        if by_heading is not None:
            return by_heading
        logger.warning("CLASS_UNKNOWN_HEADING heading=%r", sebi_category)
        return FundClass(AssetClass.OTHER, None, "other", ClassSource.UNKNOWN_HEADING, True)
    asset_class, debt_type, tax_class = rule
    if mix is not None and heading in _MIX_TAXED_HYBRIDS and mix.coverage_pct >= MIX_MIN_COVERAGE_PCT:
        # The asset class stays the category's; only the tax class follows the disclosure (one rule, above), and
        # only from a file read well enough to trust (MIX_MIN_COVERAGE_PCT); otherwise the category's class stays.
        tax_class = tax_class_from_mix(mix, fund_of_funds=False)
    if heading == "Income" and _FIXED_MATURITY_NAME.search(scheme_name):
        return FundClass(AssetClass.DEBT, DebtType.FIXED_MATURITY, tax_class, ClassSource.NAME, True)
    return FundClass(asset_class, debt_type, tax_class, ClassSource.CATEGORY, heading in _GENERIC_CATEGORIES)


def _legacy_heading_fallback(fc: FundClass, sebi_category: str | None) -> FundClass:
    """Keep legacy keyword compatibility outside the strict classifier."""
    heading = (sebi_category or "").lower()
    # A coarse legacy heading ("Equity") whose fund name gave no hint is classified Other by name; treat it like an
    # unknown heading here so the heading keyword still decides, as it does when no name is supplied.
    name_gave_nothing = (fc.source is ClassSource.NAME and fc.asset_class is AssetClass.OTHER
                         and heading in _COARSE_CATEGORIES and heading not in {"", "unclassified"})
    if fc.source is not ClassSource.UNKNOWN_HEADING and not name_gave_nothing:
        return fc
    if "equity" in heading:
        rule = (AssetClass.EQUITY, None, "equity_oriented")
    elif any(marker in heading for marker in ("debt", "income", "liquid", "money market")):
        rule = (AssetClass.DEBT, None, "specified")
    elif "hybrid" in heading:
        rule = (AssetClass.HYBRID, None, "hybrid")
    else:
        return fc
    return replace(fc, asset_class=rule[0], debt_type=rule[1], tax_class=rule[2], low_confidence=True)


def legacy_bucket(fc: FundClass, sebi_category: str | None = None) -> Literal["Equity", "Debt", "Hybrid", "Other"]:
    if fc.asset_class is AssetClass.EQUITY:
        return "Equity"
    if fc.asset_class is AssetClass.DEBT:
        return "Debt"
    if fc.asset_class in {AssetClass.HYBRID, AssetClass.ARBITRAGE}:
        return "Hybrid"
    return "Other"


def scenario_bucket(fc: FundClass, sebi_category: str | None = None) -> str:
    if fc.scenario_class is not None:
        return fc.scenario_class
    fc = _legacy_heading_fallback(fc, sebi_category)
    heading = (sebi_category or "").lower()
    if fc.source is ClassSource.UNKNOWN_HEADING and "gold" in heading:
        return "Gold"
    if fc.source is ClassSource.UNKNOWN_HEADING and fc.asset_class is AssetClass.EQUITY and any(
        marker in heading for marker in ("etf", "index fund", "fund of funds", "fof")
    ):
        return "Index/ETF"
    if fc.asset_class is AssetClass.ARBITRAGE:
        return "Debt-short"
    if fc.asset_class is AssetClass.DEBT:
        return "Debt-short" if fc.debt_type in {
            DebtType.OVERNIGHT_LIQUID, DebtType.MONEY_MARKET, DebtType.SHORT_TERM,
        } else "Debt-long"
    return {
        AssetClass.EQUITY: "Equity", AssetClass.HYBRID: "Hybrid",
        AssetClass.GOLD: "Gold", AssetClass.SILVER: "Silver",
        AssetClass.OVERSEAS: "Overseas", AssetClass.OTHER: "Other",
    }[fc.asset_class]


def classify_fund(
    sebi_category: str | None,
    scheme_name: str = "",
    *,
    mix: LookThroughMix | None = None,
    override: FundClass | None = None,
) -> FundClass:
    if override is not None:
        return replace(override, source=ClassSource.OVERRIDE)
    fc = _classify_fund(sebi_category, scheme_name, mix=mix, override=override)
    heading = canonical_category(sebi_category or "").lower()
    # Preserve the scenario's overseas decision independently of the category.
    name = scheme_name.lower()
    overseas_name = re.sub(r"\bmsci\s+india(?:\s+domestic\s*&\s*world)?\b|\bs&p\s+bse\b", "", name)
    wrappers = ("etf", "index fund", "fund of funds", "fof")
    if "arbitrage" not in heading and (
        _OVERSEAS.search(overseas_name)
        or (any(marker in heading for marker in wrappers) and "overseas" in heading)
    ):
        return replace(fc, scenario_class="Overseas")
    # Generic passive wrappers retain the scenario's default equity projection.
    if fc.asset_class is AssetClass.OTHER and heading in {
        "other scheme - index funds", "other scheme - other etfs",
        "exchange traded funds (etfs) - other etf",
    }:
        return replace(fc, scenario_class="Index/ETF")
    # The legacy scenario contract distinguishes wrappers and duration headings
    # more finely than AssetClass / DebtType. Carry that projection with the class.
    if fc.asset_class is AssetClass.EQUITY and any(
        marker in heading for marker in ("etf", "index fund", "fund of funds", "fof")
    ):
        return replace(fc, scenario_class="Index/ETF")
    if fc.asset_class is AssetClass.DEBT and fc.source is ClassSource.CATEGORY:
        short = any(marker in heading for marker in (
            "liquid", "overnight", "money market", "ultra short",
        ))
        return replace(fc, scenario_class="Debt-short" if short else "Debt-long")
    return fc
