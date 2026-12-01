from datetime import date
from typing import Literal

from app.services.dashboard.portfolio_schemas import PortfolioDecimal
from app.services.home.schemas import HomeModel


class FigureBasis(HomeModel):
    method: str
    source: Literal["holdings", "disclosures"]
    as_of: date | None


class CountFigure(FigureBasis):
    value: int


class CountFigures(HomeModel):
    unique_funds: CountFigure
    folio_count: CountFigure
    fund_house_count: CountFigure
    member_count: CountFigure


class RankedOut(FigureBasis):
    name: str
    value: PortfolioDecimal
    pct: PortfolioDecimal
    bar_pct: PortfolioDecimal


class FundWeightOut(FigureBasis):
    scheme_id: str
    fund_name: str
    value: PortfolioDecimal
    pct: PortfolioDecimal
    member_names: list[str]


class LargestFundOut(FundWeightOut):
    folio_count: int
    is_only_fund: bool


class SmallHoldingsOut(FigureBasis):
    line_pct: PortfolioDecimal
    items: list[FundWeightOut]
    weights: list[FundWeightOut]
    smallest: FundWeightOut | None
    total_value: PortfolioDecimal
    total_pct: PortfolioDecimal


class MemberShareOut(FigureBasis):
    member_id: str
    name: str
    value: PortfolioDecimal
    pct: PortfolioDecimal
    selected: bool


class AssetMixItemOut(FigureBasis):
    key: Literal["equity", "debt", "gold", "others"]
    value: PortfolioDecimal
    pct: PortfolioDecimal


class AssetMixOut(FigureBasis):
    items: list[AssetMixItemOut]
