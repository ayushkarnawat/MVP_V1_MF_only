"""Read retained and archived disclosure months through one interface."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, SchemeHolding, SchemeHoldingHistory


@dataclass(frozen=True)
class HoldingRow:
    isin: str | None
    name: str
    sector: str | None
    weight_pct: Decimal
    shares: Decimal | None
    market_value: Decimal | None
    asset_type: str | None = field(default=None, compare=False)
    instrument_kind: str | None = field(default=None, compare=False)


@dataclass(frozen=True)
class MonthRef:
    month: date
    source: Literal["main", "history"]


def _main_batches(scheme_id: UUID):
    return select(DisclosureBatch).where(
        DisclosureBatch.scheme_id == scheme_id,
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        select(SchemeHolding.id).where(SchemeHolding.batch_id == DisclosureBatch.id).exists(),
    )


def holdings_for_month(db: Session, scheme_id: UUID, month: date) -> list[HoldingRow] | None:
    month = month.replace(day=1)
    next_month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    batch = db.scalars(_main_batches(scheme_id).where(
        DisclosureBatch.as_of_date >= month, DisclosureBatch.as_of_date < next_month,
    ).order_by(DisclosureBatch.as_of_date.desc()).limit(1)).first()
    if batch is not None:
        rows = db.scalars(select(SchemeHolding).where(
            SchemeHolding.batch_id == batch.id,
        ).order_by(SchemeHolding.instrument_name, SchemeHolding.id)).all()
        return [HoldingRow(
            isin=row.isin, name=row.instrument_name, sector=row.sector_raw,
            weight_pct=row.pct_to_nav, shares=row.quantity, market_value=row.market_value,
            asset_type=row.asset_type.value, instrument_kind=row.instrument_kind,
        ) for row in rows]
    rows = db.scalars(select(SchemeHoldingHistory).where(
        SchemeHoldingHistory.scheme_id == scheme_id, SchemeHoldingHistory.month == month,
    ).order_by(SchemeHoldingHistory.name, SchemeHoldingHistory.id)).all()
    return [HoldingRow(
        isin=row.isin, name=row.name, sector=row.sector, weight_pct=row.weight_pct,
        shares=row.shares, market_value=row.market_value,
        instrument_kind=row.instrument_kind,
    ) for row in rows] or None


def months_available(db: Session, scheme_id: UUID) -> list[MonthRef]:
    sources: dict[date, Literal["main", "history"]] = {
        month: "history" for month in db.scalars(select(SchemeHoldingHistory.month).where(
            SchemeHoldingHistory.scheme_id == scheme_id,
        ).distinct())
    }
    for day in db.scalars(_main_batches(scheme_id).with_only_columns(DisclosureBatch.as_of_date)):
        sources[day.replace(day=1)] = "main"
    return [MonthRef(month=month, source=sources[month]) for month in sorted(sources, reverse=True)]


def history_from(db: Session, scheme_id: UUID) -> date | None:
    months = months_available(db, scheme_id)
    return months[-1].month if months else None
