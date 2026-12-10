"""Append balance observations without replacing earlier balances."""
from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.models.assets import AssetLiability, LiabilityBalance
from app.services.assets.cash_flows import Money


class BalanceIn(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

    as_on: date
    outstanding: Money
    source: Literal['manual', 'estimate', 'certificate', 'bank_feed'] = 'manual'


def add_balance(db: Session, liability_id: UUID, balance: BalanceIn) -> LiabilityBalance:
    if db.get(AssetLiability, liability_id) is None:
        raise ValueError('Liability not found')
    row = LiabilityBalance(liability_id=liability_id, **balance.model_dump())
    db.add(row)
    db.flush()
    return row
