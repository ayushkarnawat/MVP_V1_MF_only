import json
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any, NoReturn

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import JobExecution, JobRegistry
from app.models.news import JobRun
from app.services.admin.audit import scrub
from app.services.admin.crypto import redact


_WARN = re.compile(r"\b(?:[A-Z][A-Z0-9_]*_ALERT|NAV_PROBLEM)\b")
_ALIASES = {"refresh_news": ("news-refresh", "news-refresh-catchup"), "refresh_filings_book_value": ("filings-book-value",)}


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _reject_nonfinite(value: str) -> NoReturn:
    raise ValueError("Nonfinite count")


def start_execution(db: Session, job: str, *, triggered_by: str, expected_at: datetime | None = None,
                    params: Mapping[str, Any] | None = None, dry_run: bool = False, now: datetime | None = None) -> int:
    if db.get(JobRegistry, job) is None:
        raise ValueError("Unknown recorded job")
    row = JobExecution(job=job, started_at=_utc(now or datetime.now(timezone.utc)), status="running",
                       triggered_by=triggered_by, expected_at=expected_at, params=scrub(dict(params or {})), dry_run=dry_run)
    db.add(row)
    db.flush()
    return row.id


def end_execution(db: Session, execution_id: int, *, exit_code: int, output: str,
                  now: datetime | None = None) -> JobExecution:
    row = db.scalar(select(JobExecution).where(JobExecution.id == execution_id).with_for_update()
                    .execution_options(populate_existing=True))
    if row is None:
        raise ValueError("Unknown execution")
    if row.ended_at is not None:
        return row
    warnings = [redact(line) for line in output.splitlines() if _WARN.search(line)][:50]
    counts: dict[str, Any] = {}
    for line in output.splitlines():
        if line.startswith("JOB_SUMMARY "):
            try:
                value = json.loads(line.removeprefix("JOB_SUMMARY "), parse_float=str,
                                   parse_constant=_reject_nonfinite)
                if isinstance(value, dict):
                    counts = scrub(value)
            except (ValueError, TypeError):
                continue
    row.status = "failed" if exit_code != 0 else "attention" if warnings else "ok"
    row.exit_code = exit_code
    row.ended_at = _utc(now or datetime.now(timezone.utc))
    row.warnings = warnings
    row.counts = counts
    row.log_excerpt = redact(output[-8000:])[-8000:]
    db.flush()
    return row


def last_success_at(db: Session, job: str) -> datetime | None:
    legacy = next((key for key, names in _ALIASES.items() if job in names), job)
    names = _ALIASES.get(job, (job,))
    old = db.scalar(select(JobRun.last_success_at).where(JobRun.job_name == legacy))
    latest = db.scalar(select(func.max(JobExecution.ended_at)).where(JobExecution.job.in_(names),
                        JobExecution.status.in_(["ok", "attention"]), JobExecution.dry_run.is_(False)))
    values = [_utc(value) for value in (old, latest) if value is not None]
    return max(values) if values else None


def set_progress(db: Session, execution_id: int, **counts: int) -> None:
    if any(type(value) is not int or value < 0 for value in counts.values()):
        raise ValueError("Progress counts must be nonnegative integers")
    row = db.scalar(select(JobExecution).where(JobExecution.id == execution_id).with_for_update()
                    .execution_options(populate_existing=True))
    if row is None or row.status != "running" or row.ended_at is not None:
        raise ValueError("Execution is not running")
    row.counts = {**row.counts, **counts}
    db.flush()
