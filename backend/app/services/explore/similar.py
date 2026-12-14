"""Precompute shared-stock order within a pool; serve its stored ids read-only."""
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from itertools import combinations
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import AssetType
from app.models.reference import ExploreFundMetrics, Scheme, SchemeHolding
from app.services.analytics.overlap import compute_fund_pair_overlap
from app.services.explore import lists

MAX_SIMILAR = 5


def top_similar(pool_holdings: Mapping[UUID, Sequence[SchemeHolding]],
                k: int = MAX_SIMILAR) -> dict[UUID, list[UUID]]:
    equity = {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL}
    candidates = [sid for sid, rows in pool_holdings.items()
                  if any(row.asset_type in equity and row.isin is not None for row in rows)]
    partners = {sid: [] for sid in pool_holdings}
    for a, b in combinations(candidates, 2):
        overlap = compute_fund_pair_overlap(pool_holdings[a], pool_holdings[b]).overlap_pct
        if overlap > 0:
            partners[a].append((overlap, b))
            partners[b].append((overlap, a))
    return {sid: [other for _, other in sorted(rows, key=lambda pair: (-pair[0], str(pair[1])))[:k]]
            for sid, rows in partners.items()}


class SimilarFundsResult(BaseModel):
    scheme_id: UUID
    rows: list[lists.Row]
    as_of: date | None
    computed_at: datetime | None
    reason: Literal["metrics_not_ready", "no_similar"] | None


def similar_funds(db: Session, user_id: UUID, scheme_id: UUID, *, now: datetime,
                  scope: str = "family") -> SimilarFundsResult:
    if db.get(Scheme, scheme_id) is None:
        raise HTTPException(404, detail={"code": "scheme_not_found"})
    source = db.get(ExploreFundMetrics, scheme_id)
    metadata = dict(scheme_id=scheme_id, as_of=source.holdings_as_of if source else None,
                    computed_at=lists._utc(source.computed_at) if source else None)
    if source is None or source.similar_ids is None:
        return SimilarFundsResult(**metadata, rows=[], reason="metrics_not_ready")
    ids = []
    seen = {scheme_id}
    for value in source.similar_ids:
        if not isinstance(value, str):
            continue
        try:
            sid = UUID(value)
        except ValueError:
            continue
        if sid not in seen:
            seen.add(sid)
            ids.append(sid)
    stored = {row.scheme_id: row for row in db.scalars(select(ExploreFundMetrics).where(
        ExploreFundMetrics.scheme_id.in_(ids), *lists._visible()))}
    kept = [stored[sid] for sid in ids if sid in stored][:MAX_SIMILAR]
    decorated = lists._decorate(db, user_id, [lists.StoredRow.model_validate(row) for row in kept],
                                now, "fund_page", scope)
    rows = [lists.Row(**row.model_dump(exclude={"rank", "score"}), rank=None, score=None)
            for row in decorated]
    return SimilarFundsResult(**metadata, rows=rows, reason=None if rows else "no_similar")
