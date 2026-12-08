"""Read-only comparison of up to three explicit scheme ids."""
from collections.abc import Sequence
from datetime import date, datetime
from decimal import Decimal
from itertools import combinations
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_serializer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, ExploreFundMetrics, Scheme, SchemeFundManager, SchemeHolding
from app.services.analytics.overlap import compute_fund_pair_overlap
from app.services.explore import lists
from app.services.explore.fit import FitResult, Percent, portfolio_fit
from app.services.fund_page.schemas import plain


class TooManyFunds(ValueError):
    limit = 3


def parse_ids(value: str | None) -> list[UUID]:
    if value is None or not value.strip():
        raise HTTPException(422, detail={"code": "no_ids"})
    try:
        ids = list(dict.fromkeys(UUID(part.strip()) for part in value.split(",")))
    except ValueError:
        raise HTTPException(422, detail={"code": "invalid_id"}) from None
    if len(ids) > TooManyFunds.limit:
        raise TooManyFunds()
    return ids


class PortfolioOverlap(BaseModel):
    status: Literal["ok", "unavailable"]
    overlap_pct: Percent | None = None
    partial: bool = False
    caveats: list[str] = Field(default_factory=list)
    reason: str | None = None


class CompareFund(lists.Row):
    volatility_3y: Decimal | None = None
    max_drawdown_3y: Decimal | None = None
    beta_3y: Decimal | None = None
    history_days: int | None = None
    holdings_as_of: date | None = None
    top10_weight: Decimal | None = None
    manager_name: str | None = None
    manager_since: date | None = None
    portfolio_overlap: PortfolioOverlap

    @field_serializer("volatility_3y", "max_drawdown_3y", "beta_3y", "top10_weight", when_used="json")
    def risk_string(self, value):
        return plain(value, 6) if value is not None else None


class PairOverlap(BaseModel):
    a: UUID
    b: UUID
    status: Literal["ok", "unavailable"]
    overlap_pct: Percent | None = None
    common_stock_count: int | None = None
    as_of: date | None = None
    reason: Literal["no_disclosure", "no_stock_holdings"] | None = None
    missing: list[UUID] = Field(default_factory=list)


class CompareResult(BaseModel):
    as_of: date | None = None
    computed_at: datetime | None = None
    stale: bool = False
    max_funds: Literal[3] = 3
    rows: list[CompareFund]
    pair_overlaps: list[PairOverlap]


def top10_weight(holdings: Sequence[SchemeHolding]) -> Decimal | None:
    # same rule as metrics_job._composition (one definition of the figure; that module is not imported here because it pulls the job's dependencies)
    equity = (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL)
    weights = [h.pct_to_nav for h in holdings if h.asset_type in equity]
    return sum(sorted(weights, reverse=True)[:10], Decimal(0)) if weights else None


def compare(db: Session, user_id: UUID, ids: Sequence[UUID], scope: str, *, now: datetime) -> CompareResult:
    ids = list(dict.fromkeys(ids))
    if not ids:
        raise HTTPException(422, detail={"code": "no_ids"})
    if len(ids) > TooManyFunds.limit:
        raise TooManyFunds()
    schemes = {row.id: row for row in db.scalars(select(Scheme).where(Scheme.id.in_(ids)))}
    if len(schemes) != len(ids):
        raise HTTPException(404, detail={"code": "scheme_not_found"})
    metrics = {row.scheme_id: row for row in db.scalars(select(ExploreFundMetrics).where(ExploreFundMetrics.scheme_id.in_(ids)))}
    stored = []
    for sid in ids:
        if sid in metrics:
            stored.append(lists.StoredRow.model_validate(metrics[sid]))
        else:
            scheme = schemes[sid]
            stored.append(lists.StoredRow(scheme_id=sid, name=scheme.name, amc_name=scheme.amc_name,
                plan_type=scheme.plan_type, option_kind=scheme.option_kind,
                eligibility="no_metrics", is_index_fund=False, computed_at=now))
    decorated = lists._decorate(db, user_id, stored, now, "compare", scope)
    managers: dict[UUID, list[SchemeFundManager]] = {}
    for manager in db.scalars(select(SchemeFundManager).where(SchemeFundManager.scheme_id.in_(ids),
        SchemeFundManager.reference_period <= now.date()).order_by(SchemeFundManager.reference_period.desc(),
                                                                  SchemeFundManager.sequence_order)):
        current = managers.setdefault(manager.scheme_id, [])
        if not current or manager.reference_period == current[0].reference_period:
            current.append(manager)
    batches = {}
    holdings = {}
    rows = []
    for sid, row in zip(ids, decorated):
        batch = db.scalar(select(DisclosureBatch).where(DisclosureBatch.scheme_id == sid,
            DisclosureBatch.status == DisclosureBatchStatus.WRITTEN, DisclosureBatch.as_of_date <= now.date())
            .order_by(DisclosureBatch.as_of_date.desc(), DisclosureBatch.written_at.desc(), DisclosureBatch.id).limit(1))
        batches[sid] = batch
        holdings[sid] = list(db.scalars(select(SchemeHolding).where(SchemeHolding.batch_id == batch.id))) if batch else []
        fit = portfolio_fit(db, user_id, sid, scope, now=now)
        overlap = (PortfolioOverlap(status="ok", overlap_pct=fit.overlap_pct, partial=fit.partial, caveats=fit.caveats)
                   if isinstance(fit, FitResult) else PortfolioOverlap(status="unavailable", reason=fit.reason))
        metric = metrics.get(sid)
        current = managers.get(sid, [])
        dated = [m for m in current if m.managing_since is not None and m.managing_since <= now.date()]
        manager = (min(dated, key=lambda m: (m.managing_since, m.sequence_order, m.manager_name)) if dated else
                   min(current, key=lambda m: (m.sequence_order, m.manager_name)) if current else None)
        rows.append(CompareFund(**row.model_dump(), portfolio_overlap=overlap,
            holdings_as_of=batch.as_of_date if batch else None,
            top10_weight=top10_weight(holdings[sid]),
            manager_name=manager.manager_name if manager else None,
            manager_since=manager.managing_since if dated else None,
            **{name: getattr(metric, name, None) for name in ("volatility_3y", "max_drawdown_3y", "beta_3y", "history_days")}))
    pairs = []
    equity = (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL)
    for a, b in combinations(ids, 2):
        missing = [sid for sid in (a, b) if batches[sid] is None]
        reason = "no_disclosure" if missing else None
        if not missing:
            missing = [sid for sid in (a, b) if not any(row.asset_type in equity and row.isin is not None for row in holdings[sid])]
            reason = "no_stock_holdings" if missing else None
        as_of = min(batches[a].as_of_date, batches[b].as_of_date) if batches[a] and batches[b] else None
        if missing:
            pairs.append(PairOverlap(a=a, b=b, status="unavailable", reason=reason, missing=missing, as_of=as_of))
        else:
            result = compute_fund_pair_overlap(holdings[a], holdings[b])
            pairs.append(PairOverlap(a=a, b=b, status="ok", overlap_pct=result.overlap_pct,
                                     common_stock_count=result.common_total, as_of=as_of))
    dates = [row.source_nav_date for row in stored if row.source_nav_date is not None]
    times = [lists._utc(row.computed_at) for row in stored]
    snapshot = lists.Snapshot(rows=stored, total=len(rows), as_of=min(dates) if dates else None,
                              computed_at=min(times) if times else None)
    envelope = lists._envelope(snapshot, "direct", now)
    return CompareResult(as_of=envelope["as_of"], computed_at=envelope["computed_at"],
                         stale=envelope["stale"], rows=rows, pair_overlaps=pairs)
