"""Append balance observations without replacing earlier balances."""
from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import AssetLiability, LiabilityBalance
from app.services.assets.cash_flows import Money


class BalanceIn(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

    as_on: date
    outstanding: Money
    source: Literal['manual', 'estimate', 'certificate', 'bank_feed'] = 'manual'


def add_balance(db: Session, liability_id: UUID, balance: BalanceIn) -> LiabilityBalance:
    liability = db.scalar(select(AssetLiability).where(AssetLiability.id == liability_id).with_for_update())
    if liability is None:
        raise ValueError('Liability not found')
    if db.scalar(select(LiabilityBalance.id).where(
            LiabilityBalance.liability_id == liability_id, LiabilityBalance.as_on == balance.as_on).limit(1)) is not None:
        raise ValueError('A balance already exists for this liability and date')
    row = LiabilityBalance(liability_id=liability_id, **balance.model_dump())
    db.add(row)
    db.flush()
    return row


def latest_balance(db: Session, liability_id: UUID, on: date | None = None) -> LiabilityBalance | None:
    query = select(LiabilityBalance).where(LiabilityBalance.liability_id == liability_id)
    if on is not None:
        query = query.where(LiabilityBalance.as_on <= on)
    return db.scalar(query.order_by(LiabilityBalance.as_on.desc(), LiabilityBalance.id.desc()).limit(1))
