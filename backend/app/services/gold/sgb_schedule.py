"""SGB coupons anchored to the issue day, including the final maturity coupon."""
import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.metals import SgbSeries


def add_months(day: date, months: int) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    month += 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def interest_dates(issue: date, maturity: date) -> list[date]:
    if maturity <= issue:
        raise ValueError("Maturity must follow the issue date")
    result = []
    months = 6
    while (payment := add_months(issue, months)) < maturity:
        result.append(payment)
        months += 6
    result.append(maturity)
    return result


def interest_flows(grams: Decimal, nominal_price: Decimal, rate_pct: Decimal,
                   issue: date, maturity: date, purchase_date: date) -> list[tuple[date, Decimal]]:
    for value in (grams, nominal_price, rate_pct):
        if not isinstance(value, Decimal):
            raise TypeError("SGB amounts must be Decimal")
        if not value.is_finite() or value < 0:
            raise ValueError("SGB amounts must be finite and nonnegative")
    coupon = (grams * nominal_price * rate_pct / Decimal("200")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP)
    return [(day, coupon) for day in interest_dates(issue, maturity) if day >= purchase_date]


def derived_tranches(db: Session) -> list[SgbSeries]:
    return list(db.scalars(select(SgbSeries).where(SgbSeries.issue_date_derived.is_(True))
                           .order_by(SgbSeries.issue_date, SgbSeries.tranche_code)))
