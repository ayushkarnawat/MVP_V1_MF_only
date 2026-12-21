"""Validated, positive stored amounts; the XIRR adapter assigns signs."""
from datetime import date
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow


def _reject_float(value: object) -> object:
    if isinstance(value, (float, bool)):
        raise ValueError('Use a Decimal, decimal string or integer')
    return value


Money = Annotated[Decimal, BeforeValidator(_reject_float),
                  Field(ge=0, allow_inf_nan=False, max_digits=18, decimal_places=2)]
Quantity = Annotated[Decimal, BeforeValidator(_reject_float),
                     Field(gt=0, allow_inf_nan=False, max_digits=18, decimal_places=4)]
FlowKind = Literal['purchase', 'sale', 'income', 'capital_cost', 'charge', 'redemption',
                   'exchange_out', 'exchange_in']


class FlowIn(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

    flow_date: date
    kind: FlowKind
    amount: Annotated[Money, Field(gt=0)]
    source: Literal['manual', 'import', 'schedule', 'rbi_notice', 'rent_ledger', 'estimate'] = 'manual'
    item_label: str | None = None
    quantity: Quantity | None = None
    unit_price: Quantity | None = None
    charges: Money | None = None
    is_estimate: bool = False
    note: str | None = None


def add_flow(db: Session, asset_id: UUID, flow: FlowIn) -> AssetCashFlow:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise ValueError('Asset not found')
    if asset.acquired_on is not None and flow.flow_date < asset.acquired_on:
        raise ValueError('Cash-flow date cannot precede acquisition')
    if asset.asset_class == 'gold' and flow.kind in {'purchase', 'sale'} and flow.quantity is None:
        raise ValueError('Quantity is required for a gold purchase or sale')
    row = AssetCashFlow(asset_id=asset_id, **flow.model_dump())
    db.add(row)
    db.flush()
    return row
