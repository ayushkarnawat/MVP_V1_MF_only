"""Explore groups, with explicit AMFI spelling aliases."""
import re
from collections.abc import Sequence
from dataclasses import dataclass

from app.services.fund_classification import is_life_cycle


@dataclass(frozen=True)
class CategoryGroup:
    key: str
    name: str
    categories: tuple[str, ...]


CATEGORY_GROUPS: Sequence[CategoryGroup] = (
    CategoryGroup("equity", "Equity", (
        "Large Cap", "Large & Mid Cap", "Mid Cap", "Small Cap", "Multi Cap", "Flexi Cap",
        "Focused", "Value", "Contra", "Dividend Yield", "ELSS", "Sectoral/Thematic")),
    CategoryGroup("hybrid", "Hybrid", (
        "Conservative Hybrid", "Balanced Hybrid", "Aggressive Hybrid",
        "Dynamic Asset Allocation / Balanced Advantage", "Multi Asset Allocation", "Arbitrage",
        "Equity Savings", "Retirement", "Children's")),
    CategoryGroup("life_cycle", "Life Cycle", ("Life Cycle",)),
    CategoryGroup("debt", "Debt", (
        "Overnight", "Liquid", "Ultra Short Duration", "Low Duration", "Money Market",
        "Short Duration", "Medium Duration", "Medium to Long Duration", "Long Duration",
        "Dynamic Bond", "Corporate Bond", "Credit Risk", "Banking & PSU", "Gilt",
        "Gilt with 10-year constant duration", "Floater")),
    CategoryGroup("index_etfs", "Index & ETFs", ("Index Funds", "Other ETFs")),
    CategoryGroup("international", "International", ("Fund of Funds (Overseas)",)),
    CategoryGroup("gold_silver", "Gold & Silver", ("Gold ETFs", "Silver ETFs")),
    CategoryGroup("fund_of_funds", "Fund of Funds", ("Fund of Funds (Domestic)",)),
)


def _normalise(raw: str) -> str:
    raw = re.sub(r"^(?:equity|hybrid|debt|other|solution oriented)\s+schemes?\s*-\s*", "", raw, flags=re.I)
    raw = raw.lower().replace("&", " and ").replace("'", "").replace("’", "")
    raw = " ".join(re.sub(r"[^a-z0-9]+", " ", raw).split())
    return re.sub(r" fund$", "", raw)


_GROUP_BY_CATEGORY = {_normalise(category): group.key for group in CATEGORY_GROUPS for category in group.categories}
_ALIASES = {
    "sectoral thematic": "equity", "sectoral thematic funds": "equity", "sectoral": "equity", "thematic": "equity",
    "elss tax saver": "equity",
    "dynamic asset allocation or balanced advantage": "hybrid",
    "balanced advantage fund dynamic asset allocation": "hybrid",
    "gilt fund with 10 year constant duration": "debt", "banking and psu debt": "debt",
    "floating interest rates": "debt", "ultra short to short term": "debt",
    "ultra short term": "debt", "short term": "debt", "medium term": "debt",
    "medium to long term": "debt", "long term": "debt", "dynamic term": "debt",
    "fofs overseas": "international", "fofs domestic": "fund_of_funds",
    "fof overseas": "international", "fof domestic": "fund_of_funds",
    "gold etf": "gold_silver", "silver etf": "gold_silver",
    "10 year constant maturity gilt": "debt",
}
_ALIASES.update({
    _normalise(raw): group
    for group, spellings in (
        ("index_etfs", (
            "Index Funds - Debt Funds", "Index Funds - Equity Funds", "Index Funds - Hybrid Fund",
            "Exchange Traded Funds (ETFs) - Debt ETF", "Exchange Traded Funds (ETFs) - Equity ETF",
            "Exchange Traded Funds (ETFs) - Hybrid ETF", "Exchange Traded Funds (ETFs) - Other ETF")),
        ("gold_silver", ("Exchange Traded Funds (ETFs) - Gold ETF", "Exchange Traded Funds (ETFs) - Silver ETF")),
        ("international", (
            "Exchange Traded Funds (ETFs) - ETFs investing overseas",
            "Overseas Fund of Funds - Fund of Funds investing overseas")),
        ("fund_of_funds", ("Fund of Funds Scheme (Domestic) - Fund of Funds Scheme (Domestic)",)),
        ("hybrid", ("Children's Fund - Childrens' Fund",)),
    )
    for raw in spellings
})


def group_for(category: str | None, name: str = "", benchmark: str | None = None) -> str:
    if is_life_cycle(category or ""):
        return "life_cycle"
    key = _normalise(category or "")
    group = _GROUP_BY_CATEGORY.get(key, _ALIASES.get(key, "other"))
    evidence = re.sub(r"[_-]+", " ", f"{name} {benchmark or ''}").lower()
    if group in ("index_etfs", "fund_of_funds"):
        if re.search(r"\b(?:overseas|international|foreign|nasdaq|china|hang\s+seng|nikkei|fang(?=\+)|msci\s+(?:world|acwi|eafe|emerging)|s\s*(?:&|and)\s*p\s*500|global|usa?)\b", evidence):
            return "international"
        if re.search(r"\b(?:gold|silver)\b", evidence) and not re.search(r"\b(?:equity|multi asset)\b", evidence):
            return "gold_silver"
    return group
