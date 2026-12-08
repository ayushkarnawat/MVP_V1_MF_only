"""Stored monthly allocation, canonical sectors and latest-published peer comparison."""
from calendar import monthrange
from collections.abc import Callable
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, ExploreFundMetrics, Scheme, SchemeHolding, StockMaster
from app.services.analytics.cap_allocation import classify_isins
from app.services.analytics.disclosure_diff import sector_deltas
from app.services.analytics.holdings_history import history_from, holdings_for_month, months_available
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.holding_lines import asset_class, equity_rows
from app.services.explore.peer_rule import peer_flag
from app.services.explore.sectors import canonical_sector
from app.services.fund_page.schemas import plain

VS_CATEGORY_TOP_N = 8
_ZERO = Decimal("0")


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["no_holdings"] = "no_holdings"


class SectorWeight(BaseModel):
    sector: str
    weight: Decimal


class AssetMix(BaseModel):
    equity: Decimal
    debt: Decimal
    cash: Decimal
    other: Decimal


class MarketCap(BaseModel):
    large: Decimal
    mid: Decimal
    small: Decimal
    other: Decimal


class MonthAllocation(BaseModel):
    month: date
    source: Literal["main", "history"]
    asset_mix: AssetMix
    market_cap: MarketCap
    sectors: list[SectorWeight]


class SectorChanges(BaseModel):
    sector: str
    changes: list[Decimal]


class Rotation(BaseModel):
    months: list[date]
    sectors: list[SectorChanges]


class CategorySector(SectorWeight):
    category_average: Decimal
    difference: Decimal


class CategoryReady(BaseModel):
    status: Literal["ready"] = "ready"
    as_of_month: date
    pool_size: int
    sectors: list[CategorySector]


class CategoryUnavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["pool_under_minimum", "no_equity_holdings", "metrics_not_ready"]
    pool_size: int


class SectorHistory(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    requested_months: int
    months_returned: int
    limited: bool
    history_from: date | None
    months: list[MonthAllocation]
    rotation: Rotation
    vs_category: CategoryReady | CategoryUnavailable


def _rounded(value: Decimal) -> Decimal:
    return Decimal(plain(value, 4))


def _ordered(weights: dict[str, Decimal]) -> list[str]:
    return sorted(weights, key=lambda name: (-weights[name], name))


def _category(
    db: Session, scheme: Scheme, latest: date, own: dict[str, Decimal], today: date,
    label_for: Callable[[str | None, str | None], str],
) -> CategoryReady | CategoryUnavailable:
    if scheme.plan_type is None:
        return CategoryUnavailable(reason="metrics_not_ready", pool_size=0)
    pool = list(db.scalars(select(ExploreFundMetrics.scheme_id).where(
        ExploreFundMetrics.category_key == canonical_category(scheme.sebi_category),
        ExploreFundMetrics.plan_type == scheme.plan_type.value,
        ExploreFundMetrics.is_live.is_(True), ExploreFundMetrics.eligibility == "ok",
        ExploreFundMetrics.option_kind == "growth", ExploreFundMetrics.is_index_fund.is_(False),
    )))
    if not pool:
        return CategoryUnavailable(reason="metrics_not_ready", pool_size=0)
    ranked = select(
        DisclosureBatch.id.label("batch_id"),
        func.row_number().over(partition_by=DisclosureBatch.scheme_id,
                               order_by=DisclosureBatch.as_of_date.desc()).label("position"),
    ).where(DisclosureBatch.scheme_id.in_(pool),
            DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
            DisclosureBatch.as_of_date <= today).subquery()
    batches = list(db.scalars(select(ranked.c.batch_id).where(ranked.c.position == 1)))
    size = len(batches)
    if not own:
        return CategoryUnavailable(reason="no_equity_holdings", pool_size=size)
    if peer_flag(size, db=db, on=today) == "not_ranked":
        return CategoryUnavailable(reason="pool_under_minimum", pool_size=size)
    totals: dict[str, Decimal] = {}
    rows = db.execute(select(SchemeHolding, StockMaster.sector).outerjoin(
        StockMaster, StockMaster.isin == SchemeHolding.isin,
    ).where(SchemeHolding.batch_id.in_(batches), SchemeHolding.asset_type.in_(
        [AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL],
    )))
    for row, master_sector in rows:
        label = label_for(master_sector, row.sector_raw)
        totals[label] = totals.get(label, _ZERO) + row.pct_to_nav
    return CategoryReady(as_of_month=latest, pool_size=size, sectors=[
        CategorySector(sector=label, weight=_rounded(own[label]),
                       category_average=_rounded(totals.get(label, _ZERO) / size),
                       difference=_rounded(own[label] - totals.get(label, _ZERO) / size))
        for label in _ordered(own)[:VS_CATEGORY_TOP_N]
    ])


def sector_history(
    db: Session, scheme_id: UUID, months: int, *, now: datetime | None = None,
) -> SectorHistory | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, "Scheme not found.")
    held = months_available(db, scheme_id)
    if not held:
        return Unavailable()
    end = held[0].month
    start_index = end.year * 12 + end.month - months
    start_year, start_month = divmod(start_index, 12)
    start = date(start_year, start_month + 1, 1)
    retained = [(ref, rows) for ref in reversed(held) if ref.month >= start
                and (rows := holdings_for_month(db, scheme_id, ref.month)) is not None]
    if not retained:
        return Unavailable()
    isins = {row.isin for _, rows in retained for row in equity_rows(rows) if row.isin}
    master = dict(db.execute(select(StockMaster.isin, StockMaster.sector).where(
        StockMaster.isin.in_(isins),
    )).all())
    labels: dict[str, str] = {}

    def label_for(master_sector: str | None, raw: str | None) -> str:
        label = " ".join(((master_sector or "").strip() or (raw or "").strip() or "Unclassified").split())
        if label not in labels:
            labels[label] = canonical_sector(db, label)
        return labels[label]

    output = []
    history = []
    for ref, rows in retained:
        mix = {key: _ZERO for key in ("equity", "debt", "cash", "other")}
        caps = {key: _ZERO for key in ("large", "mid", "small", "other")}
        weights: dict[str, Decimal] = {}
        classifications = classify_isins(db, {row.isin for row in equity_rows(rows) if row.isin},
                                         ref.month.replace(day=monthrange(ref.month.year, ref.month.month)[1]))
        for row in rows:
            kind = asset_class(row)
            mix[kind] += row.weight_pct
            bucket = classifications.get(row.isin) if kind == "equity" else None
            caps[bucket.value.lower() if bucket else "other"] += row.weight_pct
            if kind == "equity":
                label = label_for(master.get(row.isin), row.sector)
                weights[label] = weights.get(label, _ZERO) + row.weight_pct
        history.append(weights)
        output.append(MonthAllocation(
            month=ref.month, source=ref.source,
            asset_mix=AssetMix(**{key: _rounded(value) for key, value in mix.items()}),
            market_cap=MarketCap(**{key: _rounded(value) for key, value in caps.items()}),
            sectors=[SectorWeight(sector=label, weight=_rounded(weights[label])) for label in _ordered(weights)],
        ))
    changes = sector_deltas(history)
    sectors = {label for weights in history for label in weights}
    rotation = Rotation(months=[month.month for month in output[1:]], sectors=[
        SectorChanges(sector=label, changes=[_rounded(delta[label]) for delta in changes])
        for label in sorted(sectors, key=lambda label: (-history[-1].get(label, _ZERO), label))
    ] if changes else [])
    return SectorHistory(
        scheme_id=scheme_id, as_of=now.date(), computed_at=now, requested_months=months,
        months_returned=len(output), limited=len(output) < months, history_from=history_from(db, scheme_id),
        months=output, rotation=rotation,
        vs_category=_category(db, scheme, output[-1].month, history[-1], now.date(), label_for),
    )
