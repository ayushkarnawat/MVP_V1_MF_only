"""Append-only valuation service: a correction is another row."""
from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetValuation
from app.services.assets.cash_flows import Money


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
    row = AssetValuation(asset_id=asset_id, **valuation.model_dump())
    db.add(row)
    db.flush()
    return row


def latest(db: Session, asset_id: UUID) -> AssetValuation | None:
    return db.scalar(select(AssetValuation).where(AssetValuation.asset_id == asset_id)
                     .order_by(AssetValuation.as_of.desc(), AssetValuation.created_at.desc(),
                               AssetValuation.id.desc()).limit(1))
