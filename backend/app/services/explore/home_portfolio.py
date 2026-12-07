"""Scoped Explore context from persisted Analytics sections; no compute or dispatch."""
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.analytics import AnalyticsRecomputeStatus, AnalyticsSection
from app.models.enums import ImportStatus
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.analytics.schemas import AnalyticsAllocationSummary
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.held import _held_members
from app.services.explore.search import _eligible
from app.services.fund_page.scope import resolve_scope

CENT = Decimal('0.01')


class CategoryShare(BaseModel):
    label: str
    share_pct: str


class HomePortfolioPending(BaseModel):
    status: Literal['no_portfolio', 'not_ready']
    scope_label: str
    computed_at: datetime


class HomePortfolioReady(BaseModel):
    status: Literal['ready'] = 'ready'
    scope_label: str
    funds_held: int
    categories: int
    largest_category: CategoryShare | None
    allocation: list[CategoryShare]
    not_held_categories: list[str]
    as_of: date | None
    computed_at: datetime


HomePortfolio = HomePortfolioReady | HomePortfolioPending


class StoredFund(BaseModel):
    scheme_id: UUID


class StoredFunds(BaseModel):
    funds: list[StoredFund]


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def home_portfolio(db: Session, user_id: UUID, scope: str = 'family', *,
                   now: datetime | None = None) -> HomePortfolio:
    when = now if now is not None else datetime.now(timezone.utc)
    ctx = resolve_scope(db, user_id, 'combined' if scope == 'family' else scope)
    label = 'Family Combined' if ctx.is_combined else db.get(HouseholdMember, ctx.member_ids[0]).name
    envelope = {'scope_label': label, 'computed_at': when}
    # Presence only, using the same signed-unit rules as Explore fit/search.
    held = _held_members(user_id).subquery()
    exists = db.scalar(select(held.c.scheme_id).where(held.c.member_id.in_(ctx.member_ids)).limit(1))
    if exists is None:
        return HomePortfolioPending(status='no_portfolio', **envelope)
    pending = HomePortfolioPending(status='not_ready', **envelope)
    building = db.get(AnalyticsRecomputeStatus, user_id)
    if building and building.started_at and _utc(when) - _utc(building.started_at) < timedelta(minutes=15):
        return pending
    allocation = db.get(AnalyticsSection, (user_id, ctx.scope_key, 'allocation'))
    counts = db.get(AnalyticsSection, (user_id, ctx.scope_key, 'ter'))
    if allocation is None or counts is None or allocation.failed_at or counts.failed_at:
        return pending
    latest_import = db.scalar(select(func.max(func.coalesce(Import.confirmed_at, Import.uploaded_at))).where(
        Import.household_member_id.in_(ctx.member_ids), Import.status == ImportStatus.CONFIRMED,
    ))
    computed_at = min(_utc(allocation.computed_at), _utc(counts.computed_at))
    if latest_import is not None and computed_at < _utc(latest_import):
        return pending
    try:
        body = allocation.payload.get('allocation') if ctx.is_combined else allocation.payload
        funds = counts.payload.get('ter') if ctx.is_combined else counts.payload
        stored = AnalyticsAllocationSummary.model_validate(body)
        funds_held = len({row.scheme_id for row in StoredFunds.model_validate(funds).funds})
        grouped: dict[str, Decimal] = {}
        for row in stored.by_category:
            value = Decimal(row.current_value)
            if not value.is_finite() or value < 0:
                return pending
            category = canonical_category(row.label) if row.label.strip() else 'Unclassified'
            grouped[category] = grouped.get(category, Decimal('0')) + value
    except (ValidationError, ValueError, TypeError, ArithmeticError):
        return pending
    ordered = sorted(grouped.items(), key=lambda item: (-item[1], item[0]))
    total = sum(grouped.values(), Decimal('0'))
    if not funds_held or total <= 0 or not ordered:
        return pending
    displayed = ordered[:5]
    if len(ordered) > 5:
        # Merge a real category named Other with the folded tail, if present.
        other = sum((value for _, value in ordered[5:]), Decimal('0'))
        displayed = [(name, value) for name, value in displayed if name != 'Other']
        other += sum((value for name, value in ordered[:5] if name == 'Other'), Decimal('0'))
        displayed.append(('Other', other))
    shares = [(value / total * 100).quantize(CENT, rounding=ROUND_HALF_UP) for _, value in displayed]
    # Reconcile rounding on the largest displayed bucket, keeping every row nonnegative.
    largest = max(range(len(displayed)), key=lambda i: displayed[i][1])
    shares[largest] += Decimal('100.00') - sum(shares, Decimal('0'))
    rows = [CategoryShare(label=name, share_pct=f'{share:.2f}') for (name, _), share in zip(displayed, shares)]
    market: dict[str, int] = {}
    for name, count in db.execute(select(Scheme.sebi_category, func.count()).where(
        Scheme.is_active.is_(True), _eligible(), func.trim(Scheme.sebi_category) != '',
    ).group_by(Scheme.sebi_category)):
        category = canonical_category(name)
        if category not in grouped:
            market[category] = market.get(category, 0) + count
    missing = sorted(market, key=lambda name: (-market[name], name))[:4]
    top_label, top_value = ordered[0]
    top_share = f'{(top_value / total * 100).quantize(CENT, rounding=ROUND_HALF_UP):.2f}'
    return HomePortfolioReady(
        scope_label=label, funds_held=funds_held, categories=len(grouped),
        largest_category=CategoryShare(label=top_label, share_pct=top_share),
        allocation=rows, not_held_categories=missing,
        # Stored category allocation has no price date; never substitute today's date.
        as_of=None, computed_at=computed_at,
    )
