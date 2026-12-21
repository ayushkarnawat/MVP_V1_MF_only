"""Capital appreciation and CAGR; rent returns use the existing returns module."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.assets import Asset
from app.services.real_estate.cost import total_invested
from app.services.real_estate.value_feed import current_value, latest_on, older_than_five_years


@dataclass(frozen=True)
class Appreciation:
    gain: Decimal
    appreciation_pct: Decimal
    cagr_pct: Decimal | None


def calculate(db: Session, asset: Asset, on: date) -> Appreciation | None:
    if asset.entry_precision == 'rough' or asset.cost_basis_kind not in {'purchase', 'estimated_from_rate'}:
        return None
    anchor = latest_on(db, asset, on)
    if anchor is None or (anchor.source == 'purchase' and older_than_five_years(anchor.as_of, on)):
        return None
    view = current_value(db, asset, on)
    invested = total_invested(db, asset, on)
    if view.value is None or invested <= 0:
        return None
    ratio = view.value / invested
    days = (on - asset.acquired_on).days if asset.acquired_on else 0
    cagr = (ratio ** (Decimal(365) / days) - 1) * 100 if days > 0 else None
    return Appreciation(view.value - invested, (ratio - 1) * 100, cagr)
