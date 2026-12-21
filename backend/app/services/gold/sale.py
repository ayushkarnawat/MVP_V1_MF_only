"""Gold disposals replay the shared FIFO allocator; callers own the transaction."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, GoldDetail
from app.services.assets.cash_flows import FlowIn, add_flow
from app.services.assets.lots import Lot, LotUse, fifo_consume
from app.services.gold.holdings_reader import quantity


@dataclass(frozen=True)
class SaleResult:
    flow: AssetCashFlow
    uses: tuple[LotUse, ...]


def active_gold(db: Session, asset_id: UUID) -> tuple[Asset, GoldDetail]:
    asset = db.scalar(select(Asset).where(Asset.id == asset_id).with_for_update())
    detail = db.get(GoldDetail, asset_id)
    if asset is None or asset.asset_class != 'gold' or detail is None:
        raise ValueError('Gold holding not found')
    if asset.status != 'active':
        raise ValueError('Gold holding is past')
    return asset, detail


def remaining_lots(db: Session, asset_id: UUID, on: date) -> list[Lot]:
    rows = list(db.scalars(select(AssetCashFlow).where(
        AssetCashFlow.asset_id == asset_id).order_by(AssetCashFlow.flow_date, AssetCashFlow.id)))
    rows.sort(key=lambda row: (row.flow_date, row.kind not in {'purchase', 'exchange_in'}, row.id))
    # Without persisted allocations, a backdated disposal could reassign later sales.
    disposals = {'sale', 'exchange_out', 'redemption'}
    if any(row.kind in disposals and row.flow_date > on for row in rows):
        raise ValueError('Disposal cannot precede an existing disposal')
    lots: list[Lot] = []
    if not any(row.kind in {'purchase', 'exchange_in'} for row in rows):
        asset = db.get(Asset, asset_id)
        detail = db.get(GoldDetail, asset_id)
        if asset is not None and detail is not None and (
                asset.acquired_on is None or asset.acquired_on <= on):
            start = quantity(detail, [])
            if start > 0:
                # Quantity only: no cost or invented purchase cash flow.
                lots.append(Lot(asset.id, asset.acquired_on or date.min, start))
    for row in rows:
        if row.flow_date > on:
            continue
        if row.kind in {'purchase', 'exchange_in'}:
            if row.quantity is None or row.quantity <= 0:
                raise ValueError('Purchase quantity is required for FIFO')
            lots.append(Lot(row.id, row.flow_date, row.quantity))
        elif row.kind in disposals:
            if row.quantity is None or row.quantity <= 0:
                raise ValueError('Disposal quantity is required for FIFO')
            used = {use.lot_id: use.quantity for use in fifo_consume(lots, row.quantity)}
            lots = [Lot(lot.id, lot.purchased_on, lot.quantity - used.get(lot.id, Decimal('0')))
                    for lot in lots if lot.quantity > used.get(lot.id, Decimal('0'))]
    return lots


def dispose(db: Session, asset_id: UUID, flow: FlowIn) -> SaleResult:
    if flow.kind not in {'sale', 'exchange_out', 'redemption'} or flow.quantity is None:
        raise ValueError('A disposal with quantity is required')
    asset, detail = active_gold(db, asset_id)
    if detail.pledged:
        raise ValueError('Gold holding is pledged')
    lots = remaining_lots(db, asset_id, flow.flow_date)
    uses = tuple(fifo_consume(lots, flow.quantity))
    row = add_flow(db, asset_id, flow)
    available = sum((lot.quantity for lot in lots), Decimal('0'))
    future_purchase = db.scalar(select(AssetCashFlow.id).where(
        AssetCashFlow.asset_id == asset_id, AssetCashFlow.kind.in_(['purchase', 'exchange_in']),
        AssetCashFlow.flow_date > flow.flow_date).limit(1))
    if flow.quantity == available and future_purchase is None:
        asset.status = 'past'
    db.flush()
    return SaleResult(row, uses)


def sell(db: Session, asset_id: UUID, *, quantity: Decimal, amount: Decimal,
         on: date, enabled: bool = True) -> SaleResult:
    if not enabled:
        raise ValueError('Sale action is disabled')
    return dispose(db, asset_id, FlowIn(flow_date=on, kind='sale', quantity=quantity, amount=amount))
