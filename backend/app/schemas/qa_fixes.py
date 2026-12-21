"""Frozen API contracts A to D for the 16 Dec QA fixes. Field names are identical in
frontend/src/types/qaFixes.ts and in Docs/orchestration/qa-fixes-fixtures/*.json. Do not rename."""
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel

NotScoredReason = Literal[
    "debt", "liquid", "arbitrage", "index", "sectoral_thematic", "hybrid", "solution_oriented",
    "fund_of_funds", "history_under_3_years", "small_group", "plan_unknown", "data_missing",
]
PERMANENT_REASONS = frozenset(
    ["debt", "liquid", "arbitrage", "index", "sectoral_thematic", "hybrid", "solution_oriented", "fund_of_funds"]
)


class ScoreCardPart(BaseModel):
    key: str
    label: str
    weight_pct: float
    value: Optional[float]
    available: bool


class ContractAScoreCard(BaseModel):
    scheme_id: int
    score: Optional[float]
    band: Optional[str]
    rank: Optional[int]
    group_size: Optional[int]
    category: Optional[str]
    plan: Optional[Literal["direct", "regular"]]
    as_of: Optional[date]
    parts: list[ScoreCardPart]
    not_scored_reason: Optional[NotScoredReason]
    show_disclaimer: bool


class WealthClass(BaseModel):
    key: Literal["mutual_funds", "gold", "real_estate_net"]
    value_rupees: int
    share_pct: float
    tracked: bool


class MarketChange(BaseModel):
    amount_rupees: int
    pct: float
    basis: Literal["market_priced_assets"]


class ContractBWealth(BaseModel):
    total_rupees: int
    classes: list[WealthClass]
    untracked: list[Literal["direct_stocks", "fds_bonds", "us_stocks"]]
    market_change: MarketChange


class ContactSuggestion(BaseModel):
    id: str
    name: Optional[str]
    name_source: Optional[Literal["amfi", "sebi", "static"]]
    arn: Optional[str]
    detail: str


class ContactGroup(BaseModel):
    key: Literal["distributors", "houses", "regulators"]
    items: list[ContactSuggestion]


class ContractCContacts(BaseModel):
    groups: list[ContactGroup]


class GoldSameMoney(BaseModel):
    direction: Literal["up", "down", "flat"]
    amount_rupees: int
    rate_change_pct: float
    rate_direction: Literal["up", "down", "flat"]
    history_days: int
    history_since: date
    one_year_pct: Optional[float]


class GoldHoldingRow(BaseModel):
    id: int
    name: str
    xirr_hint: Optional[Literal["needs_year"]]
    making_charge_pct: Optional[float]


class StampDutyResponse(BaseModel):
    status: Literal["ok", "no_rules", "needs_input"]
    duty_rupees: Optional[int]
    registration_rupees: Optional[int]
    source: Optional[dict]


class ContractDGoldStamp(BaseModel):
    same_money: GoldSameMoney
    holdings: list[GoldHoldingRow]
    stamp_duty_request: dict
    stamp_duty: StampDutyResponse
