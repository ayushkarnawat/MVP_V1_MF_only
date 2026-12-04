"""Shared category rules for fund asset class, debt type and tax class."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from enum import StrEnum

from app.services.analytics.scheme_universe import canonical_category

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
    DebtType.FIXED_MATURITY: ("Fixed Term Plan",),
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


def classify_fund(
    sebi_category: str | None,
    scheme_name: str = "",
    *,
    mix: LookThroughMix | None = None,
    override: FundClass | None = None,
) -> FundClass:
    """Return category rules; name fallback and look-through follow in P0 Tasks 3/4."""
    heading = canonical_category(sebi_category or "")
    rule = _CATEGORY_RULES.get(heading)
    if rule is None:
        logger.warning("CLASS_UNKNOWN_HEADING heading=%r", sebi_category)
        return FundClass(AssetClass.OTHER, None, "other", ClassSource.UNKNOWN_HEADING, True)
    asset_class, debt_type, tax_class = rule
    if heading == "Income" and _FIXED_MATURITY_NAME.search(scheme_name):
        return FundClass(AssetClass.DEBT, DebtType.FIXED_MATURITY, tax_class, ClassSource.NAME, True)
    return FundClass(asset_class, debt_type, tax_class, ClassSource.CATEGORY, heading in _GENERIC_CATEGORIES)
