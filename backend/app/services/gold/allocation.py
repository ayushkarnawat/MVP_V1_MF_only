"""Gross allocation, including rough and unknown-cost holdings."""
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.services.gold.fine_grams import GoldHolding, GoldType
from app.services.gold.valuation import value


@dataclass(frozen=True)
class TypeAllocation:
    gold_type: GoldType
    value: Decimal
    share: Decimal


def by_type(holdings: Sequence[GoldHolding], on: date) -> tuple[TypeAllocation, ...]:
    amounts: dict[GoldType, Decimal] = {}
    for holding in holdings:
        if holding.status != 'active' or (holding.acquired_on is not None and holding.acquired_on > on):
            continue
        amounts[holding.gold_type] = amounts.get(holding.gold_type, Decimal('0')) + value(holding, holding.quote, on)
    total = sum(amounts.values(), Decimal('0'))
    result = []
    used = Decimal('0')
    ordered = sorted(amounts.items())
    for index, (kind, amount) in enumerate(ordered):
        if not total:
            share = Decimal('0')
        elif index == len(ordered) - 1:
            share = Decimal('1') - used  # last row absorbs rounding so shares sum to exactly 1
        else:
            share = (amount / total).quantize(Decimal('0.000001'))
        used += share
        result.append(TypeAllocation(kind, amount, share))
    return tuple(result)
