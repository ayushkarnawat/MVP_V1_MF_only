from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry


NOW = datetime(2026, 12, 2, 1, tzinfo=timezone.utc)
SLOT = datetime(2026, 12, 2, 0, 30, tzinfo=timezone.utc)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    with Session(engine) as db:
        yield db
    engine.dispose()


@pytest.fixture
def watcher():
    from app.services.admin import watcher
    return watcher


def job(db, **kwargs):
    values = dict(name="invented-job", group="test", display_name="Invented job", schedule="0 6 * * *", owner="ops",
                  expected_minutes=5, late_after_minutes=15, recorded=True, enabled=True, created_at=NOW - timedelta(hours=2))
    values.update(kwargs)
    row = JobRegistry(**values)
    db.add(row)
    db.flush()
    return row


def test_missed_run_alert_once_per_slot(db, watcher, monkeypatch):
    job(db)
    sent = []
    monkeypatch.setattr(watcher, "send_alert", lambda name, expected_at: sent.append((name, expected_at)))
    missed = watcher.find_missed(db, NOW)
    assert [(row.job, row.expected_at) for row in missed] == [("invented-job", SLOT)]
    assert watcher.record_and_alert(db, missed, NOW) == 1
    assert watcher.record_and_alert(db, watcher.find_missed(db, NOW), NOW) == 0
    assert sent == [("invented-job", SLOT)]
    row = db.scalar(select(JobExecution))
    assert row.status == "missed" and row.triggered_by == "watcher"
    assert row.expected_at.replace(tzinfo=timezone.utc) == SLOT


def test_late_start_inside_expected_window_is_not_missed(db, watcher):
    row = job(db, expected_minutes=30)
    db.add(JobExecution(job=row.name, started_at=SLOT + timedelta(minutes=27), status="failed", triggered_by="cron"))
    db.flush()
    assert watcher.find_missed(db, NOW) == []


@pytest.mark.parametrize("enabled,recorded", [(False, True), (True, False)])
def test_disabled_or_unrecorded_jobs_are_never_missed(db, watcher, enabled, recorded):
    job(db, enabled=enabled, recorded=recorded)
    assert watcher.find_missed(db, NOW) == []


def test_not_late_until_allowance_elapsed(db, watcher):
    job(db)
    assert watcher.find_missed(db, SLOT + timedelta(minutes=14, seconds=59)) == []
    assert len(watcher.find_missed(db, SLOT + timedelta(minutes=15))) == 1


def test_monthly_job_only_checked_on_scheduled_day(db, watcher):
    job(db, schedule="0 6 10 * *")
    assert watcher.find_missed(db, NOW) == []
    assert len(watcher.find_missed(db, NOW.replace(day=10))) == 1


def test_artificial_missed_row_and_dry_run_do_not_count_as_actual_start(db, watcher):
    row = job(db)
    db.add_all([JobExecution(job=row.name, started_at=SLOT, status="missed", triggered_by="watcher", expected_at=SLOT),
                JobExecution(job=row.name, started_at=SLOT, status="ok", triggered_by="admin:test", dry_run=True)])
    db.flush()
    assert len(watcher.find_missed(db, NOW)) == 1


def test_watcher_registry_is_idempotent_and_keeps_creation_time(db, watcher):
    row = watcher.ensure_watcher_registry(db)
    created = row.created_at
    assert row.name == "watch-missed-runs" and row.schedule == "*/15 * * * *" and row.late_after_minutes == 20
    assert watcher.ensure_watcher_registry(db).created_at == created


def test_missing_snapshot_returns_none(db, watcher, tmp_path):
    assert watcher.read_crontab_snapshot(tmp_path / "absent") is None
    assert watcher.drift_report(db, tmp_path / "absent", now=NOW) is None


def test_snapshot_drift_and_staleness(db, watcher, tmp_path):
    job(db)
    path = tmp_path / "crontab.snapshot"
    path.write_text("RUN=/opt/run-job.sh\n0 6 * * * $RUN invented-job scripts/invented.py\n# UNIFOLIO_SNAPSHOT_AT=2026-12-02T00:00:00Z\n", encoding="utf-8")
    report = watcher.drift_report(db, path, now=NOW)
    assert report.ok and not report.stale
    assert report.checked_at == datetime(2026, 12, 2, tzinfo=timezone.utc)
    assert watcher.drift_report(db, path, now=NOW + timedelta(hours=26)).stale
    path.write_text("RUN=/opt/run-job.sh\n0 7 * * * $RUN invented-job scripts/invented.py\n# UNIFOLIO_SNAPSHOT_AT=2026-12-02T00:00:00Z\n", encoding="utf-8")
    report = watcher.drift_report(db, path, now=NOW)
    assert not report.ok and report.schedule_differs == [("invented-job", "0 6 * * *", "0 7 * * *")]


def test_invalid_snapshot_timestamp_is_not_checked(db, watcher, tmp_path):
    path = tmp_path / "crontab.snapshot"
    path.write_text("# UNIFOLIO_SNAPSHOT_AT=invalid\n", encoding="utf-8")
    assert watcher.read_crontab_snapshot(path) is None


def test_registry_created_at_is_server_generated_and_preserved_by_sync():
    from app.services.admin.job_catalog import sync_registry

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__])
    try:
        with Session(engine) as db:
            sync_registry(db)
            row = db.get(JobRegistry, "nav-daily")
            created_at = row.created_at
            assert created_at is not None
            assert JobRegistry.__table__.c.created_at.type.timezone is True
            row.display_name = "Old display name"
            db.flush()
            sync_registry(db)
            db.refresh(row)
            assert row.created_at == created_at
    finally:
        engine.dispose()


def test_watcher_ignores_slots_before_registry_row_existed():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    created_at = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)
    try:
        with Session(engine) as db:
            row = JobRegistry(name="invented-job", group="test", display_name="Invented job", schedule="0 6 * * *",
                               owner="ops", expected_minutes=5, late_after_minutes=15,
                               recorded=True, enabled=True, created_at=created_at)
            db.add(row)
            db.flush()
            from app.services.admin.watcher import find_missed

            assert find_missed(db, created_at + timedelta(minutes=1)) == []
    finally:
        engine.dispose()
