import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.admin import JobExecution, JobRegistry


def test_watcher_cli_registers_watcher_and_emits_summary(monkeypatch, capsys):
    from scripts.jobs import watch_missed_runs

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    monkeypatch.setattr(watch_missed_runs, "SessionLocal", sessionmaker(bind=engine))
    assert watch_missed_runs.main() == 0
    output = capsys.readouterr().out
    assert json.loads(output.removeprefix("JOB_SUMMARY ")) == {"missed": 0, "recorded": 0, "alerts_sent": 0}
    with sessionmaker(bind=engine)() as db:
        assert db.get(JobRegistry, "watch-missed-runs") is not None
    engine.dispose()


def test_watcher_cli_exits_zero_when_the_summary_email_cannot_be_sent(monkeypatch, capsys):
    from datetime import datetime, timedelta, timezone

    from scripts.jobs import watch_missed_runs

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[JobRegistry.__table__, JobExecution.__table__])
    with sessionmaker(bind=engine)() as db:
        db.add(JobRegistry(name="invented-job", group="test", display_name="Invented job", schedule="*/5 * * * *",
                           owner="ops", expected_minutes=1, late_after_minutes=5, recorded=True, enabled=True,
                           created_at=datetime.now(timezone.utc) - timedelta(hours=1)))
        db.commit()
    monkeypatch.delenv("OPS_ALERT_EMAIL", raising=False)  # delivery not configured: the send raises
    monkeypatch.setattr(watch_missed_runs, "SessionLocal", sessionmaker(bind=engine))
    assert watch_missed_runs.main() == 0
    captured = capsys.readouterr()
    summary = json.loads(next(line for line in captured.out.splitlines() if line.startswith("JOB_SUMMARY "))
                         .removeprefix("JOB_SUMMARY "))
    assert summary["recorded"] >= 10 and summary["alerts_sent"] == 0
    assert "MISSED_RUN_EMAIL_ALERT send_failed error=RuntimeError" in captured.err
    with sessionmaker(bind=engine)() as db:
        assert db.query(JobExecution).filter_by(status="missed").count() == summary["recorded"]
    engine.dispose()


def test_watcher_cli_failure_is_reported_without_private_exception(monkeypatch, capsys):
    from scripts.jobs import watch_missed_runs

    def failed():
        raise RuntimeError("invented-private-database-detail")
    monkeypatch.setattr(watch_missed_runs, "SessionLocal", failed)
    assert watch_missed_runs.main() == 1
    output = capsys.readouterr()
    assert "invented-private" not in output.err and "failed" in output.err.lower()


@pytest.mark.parametrize("crontab_fails", [False, True])
def test_snapshot_script_writes_atomically_and_keeps_previous_on_failure(tmp_path, crontab_fails):
    shell = shutil.which("sh")
    if shell is None:
        pytest.skip("POSIX sh unavailable")
    directory = tmp_path / "bin"
    directory.mkdir()
    crontab = directory / "crontab"
    crontab.write_text("#!/bin/sh\n" + ("exit 1\n" if crontab_fails else "printf 'CRON_TZ=Asia/Kolkata\\n'\n"), encoding="utf-8")
    crontab.chmod(0o755)
    snapshot = tmp_path / "crontab.snapshot"
    snapshot.write_text("old snapshot", encoding="utf-8")
    script = Path(__file__).resolve().parents[3] / "deploy/leapswitch/scripts/snapshot-crontab.sh"
    result = subprocess.run([shell, str(script)], env={**os.environ, "PATH": str(directory) + os.pathsep + os.environ["PATH"],
                             "UNIFOLIO_CRONTAB_SNAPSHOT": str(snapshot)}, capture_output=True, text=True, timeout=10)
    if crontab_fails:
        assert result.returncode != 0 and snapshot.read_text() == "old snapshot"
    else:
        assert result.returncode == 0
        assert "CRON_TZ=Asia/Kolkata" in snapshot.read_text() and "# UNIFOLIO_SNAPSHOT_AT=" in snapshot.read_text()
