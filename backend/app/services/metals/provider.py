from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class RateQuote:
    price_per_g: Decimal
    as_of: date
    method: str
    label: str
    low_confidence: bool
    stale_business_days: int
    anchor_warning: bool = False
    label_blocked: bool = False
    inputs_count: int = 0
    spread_pct: Decimal = Decimal('0')


class MetalRateProvider(Protocol):
    def rate(self, metal: str, purity: str, on: date) -> RateQuote | None: ...
