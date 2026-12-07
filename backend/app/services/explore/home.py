"""Market counters from stored reference data only."""
from datetime import date, datetime, timezone

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme
from app.services.explore.search import _eligible


class HomeResult(BaseModel):
    fund_houses: int
    categories: int
    latest_price_date: date | None
    as_of: date
    computed_at: datetime


def home(db: Session, *, now: datetime | None = None) -> HomeResult:
    now = now if now is not None else datetime.now(timezone.utc)
    fund_houses, categories = db.execute(select(
        func.count(func.distinct(Scheme.amc_name)),
        func.count(func.distinct(func.nullif(Scheme.sebi_category, ""))),
    ).where(Scheme.is_active.is_(True), _eligible())).one()
    # The (scheme_id, date) PK supports one backwards index lookup per scheme,
    # as in dashboard.nav._latest_cached_on_or_before; never aggregate all NAV rows.
    latest_for_scheme = select(NavHistory.date).where(
        NavHistory.scheme_id == Scheme.id,
    ).order_by(NavHistory.date.desc()).limit(1).correlate(Scheme).scalar_subquery()
    latest_price_date = db.scalar(select(func.max(latest_for_scheme)).select_from(Scheme))
    return HomeResult(
        fund_houses=fund_houses, categories=categories, latest_price_date=latest_price_date,
        as_of=now.date(), computed_at=now,
    )
