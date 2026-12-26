import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import JobExecution, JobRegistry
from app.services.admin.audit import scrub
from app.services.admin.cron import IST, describe, next_fire
from app.services.admin.crypto import redact
from app.services.admin.job_catalog import CATALOG
from app.services.admin.watcher import drift_report


JobStatus = Literal["running", "ok", "attention", "failed", "missed"]


class TodayTile(BaseModel):
    key: str
    label: str
    value: str
    tone: Literal["neutral", "pos", "warn", "neg"]
    note: str


class NeedLine(BaseModel):
    kind_label: str
    tone: Literal["warn", "neg", "info", "muted"]
    text: str
    link_label: str
    link: str


class DataBar(BaseModel):
    label: str
    value_text: str
    pct: int = Field(ge=0, le=100)
    tone: Literal["primary", "warn"]


class RunRow(BaseModel):
    id: int
    job: str
    started_at: datetime
    ended_at: datetime | None
    status: JobStatus
    took_seconds: int | None
    counts: dict[str, str | int]
    warnings: list[str]
    triggered_by: str


class RunRowWithLog(RunRow):
    log_excerpt: str


class RunPage(BaseModel):
    rows: list[RunRowWithLog | RunRow]
    next: int | None


class NeedsAPerson(BaseModel):
    lines: list[NeedLine]
    count: int


class TodayPage(BaseModel):
    generated_at: datetime
    tiles: list[TodayTile]
    needs_a_person: NeedsAPerson
    data_this_month: list[DataBar]
    recent_runs: list[RunRow]


@dataclass(frozen=True)
class TodayContribution:
    tile: TodayTile | None
    lines: list[NeedLine]
    bars: list[DataBar]


class JobRow(BaseModel):
    job: str
    group: str
    display_name: str
    schedule_text: str
    last_run_at: datetime | None
    took_seconds: int | None
    status: JobStatus
    warnings: list[str]
    next_at: datetime | None
    can_run_now: bool
    has_dry_run: bool


class JobSummary(BaseModel):
    runs_today: int
    failed: int
    warnings: int
    missed: int


class DriftView(BaseModel):
    checked_at: datetime
    ok: bool
    missing_in_crontab: list[str]
    extra_in_crontab: list[str]
    schedule_differs: list[str]


class JobsResponse(BaseModel):
    summary: JobSummary
    rows: list[JobRow]
    drift: DriftView | None


_PROVIDERS: dict[str, tuple[int, Callable[[Session, datetime], TodayContribution]]] = {}


def register_today_provider(key: str, order: int, fn: Callable[[Session, datetime], TodayContribution]) -> None:
    if key in _PROVIDERS:
        raise ValueError("Today provider already registered")
    _PROVIDERS[key] = (order, fn)


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _took(row: JobExecution) -> int | None:
    return max(0, int((_utc(row.ended_at) - _utc(row.started_at)).total_seconds())) if row.ended_at else None


def _counts(values: dict[str, Any]) -> dict[str, str | int]:
    result: dict[str, str | int] = {}
    for key, value in scrub(values).items():
        if type(value) is int:
            result[key] = value
        elif isinstance(value, str):
            result[key] = redact(value)
        else:
            result[key] = redact(json.dumps(value, sort_keys=True, separators=(",", ":")))
    return result


def run_row(row: JobExecution, *, include_log: bool = False) -> RunRow | RunRowWithLog:
    values = dict(id=row.id, job=row.job, started_at=_utc(row.started_at), ended_at=_utc(row.ended_at) if row.ended_at else None,
                  status=row.status, took_seconds=_took(row), counts=_counts(row.counts),
                  warnings=[redact(value) for value in row.warnings], triggered_by=row.triggered_by)
    return RunRowWithLog(**values, log_excerpt=redact(row.log_excerpt)) if include_log else RunRow(**values)


def _day_runs(db: Session, now: datetime) -> list[JobExecution]:
    local = now.astimezone(IST)
    start = local.replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    return list(db.scalars(select(JobExecution).where(JobExecution.started_at >= start, JobExecution.started_at <= now,
                                                     JobExecution.dry_run.is_(False)).order_by(JobExecution.id)))


def _jobs(db: Session, now: datetime) -> TodayContribution:
    rows = _day_runs(db, now)
    successful = sum(row.status in {"ok", "attention"} for row in rows)
    failed = [row for row in rows if row.status == "failed"]
    missed = [row for row in rows if row.status == "missed"]
    attention = [row for row in rows if row.status == "attention"]
    notes = []
    for label, group in (("failed", failed), ("missed", missed)):
        if group:
            notes.append(f"{len(group)} {label}: " + ", ".join(sorted({row.job for row in group})))
    if not notes and attention:
        notes.append(f"{len(attention)} need attention")
    tile = TodayTile(key="jobs", label="Jobs today", value=f"{successful} of {len(rows)}",
                     tone="neg" if failed or missed else "warn" if attention else "pos" if rows else "neutral",
                     note="; ".join(notes))
    lines = [NeedLine(kind_label="Failed job" if row.status == "failed" else "Missed run", tone="neg",
                      text=f"{row.job} {'failed' if row.status == 'failed' else 'did not start'}", link_label="Jobs & schedules →", link="/admin/jobs")
             for row in [*failed, *missed]]
    last = db.scalar(select(JobExecution).where(JobExecution.job == "watch-missed-runs", JobExecution.status != "missed",
                                               JobExecution.dry_run.is_(False)).order_by(JobExecution.started_at.desc()).limit(1))
    registry = db.get(JobRegistry, "watch-missed-runs")
    baseline = _utc(last.started_at) if last else _utc(registry.created_at) if registry else None
    if baseline is None or now - baseline > timedelta(minutes=45):
        text = (f"The missed-run watcher has not run for {max(0, int((now - baseline).total_seconds() // 60))} minutes"
                if baseline is not None else "The missed-run watcher has not been registered")
        lines.append(NeedLine(kind_label="Missed-run watcher", tone="warn", text=text, link_label="Jobs & schedules →", link="/admin/jobs"))
    return TodayContribution(tile, lines, [])


register_today_provider("jobs", 0, _jobs)


def _radar(db: Session, now: datetime) -> TodayContribution:
    from app.services.reg_watch.admin import waiting_count

    count = waiting_count(db)
    return TodayContribution(TodayTile(key='radar', label='Rule radar', value=str(count),
                                      tone='warn' if count else 'neutral',
                                      note='Need a decision' if count else 'Nothing waiting'), [], [])


register_today_provider('radar', -1, _radar)


def today(db: Session, now: datetime) -> TodayPage:
    now = _utc(now)
    tiles, lines, bars = [], [], []
    for key, (_, provider) in sorted(_PROVIDERS.items(), key=lambda entry: (entry[1][0], entry[0])):
        try:
            with db.begin_nested():
                contribution = provider(db, now)
        except Exception:
            label = {"sources": "Outside sources", "factsheets": "Factsheets", "mfcentral": "MF Central hits",
                     "email": "Emails sent, 24 h"}.get(key, key.replace("_", " ").capitalize())
            line_only = key in {"privacy", "reference", "system"}
            contribution = TodayContribution(None if line_only else TodayTile(key=key, label=label, value="—", tone="warn", note="Could not be read"),
                            [NeedLine(kind_label=label, tone="warn", text="Could not be read", link_label="Review →",
                                      link="/admin/" + key if line_only else "/admin")], [])
        if contribution.tile is not None:
            tiles.append(contribution.tile)
        lines.extend(contribution.lines)
        bars.extend(contribution.bars)
    rows = db.scalars(select(JobExecution).where(JobExecution.started_at >= now - timedelta(hours=24), JobExecution.started_at <= now)
                      .order_by(JobExecution.started_at.desc(), JobExecution.id.desc())).all()
    return TodayPage(generated_at=now, tiles=tiles, needs_a_person=NeedsAPerson(lines=lines, count=len(lines)),
                     data_this_month=bars, recent_runs=[run_row(row) for row in rows])


def jobs_snapshot(db: Session, now: datetime, *, can_run: bool, snapshot_path: Path = Path("/var/lib/unifolio/crontab.snapshot")) -> JobsResponse:
    now = _utc(now)
    registry = db.scalars(select(JobRegistry).order_by(JobRegistry.group, JobRegistry.name)).all()
    latest: dict[str, JobExecution] = {}
    for row in db.scalars(select(JobExecution).order_by(JobExecution.started_at.desc(), JobExecution.id.desc())):
        latest.setdefault(row.job, row)
    groups: dict[str, list[JobRegistry]] = {}
    for row in registry:
        groups.setdefault(row.group, []).append(row)
    specs = {row.name: row for row in CATALOG}
    severity = {"ok": 0, "running": 1, "attention": 2, "missed": 3, "failed": 4}
    output = []
    for group, members in groups.items():
        representative = next((row for row in members if row.name == group), members[0])
        executions = [latest[row.name] for row in members if row.name in latest]
        newest = max(executions, key=lambda row: (_utc(row.started_at), row.id)) if executions else None
        status = max((row.status for row in executions), key=severity.get, default="ok")
        next_times = [at.astimezone(timezone.utc) for row in members
                      if row.enabled and (at := next_fire(row.schedule, now)) is not None]
        spec = specs.get(representative.name)
        output.append(JobRow(job=representative.name, group=group, display_name=representative.display_name,
                      schedule_text=", ".join(sorted({describe(row.schedule) for row in members})),
                      last_run_at=_utc(newest.started_at) if newest else None, took_seconds=_took(newest) if newest else None,
                      status=status, warnings=list(dict.fromkeys(redact(value) for row in executions for value in row.warnings)),
                      next_at=min(next_times) if next_times else None,
                      can_run_now=can_run and representative.enabled and spec is not None and spec.run_now,
                      has_dry_run=spec is not None and spec.dry_run_argv is not None))
    runs = _day_runs(db, now)
    summary = JobSummary(runs_today=len(runs), failed=sum(row.status == "failed" for row in runs),
                         warnings=sum(len(row.warnings) for row in runs if row.status == "attention"), missed=sum(row.status == "missed" for row in runs))
    report = drift_report(db, snapshot_path, now=now)
    drift_view = DriftView(checked_at=report.checked_at, ok=report.ok, missing_in_crontab=report.missing_in_crontab,
                          extra_in_crontab=report.extra_in_crontab, schedule_differs=[item[0] for item in report.schedule_differs]) if report else None
    return JobsResponse(summary=summary, rows=output, drift=drift_view)


def runs_page(db: Session, names: Sequence[str], *, limit: int, before: int | None, include_log: bool) -> RunPage:
    query = select(JobExecution).where(JobExecution.job.in_(names))
    if before is not None:
        query = query.where(JobExecution.id < before)
    rows = db.scalars(query.order_by(JobExecution.id.desc()).limit(limit + 1)).all()
    return RunPage(rows=[run_row(row, include_log=include_log) for row in rows[:limit]],
                   next=rows[limit - 1].id if len(rows) > limit else None)
