"""Debt Today contribution and the class-history Reference view."""
import uuid
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.admin import JobExecution
from app.models.reference import FundClassLog, Scheme
from app.services.admin.cron import IST
from app.services.admin import today as view
from app.services.admin.today import TodayContribution, _utc
from app.services.analytics import debt_file_alerts
from app.services.analytics.risk_free import risk_free_latest
from app.services.settings import get_setting


def _class(row: FundClassLog) -> dict[str, str | None]:
    return {key: getattr(row, key) for key in ("asset_class", "debt_type", "tax_class", "source")}


def classes_changed(db: Session, *, since: date | None = None, on: date) -> list[dict[str, Any]]:
    run = None
    if since is None:
        cutoff = datetime.combine(on+timedelta(days=1), time.min, tzinfo=IST)
        run = db.scalar(select(JobExecution).where(
            JobExecution.job == "classify-funds-daily",
            JobExecution.status.in_(("ok", "attention")), JobExecution.dry_run.is_(False),
            JobExecution.ended_at.is_not(None),
            JobExecution.ended_at < cutoff,
        ).order_by(JobExecution.started_at.desc(), JobExecution.id.desc()).limit(1))
    query = select(FundClassLog).where(FundClassLog.seen_on <= on)
    if run is not None:
        query = query.where(or_(FundClassLog.seen_at.is_(None), FundClassLog.seen_at <= run.ended_at))
    history: dict[uuid.UUID, list[FundClassLog]] = {}
    for row in db.scalars(query.order_by(
        FundClassLog.scheme_id, FundClassLog.seen_on.desc(), FundClassLog.seen_at.desc(), FundClassLog.id.desc(),
    )):
        history.setdefault(row.scheme_id, []).append(row)
    if since is None:
        since = (_utc(run.started_at).astimezone(IST).date() if run is not None else
                 max((rows[0].seen_on for rows in history.values()), default=on))
    result = []
    for scheme_id, rows in history.items():
        if run is not None and (rows[0].seen_at is None or _utc(rows[0].seen_at) < _utc(run.started_at)):
            continue
        if len(rows) < 2 or rows[0].seen_on < since or _class(rows[0]) == _class(rows[1]):
            continue
        scheme = db.get(Scheme, scheme_id)
        if scheme is not None:
            result.append({"scheme_id": scheme_id, "name": scheme.name, "heading": scheme.sebi_category,
                           "before": _class(rows[1]), "now": _class(rows[0]), "seen_on": rows[0].seen_on})
    return sorted(result, key=lambda row: (row["name"], str(row["scheme_id"])))


def contribution(db: Session, now: datetime) -> TodayContribution:
    from app.services.admin.today_modules import _line

    on = _utc(now).astimezone(IST).date()
    lines = []
    alerts = debt_file_alerts.rating_alert_state(db)
    houses = sorted({row.house for row in alerts})
    if houses:
        lines.append(_line("Debt files", "Debt files read without a rating column: "
                           f"{len(houses)} house{'s' if len(houses) != 1 else ''} ({', '.join(houses)})",
                           # Jobs, not Data pipelines: that admin page is not built yet (fix/admin-rc6), and
                           # the monthly disclosure job's warnings on the Jobs page name the same houses.
                           "jobs"))
    newest = risk_free_latest(db, on)
    limit = get_setting(db, "risk_free.max_age_days", 10, on=on)
    days = (on-newest[0]).days if newest is not None else None
    if days is None or days > limit:
        detail = f"{days} days" if days is not None else "no stored observations"
        lines.append(_line("Risk-free series", f"91-day T-bill series is older than its limit: {detail}",
                           "jobs", "neg"))
    count = len(classes_changed(db, on=on))
    if count:
        lines.append(_line("Fund classes", f"Funds whose class changed since the last run: {count} "
                           f"fund{'s' if count != 1 else ''}", "reference", "info"))
    return TodayContribution(None, lines, [])


def register_provider() -> None:
    if "debt" not in view._PROVIDERS:
        view.register_today_provider("debt", 80, contribution)
