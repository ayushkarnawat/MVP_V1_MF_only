"""Typed X-Ray response; decimal values are strings on the wire."""

from datetime import date, datetime
from typing import Annotated, Literal
import uuid

from pydantic import ConfigDict, Field

from app.services.analytics.disclosure_diff import ChangeKind
from app.services.home.schemas import HomeModel, PlainDecimal


class XrayModel(HomeModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class MonthPair(XrayModel):
    previous_month: date
    current_month: date


class ChangeCounts(XrayModel):
    new: int = 0
    exited: int = 0
    moved: int = 0


class StockMove(XrayModel):
    name: str
    delta: PlainDecimal


class SectorMove(XrayModel):
    sector: str
    delta: PlainDecimal


class ChangeRow(XrayModel):
    key: str
    isin: str | None = None
    name: str
    sector: str
    previous: PlainDecimal | None = None
    current: PlainDecimal | None = None
    delta: PlainDecimal
    kind: ChangeKind
    highlighted: bool
    was_name: str | None = None
    demerger_from: str | None = None
    demerger_to: list[str] = Field(default_factory=list)
    effective: date | None = None


class FundSummary(XrayModel):
    added: int = 0
    exited: int = 0
    biggest_increase: StockMove | None = None
    same_count: int = 0
    small_moves: list[ChangeRow] = Field(default_factory=list, max_length=3)


class SectorRow(XrayModel):
    sector: str
    weight_now: PlainDecimal
    cells: list[PlainDecimal | None] = Field(min_length=4, max_length=4)
    highlighted: list[bool] = Field(min_length=4, max_length=4)
    behind_move: list[StockMove] = Field(default_factory=list, max_length=2)


class SectorTable(XrayModel):
    months: list[date] = Field(min_length=4, max_length=4)
    rows: list[SectorRow] = Field(default_factory=list)


class SteadyTrend(XrayModel):
    sector: str
    months: int
    direction: Literal["rose", "fell"]
    from_weight: PlainDecimal
    to_weight: PlainDecimal


class NewestSector(XrayModel):
    sector: str
    from_weight: PlainDecimal
    to_weight: PlainDecimal
    top_stock: str | None = None


class SectorTrends(XrayModel):
    steady: SteadyTrend | None = None
    newest: NewestSector | None = None


class ExposureBanner(XrayModel):
    stock: str
    direction: Literal["rose", "fell"]
    before: PlainDecimal
    after: PlainDecimal
    value: PlainDecimal
    fund_name: str
    weight: PlainDecimal


class FundXray(XrayModel):
    rank: int
    scheme_id: uuid.UUID
    name: str
    category: str
    amc_name: str
    value: PlainDecimal
    share_pct: PlainDecimal
    state: Literal["ready", "no_changes", "one_month", "holdings_not_available"]
    reason: str | None = None
    published_on: date | None = None
    current_month: date | None = None
    previous_month: date | None = None
    next_month_label: date | None = None
    counts: ChangeCounts = Field(default_factory=ChangeCounts)
    sector_strip: list[SectorMove] = Field(default_factory=list, max_length=5)
    summary: FundSummary = Field(default_factory=FundSummary)
    rows: list[ChangeRow] = Field(default_factory=list)
    unchanged_count: int = 0
    total_holdings: int = 0
    bars: list[ChangeRow] = Field(default_factory=list, max_length=6)
    sector_table: SectorTable | None = None
    trends: SectorTrends = Field(default_factory=SectorTrends)
    exposure_banner: ExposureBanner | None = None


class SkippedDebt(XrayModel):
    scheme_id: uuid.UUID
    name: str
    value: PlainDecimal
    rank: int


class ExposureCause(XrayModel):
    fund_name: str
    flag: Literal["new", "exited"] | None = None


class ExposureRow(XrayModel):
    name: str
    isin: str | None = None
    sector: str
    before: PlainDecimal
    after: PlainDecimal
    delta: PlainDecimal
    caused_by: list[ExposureCause] = Field(default_factory=list)


class XrayHero(XrayModel):
    changes_total: int = 0
    funds_ready: int = 0
    sector_up: SectorMove | None = None
    sector_down: SectorMove | None = None
    chips: list[ExposureRow] = Field(default_factory=list, max_length=3)


class Exposure(XrayModel):
    rows: list[ExposureRow] = Field(default_factory=list)
    count: int = 0
    threshold: PlainDecimal


class TopHolding(XrayModel):
    name: str
    weight: PlainDecimal


class ByFund(XrayModel):
    scheme_id: uuid.UUID
    name: str
    value: PlainDecimal
    top_three: list[TopHolding] = Field(default_factory=list, max_length=3)
    holdings_count: int = 0
    this_month: Annotated[str, Field(pattern=r"^(changes:[0-9]+|no_changes|debt_fund|not_in_top3|not_available|one_month)$")]


class XrayThresholds(XrayModel):
    change_pct: PlainDecimal
    highlight_pct: PlainDecimal
    highlight_sector_pct: PlainDecimal
    exposure_pct: PlainDecimal


class FundXrayResponse(XrayModel):
    scope: Literal["aggregate", "member"]
    member_id: uuid.UUID | None = None
    member_name: str | None = None
    computed_at: datetime
    data_as_of: date | None = None
    pair: MonthPair | None = None
    funds: list[FundXray] = Field(default_factory=list, max_length=3)
    skipped_debt: SkippedDebt | None = None
    hero: XrayHero = Field(default_factory=XrayHero)
    exposure: Exposure
    thresholds: XrayThresholds
    by_fund: list[ByFund] = Field(default_factory=list)
