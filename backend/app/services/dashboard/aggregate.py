"""Family aggregate views — the only place per-member and family code paths
genuinely differ: not the computation (every compute_* function already
takes a list of member IDs), but the response shape. PRD-03 FR-10 requires
a member with no imports yet to show as a clear placeholder, never silently
excluded, so every aggregate response carries a `members` status list
alongside the combined data."""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.models.enums import ImportStatus
from app.models.imports import Import
from app.models.analytics import AnalyticsSection
from app.services.dashboard.allocation import compute_allocation
from app.services.dashboard.cash_flow import compute_cash_flow
from app.services.dashboard.distributor_comparison import compute_distributor_comparison
from app.services.dashboard.holdings import HoldingXirrFields, compute_holdings, compute_realized_summary, consolidate_holdings
from app.services.dashboard.xirr import calculate_dashboard_xirr
from app.services.dashboard.household_members import list_household_members
from app.services.dashboard.schemas import (
    AggregateAllocationResponse,
    AggregateCashFlowResponse,
    AggregateDistributorComparisonResponse,
    AggregateHoldingsResponse,
    AggregateSipsMonthlyResponse,
    AggregateSipsResponse,
    AggregateSnapshotsResponse,
    MemberStatus,
)
from app.services.dashboard.sip import compute_active_sips, compute_sips_for_month
from app.services.dashboard.snapshots import get_snapshots


def _has_data(db: Session, member_id: uuid.UUID) -> bool:
    return (
        db.query(Import)
        .filter(Import.household_member_id == member_id, Import.status == ImportStatus.CONFIRMED)
        .first()
        is not None
    )


def get_member_statuses(db: Session, user_id: uuid.UUID) -> list[MemberStatus]:
    members = list_household_members(db, user_id)
    return [MemberStatus(id=str(m.id), name=m.name, has_data=_has_data(db, m.id)) for m in members]


async def get_aggregate_holdings(db: Session, user_id: uuid.UUID) -> AggregateHoldingsResponse:
    members = list_household_members(db, user_id)
    statuses = get_member_statuses(db, user_id)
    holdings = await compute_holdings(db, [m.id for m in members], allow_stale_today=True)
    xirr_summary = calculate_dashboard_xirr(db, [m.id for m in members], holdings)
    # Stored analytics only: one household-scoped read, with no per-member solve.
    rates: dict[str, dict[uuid.UUID, HoldingXirrFields | str | None]] = {
        "combined": {}, **{str(m.id): {} for m in members}
    }
    scope_keys = list(rates) if len(members) <= 4 else ["combined"]
    sections = db.query(AnalyticsSection).filter(AnalyticsSection.user_id == user_id,
        AnalyticsSection.section == "benchmark_funds", AnalyticsSection.scope_key.in_(scope_keys)).all()
    for section in sections:
        payload = section.payload or {}
        comparison = payload.get("comparison", {}) if section.scope_key == "combined" else payload
        for fund in comparison.get("funds", []):
            try:
                sid = uuid.UUID(fund["scheme_id"])
            except (ValueError, KeyError, TypeError):
                continue
            rate = fund.get("fund_xirr")
            as_of = fund.get("xirr_as_of")
            basis = fund.get("xirr_basis")
            absolute = fund.get("since_purchase_return")
            caution = fund.get("xirr_caution")
            # A newly computed zero with no basis is an indeterminate same-day result.
            # Keep the raw rate in the analytics payload for the benchmark and fund page.
            if rate == "0" and isinstance(as_of, str) and "xirr_basis" in fund and basis is None:
                rate = None
            rates[section.scope_key][sid] = {
                "xirr": rate if isinstance(rate, str) else None,
                "xirr_as_of": as_of if isinstance(as_of, str) else None,
                "xirr_basis": basis if basis in ("annualised", "since_purchase") else None,
                "since_purchase_return": absolute if isinstance(absolute, str) else None,
                "xirr_caution": caution if caution in ("young", "single_transaction") else None,
            }
    return AggregateHoldingsResponse(
        has_opening_lot=xirr_summary.has_opening_lot,
        consolidated=consolidate_holdings(holdings, rates),
        realized_summary=compute_realized_summary(db, [m.id for m in members]),
        members=statuses,
        holdings=holdings,
        lifetime_xirr=xirr_summary.lifetime_xirr,
        current_holdings_xirr=xirr_summary.current_holdings_xirr,
        xirr_as_of=xirr_summary.as_of.isoformat() if xirr_summary.as_of else None,
        lifetime_xirr_basis=xirr_summary.lifetime_xirr_basis,
        current_holdings_xirr_basis=xirr_summary.current_holdings_xirr_basis,
        lifetime_since_purchase=xirr_summary.lifetime_since_purchase,
        current_holdings_since_purchase=xirr_summary.current_holdings_since_purchase,
        lifetime_xirr_caution=xirr_summary.lifetime_xirr_caution,
        current_holdings_xirr_caution=xirr_summary.current_holdings_xirr_caution,
        lifetime_xirr_disclaimer=xirr_summary.lifetime_xirr_disclaimer and xirr_summary.lifetime_xirr_disclaimer.to_schema(),
        current_holdings_xirr_disclaimer=xirr_summary.current_holdings_xirr_disclaimer and xirr_summary.current_holdings_xirr_disclaimer.to_schema(),
    )


async def get_aggregate_distributor_comparison(
    db: Session, user_id: uuid.UUID
) -> AggregateDistributorComparisonResponse:
    members = list_household_members(db, user_id)
    statuses = get_member_statuses(db, user_id)
    rows = await compute_distributor_comparison(db, [m.id for m in members])
    return AggregateDistributorComparisonResponse(members=statuses, rows=rows)


async def get_aggregate_allocation(db: Session, user_id: uuid.UUID) -> AggregateAllocationResponse:
    members = list_household_members(db, user_id)
    statuses = get_member_statuses(db, user_id)
    allocation = await compute_allocation(db, [m.id for m in members])
    return AggregateAllocationResponse(members=statuses, allocation=allocation)


def get_aggregate_sips(db: Session, user_id: uuid.UUID, *, include_stopped: bool = False,
                       today: date | None = None) -> AggregateSipsResponse:
    members = list_household_members(db, user_id)
    statuses = get_member_statuses(db, user_id)
    sips = compute_active_sips(db, [m.id for m in members], include_stopped=include_stopped, today=today)
    return AggregateSipsResponse(members=statuses, sips=sips)


def get_aggregate_sips_monthly(
    db: Session, user_id: uuid.UUID, year: int, month: int, *, today: date | None = None
) -> AggregateSipsMonthlyResponse:
    members = list_household_members(db, user_id)
    statuses = get_member_statuses(db, user_id)
    sips = compute_sips_for_month(db, [m.id for m in members], year, month, today=today)
    return AggregateSipsMonthlyResponse(members=statuses, sips=sips)


def get_aggregate_cash_flow(db: Session, user_id: uuid.UUID) -> AggregateCashFlowResponse:
    members = list_household_members(db, user_id)
    statuses = get_member_statuses(db, user_id)
    cash_flow = compute_cash_flow(db, [m.id for m in members])
    return AggregateCashFlowResponse(members=statuses, cash_flow=cash_flow)


async def get_aggregate_snapshots(db: Session, user_id: uuid.UUID) -> AggregateSnapshotsResponse:
    members = list_household_members(db, user_id)
    statuses = get_member_statuses(db, user_id)
    snapshots = await get_snapshots(db, [m.id for m in members])
    return AggregateSnapshotsResponse(members=statuses, snapshots=snapshots)
