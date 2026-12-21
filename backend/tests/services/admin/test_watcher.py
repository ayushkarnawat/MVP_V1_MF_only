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
    monkeypatch.setattr(watcher, "send_summary", lambda summaries: sent.append(list(summaries)))
    missed = watcher.find_missed(db, NOW)
    assert [(row.job, row.expected_at) for row in missed] == [("invented-job", SLOT)]
    outcome = watcher.record_and_alert(db, missed, NOW)
    assert (outcome.recorded, outcome.emails_sent, outcome.send_failed) == (1, 1, False)
    again = watcher.record_and_alert(db, watcher.find_missed(db, NOW), NOW)
    assert (again.recorded, again.emails_sent) == (0, 0)
    assert sent == [[watcher.MissedSummary("invented-job", 1, SLOT, SLOT)]]
    row = db.scalar(select(JobExecution))
    assert row.status == "missed" and row.triggered_by == "watcher"
    assert row.expected_at.replace(tzinfo=timezone.utc) == SLOT


def test_storm_of_missed_slots_sends_exactly_one_summary_email(db, watcher, monkeypatch):
    # Three frequent jobs down for the whole window: every slot is recorded, but one email lists them all.
    now = datetime(2026, 12, 2, 6, 0, tzinfo=timezone.utc)
    for name in ("job-a", "job-b", "job-c"):
        job(db, name=name, schedule="*/5 * * * *", late_after_minutes=10, created_at=now - timedelta(hours=1, minutes=45))
    sent = []
    monkeypatch.setattr(watcher, "send_summary", lambda summaries: sent.append(list(summaries)))
    missed = watcher.find_missed(db, now)
    assert len(missed) == 60  # 3 jobs x 20 slots: 04:15 to 05:50 UTC, every 5 minutes, all late by 06:00
    outcome = watcher.record_and_alert(db, missed, now)
    assert outcome.recorded == 60 and outcome.emails_sent == 1
    assert len(sent) == 1
    summary = {row.job: row for row in sent[0]}
    assert set(summary) == {"job-a", "job-b", "job-c"}
    assert all(row.count == 20 for row in summary.values())
    assert summary["job-a"].first == now - timedelta(hours=1, minutes=45)
    assert summary["job-a"].last == now - timedelta(minutes=10)
    assert db.query(JobExecution).filter_by(status="missed").count() == 60


def test_lookback_is_capped_at_two_hours(db, watcher):
    job(db, name="every-minute", schedule="* * * * *", late_after_minutes=5, created_at=NOW - timedelta(days=3))
    missed = watcher.find_missed(db, NOW)
    assert min(row.expected_at for row in missed) == NOW - timedelta(hours=2)
    assert len(missed) == 116  # slots from now-2h to now-5min inclusive


def test_lookback_starts_at_watcher_last_successful_run(db, watcher):
    job(db, name="every-minute", schedule="* * * * *", late_after_minutes=5, created_at=NOW - timedelta(days=3))
    last = NOW - timedelta(minutes=15)
    db.add_all([
        JobExecution(job="watch-missed-runs", started_at=last, ended_at=last, status="ok", triggered_by="cron"),
        # A failed or still-running watcher does not move the window forward.
        JobExecution(job="watch-missed-runs", started_at=NOW - timedelta(minutes=1), status="running", triggered_by="cron"),
        JobExecution(job="watch-missed-runs", started_at=NOW - timedelta(minutes=5), status="failed", triggered_by="cron"),
    ])
    db.flush()
    missed = watcher.find_missed(db, NOW)
    # The last run could not yet judge slots inside its own lateness allowance, so those are re-checked.
    assert min(row.expected_at for row in missed) == last - timedelta(minutes=6)
    assert max(row.expected_at for row in missed) == NOW - timedelta(minutes=5)


def test_registry_creation_still_bounds_the_lookback(db, watcher):
    job(db, name="every-minute", schedule="* * * * *", late_after_minutes=5, created_at=NOW - timedelta(minutes=30))
    assert min(row.expected_at for row in watcher.find_missed(db, NOW)) == NOW - timedelta(minutes=30)


def test_send_failure_keeps_rows_and_does_not_raise(db, watcher, monkeypatch, capsys):
    job(db, name="job-a", schedule="*/5 * * * *", late_after_minutes=5)

    def broken(summaries):
        raise RuntimeError("invented-private-ses-detail")
    monkeypatch.setattr(watcher, "send_summary", broken)
    outcome = watcher.record_and_alert(db, watcher.find_missed(db, NOW), NOW)
    assert outcome.recorded > 0 and outcome.emails_sent == 0 and outcome.send_failed
    assert db.query(JobExecution).filter_by(status="missed").count() == outcome.recorded
    err = capsys.readouterr().err
    assert "MISSED_RUN_EMAIL_ALERT" in err and "RuntimeError" in err and "invented-private" not in err
    # The next run does not re-record or re-send the same slots.
    monkeypatch.setattr(watcher, "send_summary", lambda summaries: pytest.fail("no new slots to report"))
    assert watcher.record_and_alert(db, watcher.find_missed(db, NOW), NOW).recorded == 0


def test_summary_email_lists_jobs_counts_and_slot_range(watcher, monkeypatch):
    sent = []

    class Provider:
        def send_email(self, *, to, subject, body):
            sent.append((to, subject, body))
    import app.services.auth.email_provider as email_provider
    monkeypatch.setattr(email_provider, "SesEmailProvider", Provider)
    monkeypatch.setenv("OPS_ALERT_EMAIL", "ops@example.invalid")
    monkeypatch.setattr(watcher.settings, "email_delivery_mode", "ses")
    watcher.send_summary([watcher.MissedSummary("job-a", 20, SLOT - timedelta(hours=1), SLOT),
                          watcher.MissedSummary("job-b", 1, SLOT, SLOT)])
    assert len(sent) == 1
    to, subject, body = sent[0]
    assert to == "ops@example.invalid" and "2 jobs" in subject
    assert "job-a: 20 missed runs" in body and "job-b: 1 missed run" in body
    assert "05:00:00+05:30" in body and "06:00:00+05:30" in body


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
