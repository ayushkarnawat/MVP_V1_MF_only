from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import JobRegistry
from app.services.admin.cron import parse_crontab
from app.services.admin.job_catalog import CATALOG, sync_registry


def test_catalogue_matches_every_recorded_crontab_line():
    path = Path(__file__).resolve().parents[4] / "deploy/leapswitch/crontab.leapswitch"
    entries = parse_crontab(path.read_text(encoding="utf-8"))
    assert {row.name: row.schedule for row in CATALOG if row.schedule != "@manual"} == {row.name: row.schedule for row in entries}
    for row in entries:
        spec = next(spec for spec in CATALOG if spec.name == row.name)
        assert spec.argv == row.argv
    assert len({row.name for row in CATALOG}) == len(CATALOG)


def test_dangerous_jobs_cannot_run_now_and_nav_retries_share_group():
    jobs = {row.name: row for row in CATALOG}
    for name in ("delete-expired-accounts-daily", "cas-file-expiry-daily", "auth-guard-cleanup", "backup", "host-stats"):
        assert not jobs[name].run_now
    assert {jobs[name].group for name in ("nav-daily", "nav-daily-retry-1", "nav-daily-retry-2")} == {"nav-daily"}
    assert jobs["news-refresh"].dry_run_argv[-1] == "--dry-run"


def test_monitoring_jobs_are_registered_before_their_cron_runs():
    jobs = {row.name: row for row in CATALOG}
    assert jobs["watch-missed-runs"].schedule == "*/15 * * * *"
    assert jobs["watch-missed-runs"].late_after_minutes == 20
    assert jobs["admin-audit-verify-daily"].schedule == "20 2 * * *"
    assert jobs["admin-audit-verify-daily"].argv == ("scripts/jobs/verify_admin_audit.py",)


def test_sync_registry_is_idempotent_preserves_enabled_and_stores_no_commands():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__])
    with Session(engine) as db:
        assert sync_registry(db) == len(CATALOG)
        assert sync_registry(db) == 0
        row = db.get(JobRegistry, "nav-daily")
        row.enabled = False
        row.display_name = "Old name"
        db.flush()
        assert sync_registry(db) == 1
        assert row.enabled is False
        assert len(db.scalars(select(JobRegistry)).all()) == len(CATALOG)
        assert "argv" not in JobRegistry.__table__.columns
    engine.dispose()


def test_close_stuck_requests_applies_only_for_real_run():
    from app.services.admin.run_now import catalogue_job, command
    spec = catalogue_job("close-stuck-cams-requests")
    assert command(spec, {}, False) == ["scripts/close_stuck_cams_requests.py", "--apply"]
    assert command(spec, {}, True) == ["scripts/close_stuck_cams_requests.py"]
