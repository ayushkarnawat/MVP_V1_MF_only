import os
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import JobExecution, JobRegistry
from app.services.admin.cron import DriftReport, IST, drift, fires_between, parse_crontab


@dataclass(frozen=True)
class MissedRun:
    job: str
    expected_at: datetime


@dataclass(frozen=True)
class SnapshotDrift(DriftReport):
    checked_at: datetime
    stale: bool

    @property
    def ok(self) -> bool:
        return not (self.stale or self.missing_in_crontab or self.extra_in_crontab or self.schedule_differs)


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def ensure_watcher_registry(db: Session) -> JobRegistry:
    row = db.get(JobRegistry, "watch-missed-runs")
    values = dict(group="watch-missed-runs", display_name="Missed-run watcher", schedule="*/15 * * * *",
                  owner="ops", expected_minutes=5, late_after_minutes=20, recorded=True)
    if row is None:
        row = JobRegistry(name="watch-missed-runs", **values)
        db.add(row)
    else:
        for key, value in values.items():
            setattr(row, key, value)
    db.flush()
    return row


def _started(db: Session, row: JobRegistry, expected_at: datetime) -> bool:
    return db.scalar(select(JobExecution.id).where(
        JobExecution.job == row.name, JobExecution.status != "missed", JobExecution.dry_run.is_(False),
        JobExecution.started_at >= expected_at - timedelta(minutes=2),
        JobExecution.started_at <= expected_at + timedelta(minutes=row.late_after_minutes + row.expected_minutes)
    ).limit(1)) is not None


def find_missed(db: Session, now: datetime) -> list[MissedRun]:
    now = _utc(now)
    result = []
    registry = db.scalars(select(JobRegistry).where(JobRegistry.enabled.is_(True), JobRegistry.recorded.is_(True))
                          .order_by(JobRegistry.name)).all()
    for row in registry:
        start = max(now - timedelta(hours=36), _utc(row.created_at))
        for slot in fires_between(row.schedule, start, now + timedelta(microseconds=1)):
            expected_at = _utc(slot)
            if expected_at + timedelta(minutes=row.late_after_minutes) <= now and not _started(db, row, expected_at):
                result.append(MissedRun(row.name, expected_at))
    return sorted(result, key=lambda row: (row.expected_at, row.job))


def send_alert(job: str, expected_at: datetime) -> None:
    # Keep the pure watcher independent of the SES client until delivery is needed.
    from app.services.auth.email_provider import SesEmailProvider

    address = os.environ.get("OPS_ALERT_EMAIL", "").strip()
    if not address or settings.email_delivery_mode != "ses":
        raise RuntimeError("Missed-run email delivery is not configured")
    when = expected_at.astimezone(IST).isoformat(timespec="seconds")
    SesEmailProvider().send_email(to=address, subject=f"Unifolio job did not start: {job}",
                                 body=f"The scheduled run of {job} at {when} has no recorded execution.")


def record_and_alert(db: Session, missed: Sequence[MissedRun], now: datetime) -> int:
    now = _utc(now)
    created: list[MissedRun] = []
    try:
        connection = db.connection()
        if connection.dialect.name == "sqlite" and not connection.connection.driver_connection.in_transaction:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        elif connection.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(7006)"))
        for item in missed:
            expected_at = _utc(item.expected_at)
            registry = db.get(JobRegistry, item.job)
            if registry is None:
                raise ValueError("Unknown missed job")
            if not registry.enabled or not registry.recorded or _started(db, registry, expected_at):
                continue
            existing = db.scalar(select(JobExecution.id).where(JobExecution.job == item.job,
                                  JobExecution.expected_at == expected_at, JobExecution.status == "missed").limit(1))
            if existing is not None:
                continue
            try:
                with db.begin_nested():
                    db.add(JobExecution(job=item.job, started_at=now, ended_at=now, status="missed", expected_at=expected_at,
                                        triggered_by="watcher", warnings=["Scheduled run did not start"]))
                    db.flush()
            except IntegrityError:
                existing = db.scalar(select(JobExecution.id).where(JobExecution.job == item.job,
                                      JobExecution.expected_at == expected_at, JobExecution.status == "missed").limit(1))
                if existing is None:
                    raise
                continue
            created.append(MissedRun(item.job, expected_at))
        db.commit()
    except Exception:
        db.rollback()
        raise
    for item in created:
        send_alert(item.job, item.expected_at)
    return len(created)


def read_crontab_snapshot(path: Path) -> tuple[str, datetime] | None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return None
    prefix = "# UNIFOLIO_SNAPSHOT_AT="
    stamp = next((line[len(prefix):] for line in reversed(lines) if line.startswith(prefix)), None)
    if stamp is None:
        return None
    try:
        checked_at = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if checked_at.tzinfo is None:
            return None
    except ValueError:
        return None
    return "\n".join(line for line in lines if not line.startswith(prefix)), _utc(checked_at)


def drift_report(db: Session, path: Path, *, now: datetime | None = None) -> SnapshotDrift | None:
    snapshot = read_crontab_snapshot(path)
    if snapshot is None:
        return None
    contents, checked_at = snapshot
    report = drift(db.scalars(select(JobRegistry)).all(), parse_crontab(contents))
    stale = _utc(now or datetime.now(timezone.utc)) - checked_at > timedelta(hours=26)
    return SnapshotDrift(report.missing_in_crontab, report.extra_in_crontab, report.schedule_differs, checked_at, stale)
