"""Shared risk-free reader for fund risk, Scorer and Explore.

T-bill observations are percent yields, not index levels. Average only the
stored observations in the requested window; missing dates carry no weight.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.settings import get_setting


@dataclass(frozen=True)
class RiskFree:
    rate: Decimal
    source: Literal["series", "fallback"]
    label: str
    points: int


def _series_query(db: Session, on: date):
    series = get_setting(db, "risk_free.series", "tbill_91d", on=on)
    return select(BenchmarkIndexHistory.date, BenchmarkIndexHistory.value).where(
        BenchmarkIndexHistory.index_name == series,
        BenchmarkIndexHistory.return_type == BenchmarkReturnType.PRICE,
        BenchmarkIndexHistory.date <= on,
    )


def risk_free_for_period(db: Session, start: date, end: date) -> RiskFree:
    rows = db.execute(
        _series_query(db, end).where(BenchmarkIndexHistory.date >= start)
    ).all()
    points = len(rows)
    if points < 5:
        rate = settings.risk_free_rate
        return RiskFree(rate, "fallback", f"Configured fallback, {rate * 100:.2f}%", points)
    percent = sum((row.value for row in rows), Decimal("0")) / Decimal(points)
    return RiskFree(
        (percent / Decimal("100")).normalize(), "series",
        f"91-day T-bill, {percent:.2f}% average over the period", points,
    )


def risk_free_latest(db: Session, on: date) -> tuple[date, Decimal] | None:
    """Latest stored observation on or before ``on``, retaining percent units."""
    row = db.execute(
        _series_query(db, on).order_by(BenchmarkIndexHistory.date.desc()).limit(1)
    ).first()
    return (row.date, row.value) if row is not None else None
