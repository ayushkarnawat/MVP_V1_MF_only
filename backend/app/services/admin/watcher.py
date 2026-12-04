import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func, select, text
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


@dataclass(frozen=True)
class MissedSummary:
    job: str
    count: int
    first: datetime
    last: datetime


@dataclass(frozen=True)
class AlertOutcome:
    recorded: int
    emails_sent: int
    send_failed: bool


# Hard cap on how far back one run looks. The old 36-hour window turned an outage into one email per
# missed slot of every frequent job (about 80 an hour, far past the SES sandbox's 200 a day); slots older
# than this are simply not judged, which is the accepted trade-off.
LOOKBACK_CAP = timedelta(hours=2)
WATCHER_JOB = "watch-missed-runs"


def _last_watcher_success(db: Session, now: datetime) -> datetime | None:
    value = db.scalar(select(func.max(JobExecution.started_at)).where(
        JobExecution.job == WATCHER_JOB, JobExecution.status.in_(["ok", "attention"]),
        JobExecution.dry_run.is_(False), JobExecution.started_at < now))
    return None if value is None else _utc(value)


def find_missed(db: Session, now: datetime) -> list[MissedRun]:
    now = _utc(now)
    result = []
    floor = now - LOOKBACK_CAP
    last_success = _last_watcher_success(db, now)
    registry = db.scalars(select(JobRegistry).where(JobRegistry.enabled.is_(True), JobRegistry.recorded.is_(True))
                          .order_by(JobRegistry.name)).all()
    for row in registry:
        start = max(floor, _utc(row.created_at))
        if last_success is not None:
            # The previous successful run could only judge slots already past their lateness allowance, so
            # step back by that allowance (plus a minute of slack) rather than starting exactly at its start.
            start = max(start, last_success - timedelta(minutes=row.late_after_minutes + 1))
        for slot in fires_between(row.schedule, start, now + timedelta(microseconds=1)):
            expected_at = _utc(slot)
            if expected_at + timedelta(minutes=row.late_after_minutes) <= now and not _started(db, row, expected_at):
                result.append(MissedRun(row.name, expected_at))
    return sorted(result, key=lambda row: (row.expected_at, row.job))


def summarize(missed: Sequence[MissedRun]) -> list[MissedSummary]:
    grouped: dict[str, list[datetime]] = {}
    for item in missed:
        grouped.setdefault(item.job, []).append(_utc(item.expected_at))
    return [MissedSummary(job, len(slots), min(slots), max(slots)) for job, slots in sorted(grouped.items())]


def send_summary(summaries: Sequence[MissedSummary]) -> None:
    # Keep the pure watcher independent of the SES client until delivery is needed.
    from app.services.auth.email_provider import SesEmailProvider

    address = os.environ.get("OPS_ALERT_EMAIL", "").strip()
    if not address or settings.email_delivery_mode != "ses":
        raise RuntimeError("Missed-run email delivery is not configured")

    def when(value: datetime) -> str:
        return value.astimezone(IST).isoformat(timespec="seconds")

    subject = (f"Unifolio job did not start: {summaries[0].job}" if len(summaries) == 1
               else f"Unifolio jobs did not start: {len(summaries)} jobs")
    lines = [f"{row.job}: {row.count} missed run{'s' if row.count != 1 else ''}, first {when(row.first)}, last {when(row.last)}"
             for row in summaries]
    body = ("These scheduled runs have no recorded execution:\n\n" + "\n".join(lines)
            + "\n\nEach slot is recorded as a missed run in Admin, Jobs.")
    SesEmailProvider().send_email(to=address, subject=subject, body=body)


def record_and_alert(db: Session, missed: Sequence[MissedRun], now: datetime) -> AlertOutcome:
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
    if not created:
        return AlertOutcome(0, 0, False)
    # One summary per run, never one email per slot. The rows are already committed, so a failed send
    # loses nothing: they stay visible in Admin, and the job still exits 0 instead of triggering a
    # "watch-missed-runs failed" email every 15 minutes. The *_ALERT token marks the run "attention".
    try:
        send_summary(summarize(created))
    except Exception as exc:
        print(f"MISSED_RUN_EMAIL_ALERT send_failed error={type(exc).__name__} recorded={len(created)}", file=sys.stderr)
        return AlertOutcome(len(created), 0, True)
    return AlertOutcome(len(created), 1, False)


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
