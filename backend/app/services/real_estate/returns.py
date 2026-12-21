"""Property yields and the shared XIRR adapter."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Sequence

from app.services.analytics.xirr import xirr
from app.services.real_estate.rent import RecurringItem, expected_monthly, monthly_amount


@dataclass(frozen=True)
class RentalProperty:
    value: Decimal
    cost: Decimal | None
    items: Sequence[RecurringItem]
    share_pct: Decimal = Decimal(100)
    rented: bool = True
    cost_basis_kind: str = "purchase"

    def __post_init__(self) -> None:
        for name in ("value", "cost", "share_pct"):
            value = getattr(self, name)
            if value is None and name == "cost":
                continue
            if not isinstance(value, Decimal):
                raise TypeError(f"{name} must be Decimal")
            if not value.is_finite() or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
        if self.share_pct > 100:
            raise ValueError("share_pct must be from 0 to 100")


@dataclass(frozen=True)
class RentalYields:
    annual_rent: Decimal
    annual_net_rent: Decimal
    gross_yield: Decimal | None
    yield_on_cost: Decimal | None
    net_yield: Decimal | None


def _percent(income: Decimal, denominator: Decimal | None) -> Decimal | None:
    return income / denominator * 100 if denominator else None


def rental_yields(property: RentalProperty, month: date) -> RentalYields:
    gross = sum((monthly_amount(item, month) for item in property.items if item.kind == "rent"), Decimal(0)) * 12
    net = expected_monthly(property.items, month) * 12
    return RentalYields(gross, net, _percent(gross, property.value),
                        _percent(gross, property.cost), _percent(net, property.value))


@dataclass(frozen=True)
class RentedYieldTable:
    rows: tuple[RentalYields, ...]
    annual_rent: Decimal
    rented_yield: Decimal | None
    all_property_yield: Decimal | None


def rented_yield_table(properties: Sequence[RentalProperty], month: date) -> RentedYieldTable:
    """Weight by owned value; exclude ineligible cost bases from both sides."""
    rows = tuple(rental_yields(property, month) for property in properties)
    annual_rent = rented_value = total_value = Decimal(0)
    for property, row in zip(properties, rows):
        if property.cost_basis_kind not in {"purchase", "estimated_from_rate"}:
            continue
        share = property.share_pct / 100
        total_value += property.value * share
        if property.rented:
            rented_value += property.value * share
            annual_rent += row.annual_rent * share
    return RentedYieldTable(rows, annual_rent, _percent(annual_rent, rented_value),
                           _percent(annual_rent, total_value))


def total_return_with_rent(flows: Sequence[tuple[date, Decimal]], today_value: Decimal,
                           today: date) -> Decimal | None:
    """Return annual XIRR as a fraction (0.12 means 12%), or None.

    Flows are dated signed capital costs and net rent actually received.
    """
    values = list(flows)
    for on, amount in values + [(today, today_value)]:
        if not isinstance(amount, Decimal):
            raise TypeError("Cash flow amounts must be Decimal")
        if not amount.is_finite():
            raise ValueError("Cash flow amounts must be finite")
        if on > today:
            raise ValueError("Cash flows must not be later than today")
    if today_value < 0:
        raise ValueError("today_value must be nonnegative")
    annual_return_fraction = xirr(values + [(today, today_value)])
    return annual_return_fraction
