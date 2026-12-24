from __future__ import annotations

from collections.abc import Iterable
from datetime import date, datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from app.models.enums import ArnStatus, PlanType, Relationship, TransactionType


XirrBasis = Literal["annualised", "since_purchase"]
XirrCaution = Literal["young", "single_transaction"]


class HouseholdMemberCreate(BaseModel):
    name: str
    relationship: Relationship
    relationship_other_label: str | None = None


class HouseholdMemberResponse(BaseModel):
    created_at: datetime | None = None
    has_statements: bool = True
    id: str
    name: str
    # NULL until chosen in the Complete profile popup (optional).
    relationship: Relationship | None
    relationship_other_label: str | None
    origin: str = "manual"
    # First two + last two of the PAN (claimed, else the other-account one); never raw.
    pan_masked: str | None = None
    phone_number: str | None = None
    email: str | None = None
    name_from_statement: bool = False
    # Set when this member's PAN is held by another Unifolio account (Q3 banner).
    pan_conflict: Literal["other_account"] | None = None
    # The Complete profile popup's PAN box is a typed field (Q2), not a greyed one.
    pan_editable: bool = False
    profile_completion: int = 0
    missing_fields: list[str] = []
    # Deleting this member's last import also removes them (untouched detected member).
    removed_with_last_import: bool = False


class OpeningLotInfo(BaseModel):
    units: str
    since: date
    cost_source: Literal["cas_cost", "nav_on_start", "manual"]


class XirrDisclaimerOut(BaseModel):
    # Root Cause B: opening-balance transactions are dated at the statement's
    # own start, not their real purchase date, which can inflate/deflate XIRR
    # when a large share of cost basis is opening-dated. alt_xirr excludes
    # that opening-lineage cost/value entirely (None if nothing's left to
    # compute a rate from).
    alt_xirr: str | None
    opening_cost_share: str


class FolioSlice(BaseModel):
    folio_id: str
    folio_masked: str
    # Batch C 17c: the full folio number as first printed (additive; folio_masked stays for the old staging link).
    folio_number: str
    units: str
    invested: str
    value: str | None


class SegregationBlock(BaseModel):
    date: date
    original_cost: str
    main_nav: str | None
    pocket_nav: str | None
    main_cost: str
    pocket_cost: str
    main_share_pct: str | None = None
    parent_scheme_id: str | None = None
    approximate: bool = False


class NotCountedFund(BaseModel):
    scheme_id: str
    name: str
    last_nav_date: date | None = None
    reason: str


def not_counted_funds(rows: Iterable[HoldingRow]) -> list[NotCountedFund]:
    by_scheme: dict[str, NotCountedFund] = {}
    for row in rows:
        if getattr(row, "status", "held") != "no_price" and not row.nav_unavailable:
            continue
        item = NotCountedFund(scheme_id=row.scheme_id, name=row.scheme_name,
                              last_nav_date=row.current_nav_date, reason="no_price")
        previous = by_scheme.get(item.scheme_id)
        if previous is None or (item.last_nav_date or date.min) > (previous.last_nav_date or date.min):
            by_scheme[item.scheme_id] = item
    return sorted(by_scheme.values(), key=lambda item: (item.name, item.scheme_id))


class HoldingRow(BaseModel):
    status: str = "held"
    maturity_date: date | None = None
    maturity_approximate: bool = False
    segregation: SegregationBlock | None = None
    folios: list[FolioSlice] = Field(default_factory=list)
    stale_nav: bool = False
    # A fund in no master (CAS-only): valued at the NAV its statement printed.
    price_from_statement: bool = False
    scheme_id: str
    scheme_name: str
    amc_name: str
    asset_class: str = "Other"
    debt_type: str | None = None
    class_source: str = "category"
    low_confidence: bool = False
    household_member_id: str
    household_member_name: str
    plan_type: PlanType
    plan_verified: bool = True
    units_held: str
    average_nav: str | None
    current_nav: str | None
    current_nav_date: date | None
    amount_invested: str
    current_value: str | None
    current_profit_total: str | None
    realized_gain: str
    unrealized_gain: str | None
    today_gain: str | None
    nav_unavailable: bool = False
    opening_lot: OpeningLotInfo | None = None
    sebi_category: str | None = None


class ConsolidatedHoldingChild(HoldingRow):
    xirr: str | None = None
    xirr_as_of: str | None = None
    xirr_basis: XirrBasis | None = None
    since_purchase_return: str | None = None
    xirr_caution: XirrCaution | None = None


class ConsolidatedHolding(BaseModel):
    status: str = "held"
    maturity_date: date | None = None
    maturity_approximate: bool = False
    segregation: SegregationBlock | None = None
    scheme_id: str
    scheme_name: str
    amc_name: str
    asset_class: str
    debt_type: str | None = None
    class_source: str = "category"
    low_confidence: bool = False
    plan_type: PlanType
    plan_verified: bool = True
    sebi_category: str | None = None
    units_held: str
    average_price: str | None
    amount_invested: str
    current_value: str | None
    realized_gain: str
    unrealized_gain: str | None
    current_profit_total: str | None
    today_gain: str | None
    current_nav: str | None
    current_nav_date: date | None
    stale_nav: bool = False
    nav_unavailable: bool = False
    price_from_statement: bool = False
    opening_lot: OpeningLotInfo | None = None
    xirr: str | None = None
    xirr_as_of: str | None = None
    xirr_basis: XirrBasis | None = None
    since_purchase_return: str | None = None
    xirr_caution: XirrCaution | None = None
    children: list[ConsolidatedHoldingChild] = Field(default_factory=list)


class DistributorSchemeBreakdown(BaseModel):
    annual_ter_saving: str | None = None
    scheme_id: str
    scheme_name: str
    household_member_id: str
    household_member_name: str
    units_held: str
    average_nav: str | None
    amount_invested: str
    current_value: str
    current_profit_total: str
    realized_gain: str
    unrealized_gain: str


class DistributorPortfolioRow(BaseModel):
    plan_type: Literal["direct", "regular"] | None = None
    nav_unavailable_schemes: list[str] = Field(default_factory=list)
    arn_code: str | None
    distributor_name: str | None
    arn_status: ArnStatus | None
    amount_invested: str
    current_value: str
    current_profit_total: str
    realized_gain: str
    unrealized_gain: str
    schemes: list[DistributorSchemeBreakdown]


class AllocationBucket(BaseModel):
    label: str
    current_value: str
    percentage: str


class AllocationSummary(BaseModel):
    by_asset_class: list[AllocationBucket]
    by_amc: list[AllocationBucket]
    total_value: str
    nav_unavailable_count: int = 0


class SipRow(BaseModel):
    missed: int = Field(0, exclude=True)
    first_missed: date | None = Field(None, exclude=True)
    scheme_id: str
    scheme_name: str
    household_member_id: str
    household_member_name: str
    sip_date: date
    sip_amount: str
    next_due_date: date
    series_count: int = 1
    status: Literal["active", "stopped"] = "active"


class SipSummary(BaseModel):
    total_monthly: str


class SipMonthlyRow(BaseModel):
    expected: bool = False
    instalment: int = 1
    scheme_id: str
    scheme_name: str
    household_member_id: str
    household_member_name: str
    date: date
    amount: str


class CashFlowEntry(BaseModel):
    date: date
    type: TransactionType
    amount: str
    direction: str
    scheme_name: str
    household_member_id: str
    household_member_name: str


class MonthFundRow(BaseModel):
    scheme_id: str
    scheme_name: str
    household_member_id: str
    household_member_name: str
    units: str = "0"
    nav: str | None = None
    nav_date: date | None = None
    value: str | None = None
    cost: str = "0.00"
    change_in_value: str | None = None
    new_money: str = "0.00"
    opening_holdings: str = "0.00"
    switched_net: str = "0.00"
    gifts_net: str = "0.00"
    market_movement: str | None = None
    priced: bool = True


class MonthDetail(BaseModel):
    month: date
    previous_month: date | None = None
    total_value: str = "0.00"
    previous_value: str = "0.00"
    # change and market_movement are None for a partial month (a fund without a comparable
    # price): the headline must not jump by that fund's whole value.
    change: str | None = "0.00"
    new_money: str = "0.00"
    opening_holdings: str = "0.00"
    # Money moved between funds (switches) and units gifted in/out are kept out of both new money
    # and market movement, so change == new_money + opening_holdings + switches_net + gifts_net
    # + market_movement always adds up, even when a switch's legs fall in different months or
    # differ in amount.
    switches_net: str = "0.00"
    gifts_net: str = "0.00"
    market_movement: str | None = "0.00"
    switched_in: str = "0.00"
    switched_out: str = "0.00"
    # is_partial / missing_scheme_names: funds with no COMPARABLE price: no price at this month-end,
    # or held at the previous month-end without one (priced now, or sold out in the month).
    is_partial: bool = False
    missing_scheme_names: list[str] = Field(default_factory=list)
    funds: list[MonthFundRow] = Field(default_factory=list)


class SnapshotRow(BaseModel):
    invested_value: str | None = None
    is_partial: bool = False
    missing_scheme_names: list[str] = Field(default_factory=list)
    household_member_id: str
    household_member_name: str
    snapshot_month: date
    total_value: str


class MemberStatus(BaseModel):
    id: str
    name: str
    has_data: bool


class RealizedFund(BaseModel):
    payout: str | None = None
    gain: str | None = None
    xirr: str | None = None
    closed_reason: str | None = None
    scheme_id: str
    scheme_name: str
    household_member_id: str
    household_member_name: str
    plan_type: PlanType
    realized_gain: str
    fully_sold: bool


class RealizedSummary(BaseModel):
    total: str
    funds: list[RealizedFund]


class HoldingsResponse(BaseModel):
    has_opening_lot: bool = False
    holdings: list[HoldingRow]
    not_counted: list[NotCountedFund] = Field(default_factory=list)

    @model_validator(mode="after")
    def list_not_counted(self) -> Self:
        self.not_counted = not_counted_funds(self.holdings)
        return self


class AggregateHoldingsResponse(HoldingsResponse):
    consolidated: list[ConsolidatedHolding] | None = None
    realized_summary: RealizedSummary
    members: list[MemberStatus]
    holdings: list[HoldingRow]
    lifetime_xirr: str | None = None
    current_holdings_xirr: str | None = None
    xirr_as_of: str | None = None
    lifetime_xirr_basis: XirrBasis | None = None
    current_holdings_xirr_basis: XirrBasis | None = None
    lifetime_since_purchase: str | None = None
    current_holdings_since_purchase: str | None = None
    lifetime_xirr_caution: XirrCaution | None = None
    current_holdings_xirr_caution: XirrCaution | None = None
    lifetime_xirr_disclaimer: XirrDisclaimerOut | None = None
    current_holdings_xirr_disclaimer: XirrDisclaimerOut | None = None


class MemberHoldingsResponse(HoldingsResponse):
    realized_summary: RealizedSummary
    holdings: list[HoldingRow]
    lifetime_xirr: str | None
    current_holdings_xirr: str | None
    xirr_as_of: str | None = None
    lifetime_xirr_basis: XirrBasis | None = None
    current_holdings_xirr_basis: XirrBasis | None = None
    lifetime_since_purchase: str | None = None
    current_holdings_since_purchase: str | None = None
    lifetime_xirr_caution: XirrCaution | None = None
    current_holdings_xirr_caution: XirrCaution | None = None
    lifetime_xirr_disclaimer: XirrDisclaimerOut | None = None
    current_holdings_xirr_disclaimer: XirrDisclaimerOut | None = None


class AggregateAllocationResponse(BaseModel):
    members: list[MemberStatus]
    allocation: AllocationSummary


class AggregateSipsResponse(BaseModel):
    members: list[MemberStatus]
    sips: list[SipRow]


class AggregateSipsMonthlyResponse(BaseModel):
    members: list[MemberStatus]
    sips: list[SipMonthlyRow]


class AggregateCashFlowResponse(BaseModel):
    members: list[MemberStatus]
    cash_flow: list[CashFlowEntry]


class AggregateSnapshotsResponse(BaseModel):
    members: list[MemberStatus]
    snapshots: list[SnapshotRow]


class AggregateDistributorComparisonResponse(BaseModel):
    members: list[MemberStatus]
    rows: list[DistributorPortfolioRow]


class NavHistoryPoint(BaseModel):
    date: date
    nav: str
    return_pct: str


class SchemeNavHistoryResponse(BaseModel):
    scheme_id: str
    period: str
    requested_period: str
    clamped: bool
    points: list[NavHistoryPoint]
    overall_return_pct: str | None
