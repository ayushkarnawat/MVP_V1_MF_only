"""Reprice eligible paid outflows in 999 gold; reuse the shared XIRR solver."""
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.services.analytics.xirr import xirr
from app.services.assets.xirr_adapter import to_cashflows
from app.services.gold.cost_basis import visibility
from app.services.gold.fine_grams import GoldHolding


@dataclass(frozen=True)
class SameMoney:
    invested: Decimal
    fine_grams: Decimal
    value: Decimal
    xirr: Decimal | None
    excluded_count: int


def _rate(value: Decimal) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value <= 0:
        raise ValueError('A positive Decimal gold rate is required')
    return value


def compare(holdings: Sequence[GoldHolding], *, on: date, current_rate: Decimal,
            rate_on: Callable[[date], Decimal]) -> SameMoney:
    grams = invested = Decimal('0')
    flows: list[tuple[date, Decimal]] = []
    excluded = 0
    for holding in holdings:
        if holding.acquired_on is not None and holding.acquired_on > on:
            continue
        if holding.cost_basis_kind != 'purchase' or not visibility(holding.cost_basis_kind, holding.entry_precision).show_return:
            excluded += 1
            continue
        paid = [f for f in holding.flows if f.flow_date <= on and not f.is_estimate]
        for day, amount in to_cashflows(paid, None):
            if amount < 0:
                grams += -amount / _rate(rate_on(day))
                invested -= amount
                flows.append((day, amount))
    value = grams * _rate(current_rate)
    eligible_span = flows and (on - min(day for day, _ in flows)).days >= 365
    return SameMoney(invested, grams, value,
                     xirr([*flows, (on, value)]) if eligible_span else None, excluded)


@dataclass(frozen=True)
class MonthChange:
    gain: Decimal
    rate_change_pct: Decimal


def this_month(*, opening_value: Decimal, closing_value: Decimal, net_contributions: Decimal,
               opening_rate: Decimal, closing_rate: Decimal) -> MonthChange:
    """Caller supplies month-opening values and signed capital added less removed.

    Net contributions exclude income, so interest remains part of the month's gain.
    Returns numbers for the approved GR-30 line; formatting belongs to the screen.
    """
    for value in (opening_value, closing_value, net_contributions):
        if not isinstance(value, Decimal) or not value.is_finite():
            raise ValueError('Month values must be finite Decimals')
    return MonthChange(closing_value - opening_value - net_contributions,
                       (_rate(closing_rate) / _rate(opening_rate) - 1) * 100)
