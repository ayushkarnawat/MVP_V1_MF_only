"""Append-only valuation service: a correction is another row."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetValuation
from app.services.assets.cash_flows import Money


def today_ist() -> date:
    return datetime.now(ZoneInfo('Asia/Kolkata')).date()


class ValuationIn(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

    as_of: date
    value: Money
    source: Literal['purchase', 'self', 'broker', 'valuation_report', 'ready_reckoner',
                    'index_estimate_accepted', 'rate_per_sqft', 'jeweller_quote', 'manual_override']
    note: str | None = None
    entered_by: UUID | None = None


def append(db: Session, asset_id: UUID, valuation: ValuationIn) -> AssetValuation:
    if db.get(Asset, asset_id) is None:
        raise ValueError('Asset not found')
    if valuation.as_of > today_ist():
        raise ValueError('Valuation date cannot be in the future')
    existing = db.scalar(select(AssetValuation).where(
        AssetValuation.asset_id == asset_id, AssetValuation.as_of == valuation.as_of,
        AssetValuation.value == valuation.value, AssetValuation.source == valuation.source)
        .order_by(AssetValuation.created_at, AssetValuation.id).limit(1))
    if existing is not None:
        return existing
    row = AssetValuation(asset_id=asset_id, **valuation.model_dump())
    db.add(row)
    db.flush()
    return row


def latest(db: Session, asset_id: UUID, on: date | None = None) -> AssetValuation | None:
    query = select(AssetValuation).where(AssetValuation.asset_id == asset_id)
    if on is not None:
        query = query.where(AssetValuation.as_of <= on)
    return db.scalar(query
                     .order_by(AssetValuation.as_of.desc(), AssetValuation.created_at.desc(),
                               AssetValuation.id.desc()).limit(1))
