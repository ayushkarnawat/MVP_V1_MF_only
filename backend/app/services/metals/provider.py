from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol

from sqlalchemy.orm import Session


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


class EtfDerivedProvider:
    def __init__(self, db: Session):
        self.db = db

    def rate(self, metal: str, purity: str, on: date) -> RateQuote | None:
        from app.services.metals.rate_engine import RateUnavailable, daily_rate

        if metal != 'gold':
            return None
        try:
            return daily_rate(self.db, on, purity)
        except RateUnavailable:
            return None
