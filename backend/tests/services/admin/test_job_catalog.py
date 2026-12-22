import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry
from app.services.admin.cron import parse_crontab
from app.services.admin.job_catalog import CATALOG, is_recorded, sync_registry

CRONTAB = Path(__file__).resolve().parents[4] / "deploy/leapswitch/crontab.leapswitch"


@pytest.fixture
def no_vault_queue(monkeypatch):
    monkeypatch.setattr(settings, "vault_inbound_queue_url", "")


def test_catalogue_matches_every_recorded_crontab_line(no_vault_queue):
    entries = parse_crontab(CRONTAB.read_text(encoding="utf-8"))
    assert {row.name: row.schedule for row in CATALOG if row.schedule != "@manual" and is_recorded(row)} == \
        {row.name: row.schedule for row in entries}
    for row in entries:
        spec = next(spec for spec in CATALOG if spec.name == row.name)
        assert spec.argv == row.argv
    assert len({row.name for row in CATALOG}) == len(CATALOG)
    assert len({row.name for row in entries}) == len(entries)


def test_every_line_of_the_real_crontab_parses():
    # parse_crontab raises on any non-comment line without five schedule fields and a command, so parsing the
    # whole file is the check the Admin drift view depends on. Assignments must survive too.
    text = CRONTAB.read_text(encoding="utf-8")
    entries = parse_crontab(text)
    assert len(entries) >= 30
    commands = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")
                and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", line.strip())]
    for line in commands:
        parse_crontab(line)


def test_vault_inbox_worker_is_watched_only_when_its_queue_is_configured(monkeypatch):
    spec = next(spec for spec in CATALOG if spec.name == "vault-inbox-worker")
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__])
    with Session(engine) as db:
        monkeypatch.setattr(settings, "vault_inbound_queue_url", "")
        assert not is_recorded(spec)
        sync_registry(db)
        assert db.get(JobRegistry, "vault-inbox-worker").recorded is False
        monkeypatch.setattr(settings, "vault_inbound_queue_url", "https://sqs.example.invalid/queue")
        assert is_recorded(spec)
        assert sync_registry(db) == 1
        assert db.get(JobRegistry, "vault-inbox-worker").recorded is True
    engine.dispose()


def test_unconfigured_vault_inbox_worker_is_not_flagged_missed(no_vault_queue):
    from app.services.admin.watcher import find_missed

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    now = datetime(2026, 12, 2, 1, tzinfo=timezone.utc)
    with Session(engine) as db:
        sync_registry(db)
        for row in db.scalars(select(JobRegistry)):
            row.created_at = now - timedelta(days=1)
        db.flush()
        assert "vault-inbox-worker" not in {row.job for row in find_missed(db, now)}
    engine.dispose()


def test_disabled_vault_line_is_kept_as_an_exact_reenable_comment(no_vault_queue):
    text = CRONTAB.read_text(encoding="utf-8")
    disabled = [line for line in text.splitlines() if line.startswith("#") and "$RUN vault-inbox-worker" in line]
    assert len(disabled) == 1
    assignments = "\n".join(line for line in text.splitlines() if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", line.strip()))
    entries = parse_crontab(assignments + "\n" + disabled[0].lstrip("# "))
    spec = next(spec for spec in CATALOG if spec.name == "vault-inbox-worker")
    assert [(row.name, row.schedule, row.argv) for row in entries] == [(spec.name, spec.schedule, spec.argv)]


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


def test_job_minutes_matches_catalogue_for_every_run_job_line():
    path = CRONTAB.parent / "scripts/job-minutes.txt"
    assert path.exists(), "Missing scripts/job-minutes.txt; expected e.g. notification-outbox 3"
    lines = path.read_text(encoding="utf-8").splitlines()
    actual = dict(line.split() for line in lines)
    assert len(actual) == len(lines), "Duplicate job-minutes.txt line"
    # Include the commented worker so re-enabling its cron line gets the same limit.
    names = set(re.findall(r"\$RUN\s+([\w-]+)\s", CRONTAB.read_text(encoding="utf-8")))
    for spec in CATALOG:
        if spec.name in names:
            expected = f"{spec.name} {spec.expected_minutes * 3}"
            assert actual.get(spec.name) == str(spec.expected_minutes * 3), f"Expected line: {expected}"
    assert set(actual) == names
