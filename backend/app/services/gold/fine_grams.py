"""Resolved gold inputs shared by the pure valuation and performance readers."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from app.models.assets import AssetCashFlow
from app.services.metals.provider import RateQuote

GoldType = Literal['sgb', 'etf', 'fund', 'physical']


@dataclass(frozen=True)
class GoldHolding:
    """Read model: callers resolve units, NAVs, ownership and stored cash flows first.

    Quantity is remaining units, or gross grams for physical gold. Fine grams
    on a rough capture use purity_factor=1. NAV and quote must be 999 inputs.
    """
    id: UUID
    gold_type: GoldType
    quantity: Decimal
    quote: RateQuote
    acquired_on: date | None = None
    nav: Decimal | None = None
    purity_factor: Decimal = Decimal('1')
    cost_basis_kind: str = 'purchase'
    entry_precision: str = 'exact'
    status: str = 'active'
    source: str = 'manual'
    flows: tuple[AssetCashFlow, ...] = ()
    override_value: Decimal | None = None
    override_on: date | None = None
    stale_business_days: int = 3

    def __post_init__(self) -> None:
        for amount in (self.quantity, self.quote.price_per_g, self.nav,
                       self.purity_factor, self.override_value):
            if amount is not None:
                if not isinstance(amount, Decimal):
                    raise TypeError('Gold amounts must be Decimal')
                if not amount.is_finite() or amount < 0:
                    raise ValueError('Gold amounts must be finite and nonnegative')
        if self.quote.price_per_g <= 0 or not 0 < self.purity_factor <= 1:
            raise ValueError('Gold rate and purity must be positive')
        if self.gold_type not in {'sgb', 'etf', 'fund', 'physical'}:
            raise ValueError('Unknown gold type')
        if self.gold_type in {'etf', 'fund'} and (self.nav is None or self.nav <= 0):
            raise ValueError('A positive NAV is required')
        if self.status not in {'active', 'past'}:
            raise ValueError('Unknown holding status')
        if (self.override_value is None) != (self.override_on is None):
            raise ValueError('Override value and date must be supplied together')


def of(holding: GoldHolding) -> Decimal:
    if holding.gold_type == 'sgb':
        return holding.quantity
    if holding.gold_type in {'etf', 'fund'}:
        # ETF grams per unit is derived from NAV / calibrated 999 rate.
        return holding.quantity * holding.nav / holding.quote.price_per_g
    return holding.quantity * holding.purity_factor
