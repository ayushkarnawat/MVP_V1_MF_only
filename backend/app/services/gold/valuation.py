"""Live gold values; stale prices remain visible with an explicit status."""
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from typing import Literal

from app.services.gold import fine_grams
from app.services.gold.fine_grams import GoldHolding
from app.services.metals.provider import RateQuote


@dataclass(frozen=True)
class HoldingValue:
    value: Decimal
    fine_grams: Decimal
    as_of: date
    status: Literal['current', 'stale']


# A typed price override pins the value; after this many days it is flagged stale so it cannot hide the live rate forever.
OVERRIDE_STALE_DAYS = 90

def value(holding: GoldHolding, quote: RateQuote, on: date) -> Decimal:
    if quote.as_of > on:
        raise ValueError('Gold quote cannot be after the valuation date')
    if holding.acquired_on is not None and holding.acquired_on > on:
        raise ValueError('Holding was not yet acquired')
    resolved = replace(holding, quote=quote)
    if holding.override_on is not None and holding.override_on <= on:
        return holding.override_value
    if holding.gold_type in {'etf', 'fund'}:
        return holding.quantity * holding.nav
    return fine_grams.of(resolved) * quote.price_per_g


def view(holding: GoldHolding, quote: RateQuote, on: date) -> HoldingValue:
    amount = value(holding, quote, on)
    override = holding.override_on is not None and holding.override_on <= on
    return HoldingValue(amount, fine_grams.of(replace(holding, quote=quote)),
                        holding.override_on if override else quote.as_of,
                        'stale' if (override and (on - holding.override_on).days > OVERRIDE_STALE_DAYS) or (not override and quote.stale_business_days > holding.stale_business_days) else 'current')
