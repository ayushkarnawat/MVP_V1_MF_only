"""Cost visibility and purchase-flow inputs for the shared asset writer."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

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
