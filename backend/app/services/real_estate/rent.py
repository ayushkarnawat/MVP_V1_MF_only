"""Monthly expected rent and expenses, independent of persistence.

A lease counts for a month only if it is in force on that month's last day.
The leaseholder at month end earns the whole month, without proration.
"""
from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Iterable, Literal


@dataclass(frozen=True)
class RecurringItem:
    kind: Literal["rent", "maintenance", "property_tax", "insurance", "repairs"]
    amount: Decimal
    from_date: date
    to_date: date | None = None
    frequency: Literal["monthly", "annual"] = "monthly"
    deposit: Decimal = Decimal(0)
    escalation_pct: Decimal = Decimal(5)
    renewal_months: int = 11
    vacancy_months_per_year: int = 0

    def __post_init__(self) -> None:
        for name in ("amount", "deposit", "escalation_pct"):
            value = getattr(self, name)
            if not isinstance(value, Decimal):
                raise TypeError(f"{name} must be Decimal")
            if not value.is_finite() or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
        if self.kind not in {"rent", "maintenance", "property_tax", "insurance", "repairs"}:
            raise ValueError("Unknown recurring item kind")
        if self.frequency not in {"monthly", "annual"}:
            raise ValueError("frequency must be monthly or annual")
        if type(self.renewal_months) is not int or self.renewal_months <= 0:
            raise ValueError("renewal_months must be a positive integer")
        if type(self.vacancy_months_per_year) is not int or not 0 <= self.vacancy_months_per_year <= 12:
            raise ValueError("vacancy_months_per_year must be from 0 to 12")
        if self.to_date is not None and self.to_date < self.from_date:
            raise ValueError("to_date must not precede from_date")


def monthly_amount(item: RecurringItem, month: date) -> Decimal:
    """Month-end run rate, without partial-month proration; closing dates inclusive."""
    on = month.replace(day=monthrange(month.year, month.month)[1])
    if on < item.from_date or (item.to_date is not None and on > item.to_date):
        return Decimal(0)
    elapsed = (on.year - item.from_date.year) * 12 + on.month - item.from_date.month
    amount = item.amount / (12 if item.frequency == "annual" else 1)
    if item.kind == "rent":
        amount *= (1 + item.escalation_pct / 100) ** (elapsed // item.renewal_months)
        amount *= Decimal(12 - item.vacancy_months_per_year) / 12
    return amount


def expected_monthly(items: Iterable[RecurringItem], month: date) -> Decimal:
    """Expected net rent; deposits and EMI payments do not enter rental income."""
    return sum((monthly_amount(item, month) * (1 if item.kind == "rent" else -1)
                for item in items), Decimal(0))
