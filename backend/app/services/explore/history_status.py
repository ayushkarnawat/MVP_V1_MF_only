"""Whether a fund has enough price history for Explore's return, risk and rank figures.

Owner decision 15 Dec 2026: a fund with fewer stored prices than `explore.backfill_min_depth`
(60 by default; legacy Income series, fixed-term plans, matured funds, brand-new index funds)
gets an honest notice instead of returns, risk numbers or a rank. The count is of stored NAV
rows (days with a price), the same measure the backfill uses, not the calendar span: a legacy
series with 40 prices spread over ten years is as thin as a fund launched last month.
"""
from collections.abc import Iterable
from datetime import date
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory
from app.services.settings import get_setting

DEFAULT_MIN_DEPTH = 60  # Same default as explore.backfill_min_depth (settings.py, dashboard/nav.py).
SHORT_HISTORY = "insufficient_history"  # The stored eligibility value the metrics job writes.


class HistoryStatus(BaseModel):
    sufficient: bool
    nav_days: int
    since: date | None = None


def min_depth(db: Session, on: date) -> int:
    return get_setting(db, "explore.backfill_min_depth", DEFAULT_MIN_DEPTH, on=on)


def nav_counts(db: Session, ids: Iterable[UUID], on: date) -> dict[UUID, tuple[int, date]]:
    """Stored prices up to `on` and the first price date, per scheme; a scheme with none is absent."""
    ids = list(ids)
    if not ids:
        return {}
    rows = db.execute(select(NavHistory.scheme_id, func.count(NavHistory.date), func.min(NavHistory.date))
                      .where(NavHistory.scheme_id.in_(ids), NavHistory.date <= on)
                      .group_by(NavHistory.scheme_id))
    return {scheme_id: (count, first) for scheme_id, count, first in rows}


def status_for(db: Session, scheme_id: UUID, on: date) -> HistoryStatus:
    count, first = nav_counts(db, [scheme_id], on).get(scheme_id, (0, None))
    return HistoryStatus(sufficient=count >= min_depth(db, on), nav_days=count, since=first)
