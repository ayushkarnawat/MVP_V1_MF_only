"""Every job script is either scheduled in the LeapSwitch crontab or deliberately manual.

A script added to backend/scripts/jobs without a crontab line silently never
runs (the notification outbox, its purge and the monthly reminders all sat
unscheduled this way). This test makes that a failure instead.
"""
from pathlib import Path

import pytest

from app.config import settings
from app.services.admin.cron import parse_crontab
from app.services.admin.job_catalog import CATALOG, is_recorded

BACKEND = Path(__file__).resolve().parents[2]
CRONTAB = BACKEND.parent / "deploy/leapswitch/crontab.leapswitch"

# Scripts in backend/scripts/jobs that are run by hand, never on a schedule.
MANUAL_JOB_SCRIPTS = {
    # One-off reference loaders for Gold and Real Estate: run by hand with the owner-checked file (10 Dec).
    "scripts/jobs/load_sgb_series.py",
    "scripts/jobs/load_price_index.py",
    "scripts/jobs/load_rr_delhi.py",
    # One-off NAV history backfill for schemes, run when a gap is found.
    "scripts/jobs/backfill_scheme_nav_history.py",
    # Imports an operator-prepared fund-manager file for AMCs without automation.
    "scripts/jobs/import_manual_fund_managers.py",
    # Imports operator-prepared portfolio disclosures for AMCs without automation.
    "scripts/jobs/import_manual_portfolio_disclosures.py",
    # Refits gold rate calibrations and fills the gold ETF NAV gap by hand after a data gap (16 Dec).
    "scripts/jobs/recalibrate_gold.py",
    # Checks or saves one Admin upload; only the worker starts it, never a schedule or "Run now".
    "scripts/jobs/pipeline_intake.py",
    # Vault key rotation; catalogued as @manual (admin "Run now" only).
    "scripts/jobs/vault_rewrap_keys.py",
}

# Scheduled only once a setting is configured: the crontab keeps the line commented out until then, and the
# catalogue marks the job unrecorded (so it is neither watched nor reported as missing from the crontab).
CONDITIONAL_JOB_SCRIPTS = {
    # Polls the Vault inbound queue; a no-op while VAULT_INBOUND_QUEUE_URL is empty.
    "scripts/jobs/vault_inbox_worker.py": "vault_inbound_queue_url",
}


@pytest.fixture(autouse=True)
def _unconfigured_optional_jobs(monkeypatch):
    for setting in CONDITIONAL_JOB_SCRIPTS.values():
        monkeypatch.setattr(settings, setting, "")


def _script(argv: tuple[str, ...]) -> Path | None:
    """The backend file a crontab/catalog argv runs, or None for non-Python commands."""
    if argv[0] == "-m":
        return BACKEND / (argv[1].replace(".", "/") + ".py")
    if argv[0].endswith(".py"):
        return BACKEND / argv[0]
    return None


def _entries():
    return parse_crontab(CRONTAB.read_text(encoding="utf-8"))


def test_every_job_script_is_scheduled_or_listed_as_manual():
    scheduled = {e.argv[0] for e in _entries() if e.argv[0].endswith(".py")}
    on_disk = {f"scripts/jobs/{p.name}" for p in (BACKEND / "scripts/jobs").glob("*.py") if p.name != "__init__.py"}
    assert on_disk - scheduled - MANUAL_JOB_SCRIPTS - set(CONDITIONAL_JOB_SCRIPTS) == set()
    assert set(CONDITIONAL_JOB_SCRIPTS) <= on_disk
    assert set(CONDITIONAL_JOB_SCRIPTS).isdisjoint(scheduled), "a conditional script is scheduled while its setting is empty"
    assert MANUAL_JOB_SCRIPTS <= on_disk, "manual list names a script that no longer exists"
    assert MANUAL_JOB_SCRIPTS.isdisjoint(scheduled), "a manual script is also scheduled; drop it from the list"


def test_every_script_the_crontab_or_catalog_runs_exists():
    for argv in [e.argv for e in _entries()] + [spec.argv for spec in CATALOG]:
        path = _script(argv)
        if path is not None:
            assert path.is_file(), argv


def test_crontab_and_catalog_agree_on_every_scheduled_job():
    entries = {e.name: (e.schedule, e.argv) for e in _entries()}
    catalog = {s.name: (s.schedule, s.argv) for s in CATALOG if s.schedule != "@manual" and is_recorded(s)}
    assert entries == catalog


def test_conditional_jobs_are_catalogued_against_their_setting():
    for script, setting in CONDITIONAL_JOB_SCRIPTS.items():
        spec = next(s for s in CATALOG if s.argv and s.argv[0] == script)
        assert spec.requires_setting == setting
        assert not is_recorded(spec)


def test_notification_and_reminder_jobs_are_scheduled():
    entries = {e.name: (e.schedule, e.argv) for e in _entries()}
    assert entries["notification-outbox"] == ("*/5 * * * *", ("scripts/jobs/send_notifications.py",))
    assert entries["notifications-purge-daily"] == ("30 3 * * *", ("scripts/jobs/purge_notifications.py",))
    assert entries["monthly-reminders"] == ("0 10 * * *", ("scripts/jobs/send_monthly_reminders.py",))
