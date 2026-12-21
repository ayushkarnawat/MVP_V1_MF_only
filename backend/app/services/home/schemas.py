from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

from app.services.dashboard.schemas import NotCountedFund


PlainDecimal = Annotated[
    Decimal,
    PlainSerializer(lambda value: format(value, "f"), return_type=str, when_used="json"),
]
HomeBenchmark = Literal[
    "nifty_50", "nifty_500", "nifty_largemidcap_250", "nifty_midcap_150",
    "nifty_smallcap_250",
]


class HomeModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MissingFund(HomeModel):
    scheme_id: str
    name: str


class Envelope(HomeModel):
    not_counted: list[NotCountedFund] = Field(default_factory=list)
    scope: Literal["aggregate", "member"]
    member_id: str | None
    nav_as_of: date | None
    partial: bool
    missing_funds: list[MissingFund]
    computed_at: datetime


class MemberOut(HomeModel):
    id: str
    name: str
    has_data: bool


class SummaryResponse(Envelope):
    display_name: str
    greeting: Literal["morning", "afternoon", "evening"]
    scope_label: str
    change_amount: PlainDecimal
    change_pct: PlainDecimal | None
    direction: Literal["up", "down", "flat"]
    status_phrase: str
    since_label: str
    since_date: date | None
    top_contributor: str | None
    top_contributor_scheme_id: str | None = None
    members_connected: int
    members_total: int
    data_line: str | None
    has_holdings: bool
    total_value: PlainDecimal
    members: list[MemberOut]


class PointOut(HomeModel):
    date: date
    value: PlainDecimal


class BenchmarkPointOut(HomeModel):
    date: date
    pct: PlainDecimal


class LegacyBenchmarkSeriesOut(HomeModel):
    index: str
    label: str
    available: bool
    pct: PlainDecimal | None
    effective_start: date | None
    clipped: bool
    points: list[BenchmarkPointOut]


class BenchmarkSeriesOut(HomeModel):
    benchmark: HomeBenchmark
    points: list[BenchmarkPointOut]
    clipped: bool
    effective_start: date | None
    available: bool


class WealthSeriesResponse(Envelope):
    period: Literal["1D", "1W", "1M", "1Y", "custom"]
    start: date
    end: date
    clamped: bool
    empty: bool
    points: list[PointOut]
    start_value: PlainDecimal
    end_value: PlainDecimal
    net_contributions: PlainDecimal
    change_amount: PlainDecimal
    change_pct: PlainDecimal | None
    change_method: Literal["price_only", "modified_dietz"]
    benchmark: LegacyBenchmarkSeriesOut | None
    benchmark_series: list[BenchmarkSeriesOut] = Field(default_factory=list)


class ClassFundOut(HomeModel):
    scheme_id: str
    name: str
    value: PlainDecimal
    share_of_class: PlainDecimal
    by_category: bool = False  # no holdings file yet: placed by SEBI category


class ClassRowOut(HomeModel):
    key: str
    label: str
    status: Literal["live", "coming_soon"]
    value: PlainDecimal | None
    percentage: PlainDecimal | None
    funds: list[ClassFundOut] = []


class MemberShareOut(HomeModel):
    id: str
    name: str
    value: PlainDecimal
    percentage: PlainDecimal


class AllocationResponse(Envelope):
    by_source: dict[str, dict[str, PlainDecimal]] = Field(default_factory=dict)
    tracked_wealth: PlainDecimal | None = None
    footnotes: list[str] = Field(default_factory=list)
    rough_entry_count: int = 0
    performance_value: PlainDecimal | None = None
    performance_excluded_value: PlainDecimal = Decimal('0')
    real_estate_net: PlainDecimal | None = None
    source: Literal["analytics", "dashboard_buckets"]
    approximate: bool
    total_value: PlainDecimal
    classes: list[ClassRowOut]
    covered_pct: PlainDecimal | None
    mix_as_of: date | None
    by_category_pct: PlainDecimal | None = None
    holdings_as_of: date | None = None
    members: list[MemberShareOut] | None


class MoverFundOut(HomeModel):
    scheme_id: str
    name: str
    change: PlainDecimal | None


class MoverBarOut(HomeModel):
    key: str
    label: str
    change: PlainDecimal
    funds: list[MoverFundOut]


class MoversResponse(Envelope):
    requested_view: Literal["fund", "category", "sector"]
    view: Literal["fund", "category", "sector"]
    fell_back: bool
    estimated: bool
    coverage_pct: PlainDecimal | None
    net_change: PlainDecimal
    net_pct: PlainDecimal | None
    previous_value: PlainDecimal
    previous_nav_date: date | None
    gains: list[MoverBarOut]
    losses: list[MoverBarOut]
    others_count: int
    others_change: PlainDecimal


class MoverAllBarOut(MoverBarOut):
    no_change: bool = False


class MoverWaitingOut(HomeModel):
    fund_id: str
    name: str
    category: str
    # "statement_priced": the fund is priced only from statements and never has a daily price (the screen words it
    # differently); "no_new_price": a daily price is late. Additive, so an old client ignores it.
    reason: Literal["no_new_price", "statement_priced"] = "no_new_price"


class MoversAllResponse(MoversResponse):
    rows: list[MoverAllBarOut] = Field(default_factory=list)
    waiting_for_price: list[MoverWaitingOut] = Field(default_factory=list)


class WorthCardOut(HomeModel):
    kind: Literal["weak_fund", "band_drop", "underperforming", "high_expense", "concentration"]
    rank: int
    scheme_id: str | None
    scheme_name: str | None
    evidence: dict[str, Any]


class WorthResponse(Envelope):
    cards: list[WorthCardOut]
    unavailable: list[str]
    state: Literal["cards", "nothing_flagged", "unavailable"]


class BenchmarkOptionOut(HomeModel):
    index: str
    label: str
    recommended: bool


class BenchmarksResponse(Envelope):
    options: list[BenchmarkOptionOut]
    recommended_index: str
    reason: str
