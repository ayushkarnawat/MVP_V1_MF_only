from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import Field

from app.services.dashboard.portfolio_schemas import PortfolioDecimal
from app.services.home.schemas import Envelope, HomeModel, MemberOut
from app.services.dashboard.synopsis_schemas import AssetMixOut, CountFigures, FigureBasis, LargestFundOut, MemberShareOut, RankedOut, SmallHoldingsOut
from app.services.freshness_schemas import FreshnessRowOut


class LargestHoldingOut(HomeModel):
    scheme_id: str
    fund_name: str
    amc_name: str
    value: PortfolioDecimal
    pct_of_portfolio: PortfolioDecimal


class FundSpreadOut(HomeModel):
    fund_count: int
    amc_count: int


class PlanSplitEntryOut(HomeModel):
    value: PortfolioDecimal
    pct: PortfolioDecimal


class PlanSplitOut(HomeModel):
    direct: PlanSplitEntryOut
    regular: PlanSplitEntryOut
    unclassified: PlanSplitEntryOut


class LargestAmcOut(HomeModel):
    amc_name: str
    value: PortfolioDecimal
    pct_of_portfolio: PortfolioDecimal
    fund_count: int


class SipInsightOut(HomeModel):
    active_count: int
    monthly_total: PortfolioDecimal


class InsightsOut(HomeModel):
    largest_holding: LargestHoldingOut | None
    spread: FundSpreadOut  # {0, 0} when empty
    plan_split: PlanSplitOut | None
    largest_amc: LargestAmcOut | None
    sips: SipInsightOut  # always present


class SourceGroupOut(HomeModel):
    source: Literal["cas", "mfcentral"]
    member_names: list[str]
    as_of: date


class StaleMemberOut(HomeModel):
    member_id: str
    name: str
    days: int
    last_date: date


class TopStocksOut(FigureBasis):
    items: list[RankedOut]
    coverage_pct: PortfolioDecimal
    coverage_low: bool
    unpublished_fund_count: int


class SynopsisOut(CountFigures):
    top_amcs: list[RankedOut]
    top_stocks: TopStocksOut | None
    largest_fund: LargestFundOut | None
    asset_mix: AssetMixOut
    member_shares: list[MemberShareOut]
    selected_member_id: str | None
    small_holdings: SmallHoldingsOut
    sources: list[SourceGroupOut]
    stale: list[StaleMemberOut]
    plan_split: PlanSplitOut | None
    sips: SipInsightOut


class PortfolioInsightsResponse(Envelope):
    freshness: list[FreshnessRowOut] = Field(default_factory=list)
    # The household's members in created order in aggregate scope, null in member scope.
    members: list[MemberOut] | None
    total_value: PortfolioDecimal  # the denominator (C88), "0.00" when empty
    empty: bool
    empty_reason: Literal["no_holdings", "no_prices"] | None
    insights: InsightsOut
    synopsis: SynopsisOut | None = None
