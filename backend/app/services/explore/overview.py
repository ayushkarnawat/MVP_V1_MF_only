"""Public fund facts from stored reference data only."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme, SchemeAaum
from app.services.analytics.risk_metrics import years_ago
from app.services.explore.glance import Glance, GlanceBenchmarkUnavailable, GlanceRankUnavailable, glance_for
from app.services.explore.history_status import HistoryStatus, status_for
from app.services.explore.report_card import (
    Unavailable, ReportCard, NumbersWithContext, WhatChanged,
    resolve, report_card_for, numbers_with_context_for, what_changed,
)
from app.services.fund_page.returns import _return_pct
from app.services.fund_page.summary import _latest_cached_on_or_before, _latest_ter_for_scheme


class Facts(BaseModel):
    nav: Decimal | None = None
    nav_date: date | None = None
    size: Decimal | None = None
    # Additive (22 Dec 2026): the period end the fund size belongs to; sizes are published once a quarter.
    size_date: date | None = None
    cost: Decimal | None = None
    return_3y_pct: Decimal | None = None
    low_52_week: Decimal | None = None
    high_52_week: Decimal | None = None
    first_price_date: date | None = None


class OverviewResult(BaseModel):
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    facts: Facts
    glance: Glance
    report_card: ReportCard | Unavailable = Field(default_factory=Unavailable)
    what_changed: WhatChanged | Unavailable = Field(default_factory=Unavailable)
    numbers_with_context: NumbersWithContext | Unavailable = Field(default_factory=Unavailable)
    # Additive (15 Dec 2026): whether the fund has enough stored prices for return, risk and rank figures.
    history_status: HistoryStatus


def overview(db: Session, user_id: UUID, scheme_id: UUID, *, now: datetime | None = None) -> OverviewResult:
    now = now if now is not None else datetime.now(timezone.utc)
    if db.get(Scheme, scheme_id) is None:
        raise HTTPException(404, "Scheme not found.")
    latest = _latest_cached_on_or_before(db, scheme_id, now.date())
    first = db.scalars(select(NavHistory).where(
        NavHistory.scheme_id == scheme_id, NavHistory.date <= now.date(),
    ).order_by(NavHistory.date).limit(1)).first()
    aaum = db.scalars(select(SchemeAaum).where(SchemeAaum.scheme_id == scheme_id)
                      .order_by(SchemeAaum.reference_period.desc()).limit(1)).first()
    ter = _latest_ter_for_scheme(db, scheme_id)
    recent = list(db.scalars(select(NavHistory.nav).where(
        NavHistory.scheme_id == scheme_id, NavHistory.date >= now.date() - timedelta(days=365),
        NavHistory.date <= now.date(),
    )))
    return_3y = None
    if latest is not None and first is not None:
        start = years_ago(latest.date, 3)
        if first.date <= start:
            base = _latest_cached_on_or_before(db, scheme_id, start)
            if base is not None and base.nav > 0 and latest.nav >= 0:
                value = _return_pct((base.date, base.nav), (latest.date, latest.nav), annualised=True)
                return_3y = Decimal(value) if value is not None else None
    resolved = resolve(db, scheme_id)
    history = status_for(db, scheme_id, now.date())
    glance = glance_for(db, scheme_id, resolved, now=now)
    report_card = report_card_for(db, scheme_id, resolved, now=now, expense_ratio=ter)
    numbers = numbers_with_context_for(db, resolved, now=now, expense_ratio=ter)
    if not history.sufficient:
        # Too few prices for an honest figure: withhold the 3Y return, the rank, the benchmark comparison and
        # the peer report (they can also be built from a stored row older than this rule). Prices stay.
        return_3y = None
        if glance.category_rank is not None:
            glance.category_rank = GlanceRankUnavailable(reason="not_ranked")
        if glance.benchmark.status == "ready":  # an existing unavailable reason is already honest; keep it
            glance.benchmark = GlanceBenchmarkUnavailable(reason="short_history")
        report_card = report_card_for(db, scheme_id, None, now=now, expense_ratio=ter)
        numbers = numbers_with_context_for(db, None, now=now, expense_ratio=ter)
    return OverviewResult(
        scheme_id=scheme_id, as_of=now.date(), computed_at=now, history_status=history,
        glance=glance,
        report_card=report_card,
        what_changed=what_changed(db, scheme_id, None, now=now),
        numbers_with_context=numbers,
        facts=Facts(
            nav=latest.nav if latest else None, nav_date=latest.date if latest else None,
            size=aaum.aaum_value if aaum else None,
            size_date=aaum.reference_period if aaum else None, cost=ter[0] if ter else None,
            return_3y_pct=return_3y, low_52_week=min(recent) if recent else None,
            high_52_week=max(recent) if recent else None, first_price_date=first.date if first else None,
        ),
    )
