"""Cost visibility and purchase-flow inputs for the shared asset writer."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.orm import Session

if TYPE_CHECKING:
    from app.services.gold.fine_grams import GoldHolding
    from app.services.metals.provider import RateQuote

from app.services.assets.cash_flows import FlowIn


@dataclass(frozen=True)
class CostVisibility:
    invested_label: str
    show_return: bool
    show_xirr: bool
    chip: str | None
    return_label: str | None = None


def visibility(kind: str, entry_precision: str) -> CostVisibility:
    if kind not in {'purchase', 'estimated_from_rate', 'gift_or_inheritance', 'unknown'}:
        raise ValueError('Unknown cost basis')
    if entry_precision not in {'exact', 'rough'}:
        raise ValueError('Unknown entry precision')
    if entry_precision == 'rough':
        return CostVisibility('–', False, False, 'Rough')
    return {
        'purchase': CostVisibility('the amount', True, True, None),
        'estimated_from_rate': CostVisibility('the amount', True, True, 'Estimated', 'based on estimated cost'),
        'gift_or_inheritance': CostVisibility('Value when received', True, True, 'since received', 'since received'),
        'unknown': CostVisibility('–', False, False, 'Add what you paid, or let us estimate it'),
    }[kind]


def purchase_flow(*, kind: str, on: date, quantity: Decimal, amount: Decimal) -> FlowIn:
    """Amount is paid cost, estimated cost, or market value on receipt, respectively.

    Return one input for assets.cash_flows.add_flow; never write a second gift
    outflow. Historical averaging and making-charge estimates belong to H-G6b.
    """
    if kind not in {'purchase', 'estimated_from_rate', 'gift_or_inheritance'}:
        raise ValueError('A known cost or receipt value is required')
    estimated = kind != 'purchase'
    return FlowIn(flow_date=on, kind='purchase', quantity=quantity, amount=amount,
                  source='estimate' if estimated else 'manual', is_estimate=estimated,
                  item_label='Value when received' if kind == 'gift_or_inheritance' else None)


def receipt_flow(holding: 'GoldHolding', quote: 'RateQuote', on: date) -> FlowIn:
    """Value a gift on its receipt date and produce exactly one estimate flow."""
    from app.services.gold.valuation import value

    return purchase_flow(kind='gift_or_inheritance', on=on, quantity=holding.quantity,
                         amount=value(holding, quote, on))


def correct_payment(db: Session, holding_id: UUID, *, amount_paid: Decimal, as_of: date) -> None:
    """Append a cost-only SGB adjustment; never add units or rewrite paid history."""
    from sqlalchemy import select
    from app.models.assets import Asset, AssetCashFlow, GoldDetail
    from app.services.assets.cash_flows import add_flow

    asset = db.scalar(select(Asset).where(Asset.id == holding_id).with_for_update())
    detail = db.get(GoldDetail,holding_id)
    if asset is None or detail is None or detail.gold_type != 'sgb' or asset.status != 'active':
        raise ValueError('An active SGB holding is required')
    if asset.cost_basis_kind != 'purchase':
        raise ValueError('A paid SGB holding is required')
    flows = list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == holding_id)))
    if any(f.kind in {'sale','redemption','exchange_out'} for f in flows):
        raise ValueError('Payment correction is unavailable after a disposal')
    capital = [f for f in flows if f.kind in {'purchase','capital_cost','charge','exchange_in'}]
    if any(f.flow_date > as_of for f in capital):
        raise ValueError('Payment date cannot precede existing payments')
    paid = sum((f.amount + (f.charges or Decimal('0')) for f in capital),Decimal('0'))
    difference = amount_paid - paid
    if difference < 0:
        raise ValueError('A lower payment needs a ledger correction that is not yet supported')
    if difference:
        add_flow(db,holding_id,FlowIn(flow_date=as_of,kind='capital_cost',amount=difference,
            item_label='Payment correction'))
