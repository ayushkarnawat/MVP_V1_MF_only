"""Shared risk-free reader for fund risk, Scorer and Explore.

T-bill observations are percent yields, not index levels. Average only the
stored observations in the requested window; missing dates carry no weight.
"""

from collections.abc import Sequence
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


def risk_free_month_end_mean(db: Session, month_ends: Sequence[date]) -> Decimal | None:
    """Mean month-end percent yield converted to an effective annual fraction."""
    if not month_ends:
        return None
    anchors = sorted(month_ends)
    query = _series_query(db, anchors[-1])
    seed_date = query.with_only_columns(BenchmarkIndexHistory.date).where(
        BenchmarkIndexHistory.date <= anchors[0]
    ).order_by(BenchmarkIndexHistory.date.desc()).limit(1).scalar_subquery()
    rows = db.execute(
        query.where(BenchmarkIndexHistory.date >= seed_date)
        .order_by(BenchmarkIndexHistory.date)
    ).all()
    if not rows:
        return None
    latest = rows[-1].date
    max_age = get_setting(db, 'risk_free.max_age_days', 10, on=anchors[-1])
    if (anchors[-1] - latest).days > max_age:
        return None
    current = rows[0].value
    total = Decimal(0)
    index = 0
    for anchor in anchors:
        while index < len(rows) and rows[index].date <= anchor:
            current = rows[index].value
            index += 1
        total += current
    mean = total / Decimal(len(anchors))
    return (1 + mean / 100 * 91 / 365) ** (Decimal(365) / 91) - 1
