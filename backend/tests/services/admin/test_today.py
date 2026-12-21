from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry
from app.services.admin import today
from app.services.admin.job_catalog import sync_registry


NOW = datetime(2026, 12, 2, 9, tzinfo=timezone.utc)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    with Session(engine) as db:
        sync_registry(db)
        yield db
    engine.dispose()


@pytest.fixture(autouse=True)
def providers():
    original = dict(today._PROVIDERS)
    today._PROVIDERS.clear()
    today._PROVIDERS["jobs"] = original["jobs"]
    yield
    today._PROVIDERS.clear()
    today._PROVIDERS.update(original)


def execution(db, job="nav-daily", status="ok", age=timedelta(minutes=5), **kwargs):
    row = JobExecution(job=job, status=status, started_at=NOW - age, ended_at=NOW - age + timedelta(seconds=30),
                        triggered_by="cron", **kwargs)
    db.add(row)
    db.flush()
    return row


def test_provider_order_failure_and_duplicate_registration(db):
    def failed(db, now):
        raise RuntimeError("invented private provider detail")
    today.register_today_provider("later", 20, lambda db, now: today.TodayContribution(
        today.TodayTile(key="later", label="Later", value="1", tone="pos", note=""), [], []))
    today.register_today_provider("earlier", 10, failed)
    with pytest.raises(ValueError):
        today.register_today_provider("later", 30, failed)
    result = today.today(db, NOW)
    assert [tile.key for tile in result.tiles] == ["jobs", "earlier", "later"]
    assert result.tiles[1].value == "—" and result.tiles[1].note == "Could not be read"
    assert any(line.text == "Could not be read" for line in result.needs_a_person.lines)
    assert "invented private" not in result.model_dump_json()


def test_jobs_tile_counts_failures_misses_and_recent_runs(db):
    for _ in range(11):
        execution(db)
    execution(db, job="filings-book-value", status="failed")
    page = today.today(db, NOW)
    assert page.tiles[0].value == "11 of 12"
    assert page.tiles[0].note == "1 failed: filings-book-value"
    assert page.tiles[0].tone == "neg"
    assert any(line.kind_label == "Failed job" for line in page.needs_a_person.lines)
    execution(db, status="missed", expected_at=NOW - timedelta(minutes=5))
    assert any(line.kind_label == "Missed run" for line in today.today(db, NOW).needs_a_person.lines)
    execution(db, age=timedelta(hours=25))
    assert len(today.today(db, NOW).recent_runs) == 13
    assert set(page.model_dump()) == {"generated_at", "tiles", "needs_a_person", "data_this_month", "recent_runs"}
    assert "log_excerpt" not in page.recent_runs[0].model_dump()


def test_watcher_silence_becomes_need_line(db):
    db.get(JobRegistry, "watch-missed-runs").created_at = NOW - timedelta(hours=2)
    db.flush()
    execution(db, job="watch-missed-runs", age=timedelta(minutes=46))
    assert any("has not run for 46 minutes" in line.text for line in today.today(db, NOW).needs_a_person.lines)


def test_provider_database_failure_does_not_poison_the_page(db):
    def failed(db, now):
        db.add(JobExecution(job=None, triggered_by="test"))
        db.flush()
    today.register_today_provider("broken_database_provider", 10, failed)
    result = today.today(db, NOW)
    assert result.tiles[-1].note == "Could not be read"
    assert result.recent_runs == []


def test_jobs_grouping_next_time_and_red_lane_shapes(db):
    execution(db, job="nav-daily", status="failed")
    execution(db, job="nav-daily-retry-1", status="ok", age=timedelta(minutes=2))
    execution(db, job="nav-daily-retry-2", status="attention", warnings=["Invented warning"])
    result = today.jobs_snapshot(db, NOW, can_run=True)
    nav = next(row for row in result.rows if row.group == "nav-daily")
    assert nav.job == "nav-daily" and nav.schedule_text == "06:00, 10:30, 14:00"
    assert nav.status == "failed" and nav.next_at.isoformat() == "2026-12-03T00:30:00+00:00"
    monthly = next(row for row in result.rows if row.job == "fund-managers-monthly")
    assert monthly.next_at.isoformat() == "2026-12-10T00:30:00+00:00"
    assert result.summary.runs_today == 3 and result.summary.failed == 1 and result.summary.warnings == 1
    assert set(nav.model_dump()) == {"job", "group", "display_name", "schedule_text", "last_run_at", "took_seconds", "status", "warnings", "next_at", "can_run_now", "has_dry_run"}
    assert not next(row for row in today.jobs_snapshot(db, NOW, can_run=False).rows if row.job == "nav-daily").can_run_now


def test_run_page_cursor_and_optional_logs(db):
    for _ in range(3):
        execution(db, counts={"navs": 12}, log_excerpt="Invented log")
    page = today.runs_page(db, ["nav-daily"], limit=2, before=None, include_log=False)
    assert len(page.rows) == 2 and page.next == page.rows[-1].id
    assert "log_excerpt" not in page.rows[0].model_dump()
    assert "log_excerpt" not in page.model_dump()["rows"][0]
    older = today.runs_page(db, ["nav-daily"], limit=2, before=page.next, include_log=True)
    assert len(older.rows) == 1 and older.next is None and older.rows[0].log_excerpt == "Invented log"
    assert older.model_dump()["rows"][0]["log_excerpt"] == "Invented log"
