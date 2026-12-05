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
    for sid, as_of, kind, pct in rows:
        if pct is None or pct <= 0 or kind not in {
            AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL,
            AssetType.DEBT, AssetType.CASH_EQUIVALENT,
        }:
            continue
        mix = mixes.get(sid, LookThroughMix(Decimal('0'), Decimal('0'), Decimal('0'), as_of, Decimal('0')))
        mixes[sid] = replace(
            mix,
            equity_pct=mix.equity_pct + (pct if kind in {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL} else 0),
            debt_pct=mix.debt_pct + (pct if kind in {AssetType.DEBT, AssetType.CASH_EQUIVALENT} else 0),
            equity_domestic_pct=mix.equity_domestic_pct + (pct if kind == AssetType.EQUITY_DOMESTIC else 0),
        )
    return mixes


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
    "Hybrid Scheme - Conservative Hybrid Fund": (AssetClass.HYBRID, None, "hybrid"),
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
    "Exchange Traded Funds (ETFs) - Debt ETF", "Income",
    *(f"Life Cycle Funds - Life Cycle Fund with Maturity of {years} Years" for years in (5, 10, 15, 30)),
}
_FIXED_MATURITY_NAME = re.compile(r"\b(?:fmp|series)\b", re.IGNORECASE)

# Shared name rules for the category and scenario projections.
_SILVER = re.compile(r"\bsilver\b")
_GOLD = re.compile(r"\bgold\b")
_OVERSEAS = re.compile(
    r"\b(nasdaq|s&p|hang seng|msci|nyse|fang\+?|global|world|international|overseas|china|japan|taiwan|us|asia|europe|developed markets?|emerging markets?)\b"
)
_DEBT_SHORT = re.compile(r"\b(liquid|overnight|1d rate|money market|arbitrage)\b")
_DEBT = re.compile(r"\b(gilt|g-sec|gsec|sdl|bonds?|crisil ibx|ibx|target maturity|t-bill|treasury|debt)\b")
_EQUITY_HINT = re.compile(r"\b(equity|nifty|bse|sensex|etf)\b")
_HYBRID = re.compile(r"\b(multi asset|multi-asset|balanced|hybrid|asset allocation)\b")
_TARGET_MATURITY = re.compile(r"\b(?:target maturity|crisil[ -]ibx|ibx|bharat bond)\b")
_GOVERNMENT = re.compile(r"\b(?:gilt|g-sec|gsec|sdl|treasury|t-bill)\b")
_INCOME = re.compile(r"\bincome\b")
_ARBITRAGE = re.compile(r"\barbitrage\b")
_FOF = re.compile(r"\b(?:fof|fund of funds)\b")
_COARSE_CATEGORIES = {"", "debt", "equity", "unclassified"}
_PLAN_CATEGORIES = {
    "Solution Oriented Scheme - Children's Fund", "Children's Fund - Childrens' Fund",
    "Solution Oriented Scheme - Retirement Fund",
    *(f"Life Cycle Funds - Life Cycle Fund with Maturity of {years} Years" for years in (5, 10, 15, 30)),
}


def _classify_name(heading: str, scheme_name: str) -> FundClass:
    name = " ".join(scheme_name.lower().split())
    name = re.sub(r"\b1d[ -]+rate\b", "1d rate", name)
    is_fof = bool(_FOF.search(heading.lower()) or _FOF.search(name))
    overseas_name = re.sub(r"\bmsci\s+india(?:\s+domestic\s*&\s*world)?\b", "", name)
    if is_fof and _ARBITRAGE.search(name) and (_DEBT.search(name) or _INCOME.search(name)):
        # The name cannot tell us the relative debt/arbitrage weights.
        rule = (AssetClass.DEBT, None, "fof")
    elif _SILVER.search(name):
        rule = (AssetClass.SILVER, None, "gold")
    elif _GOLD.search(name):
        rule = (AssetClass.GOLD, None, "gold")
    elif _OVERSEAS.search(overseas_name):
        rule = (AssetClass.OVERSEAS, None, "international")
    elif _TARGET_MATURITY.search(name):
        rule = (AssetClass.DEBT, DebtType.TARGET_MATURITY, "specified")
    elif _ARBITRAGE.search(name):
        rule = (AssetClass.ARBITRAGE, None, "equity_oriented")
    elif _DEBT_SHORT.search(name):
        debt_type = DebtType.MONEY_MARKET if "money market" in name else DebtType.OVERNIGHT_LIQUID
        rule = (AssetClass.DEBT, debt_type, "specified")
    elif _FIXED_MATURITY_NAME.search(name) and ("fmp" in name or _INCOME.search(name) or _DEBT.search(name)):
        rule = (AssetClass.DEBT, DebtType.FIXED_MATURITY, "specified")
    elif _GOVERNMENT.search(name):
        rule = (AssetClass.DEBT, DebtType.GOVERNMENT, "specified")
    elif _DEBT.search(name) or _INCOME.search(name):
        debt_type = DebtType.TARGET_MATURITY if "index" in name or heading == "Other Scheme - Index Funds" else None
        rule = (AssetClass.DEBT, debt_type, "specified")
    elif heading in _PLAN_CATEGORIES:
        tax_class = "equity_oriented" if _EQUITY_HINT.search(name) else "hybrid"
        rule = (AssetClass.HYBRID, None, tax_class)
    elif _HYBRID.search(name):
        rule = (AssetClass.HYBRID, None, "hybrid")
    elif _EQUITY_HINT.search(name) or re.search(r"\bmsci\s+india\b", name):
        rule = (AssetClass.EQUITY, None, "equity_oriented")
    elif heading in _GENERIC_CATEGORIES:
        rule = _CATEGORY_RULES[heading]
    else:
        rule = (AssetClass.OTHER, None, "fof" if is_fof else "other")
    return FundClass(*rule, ClassSource.NAME, True)


def _classify_fund(
    sebi_category: str | None,
    scheme_name: str = "",
    *,
    mix: LookThroughMix | None = None,
    override: FundClass | None = None,
) -> FundClass:
    """Use specific category rules, or a low-confidence name answer for generic funds."""
    heading = canonical_category(sebi_category or "")
    if mix is not None and heading in _GENERIC_CATEGORIES:
        if mix.equity_pct >= Decimal("65"):
            domestic = mix.equity_pct if mix.equity_domestic_pct is None else mix.equity_domestic_pct
            rule = (AssetClass.HYBRID, None, "equity_oriented" if domestic >= Decimal("65") else "hybrid")
        elif mix.debt_pct > Decimal("65") or (mix.debt_pct == Decimal("65") and _FOF.search(heading.lower())):
            # A fund of funds is specified from 65% debt, an ordinary fund only above it (tax/classes.py agrees).
            rule = (AssetClass.DEBT, None, "specified")
        else:
            rule = (AssetClass.HYBRID, None, "hybrid")
        return FundClass(*rule, ClassSource.LOOK_THROUGH, False)
    if scheme_name.strip() and (heading in _GENERIC_CATEGORIES or heading.lower() in _COARSE_CATEGORIES):
        return _classify_name(heading, scheme_name)
    rule = _CATEGORY_RULES.get(heading)
    if rule is None:
        logger.warning("CLASS_UNKNOWN_HEADING heading=%r", sebi_category)
        return FundClass(AssetClass.OTHER, None, "other", ClassSource.UNKNOWN_HEADING, True)
    asset_class, debt_type, tax_class = rule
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
    overseas_name = re.sub(r"\bmsci\s+india(?:\s+domestic\s*&\s*world)?\b", "", name)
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
