"""Pure FIFO allocation; callers persist the returned uses atomically."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class Lot:
    id: UUID
    purchased_on: date
    quantity: Decimal  # remaining quantity


@dataclass(frozen=True)
class LotUse:
    lot_id: UUID
    quantity: Decimal


def fifo_consume(lots: list[Lot], qty: Decimal) -> list[LotUse]:
    amounts = [qty, *(lot.quantity for lot in lots)]
    if any(not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0
           for amount in amounts):
        raise ValueError('Quantities must be finite non-negative Decimals')
    if any(lot.quantity == 0 for lot in lots):
        raise ValueError('Lot quantities must be positive')
    if qty > sum((lot.quantity for lot in lots), Decimal('0')):
        raise ValueError('Sale exceeds available quantity')
    remaining = qty
    uses = []
    for lot in sorted(lots, key=lambda lot: (lot.purchased_on, lot.id)):
        if remaining == 0:
            break
        used = min(lot.quantity, remaining)
        if used:
            uses.append(LotUse(lot.id, used))
            remaining -= used
    return uses
