"""Gold benchmark percentages from stored, calibrated 999 rates only."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import MetalRate


def _rate(db: Session, on: date) -> Decimal | None:
    return db.scalar(select(MetalRate.price_per_g).where(
        MetalRate.metal == 'gold', MetalRate.purity_code == '24k',
        MetalRate.method == 'etf_nav_derived', MetalRate.rate_date <= on,
        MetalRate.rate_date >= on - timedelta(days=7),
    ).order_by(MetalRate.rate_date.desc()).limit(1))


def gold_returns(db: Session, on: date) -> dict[str, Decimal]:
    current = _rate(db, on)
    if current is None or current <= 0:
        return {}
    result = {}
    for years in (1, 3, 5, 10):
        # February 29 anniversaries clamp to February 28 in a non-leap year.
        try:
            then = on.replace(year=on.year - years)
        except ValueError:
            then = date(on.year - years, 2, 28)
        past = _rate(db, then)
        if past is not None and past > 0:
            result[f'{years}Y'] = ((current / past) ** (Decimal('1') / years) - 1) * 100
    return result
