from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, MagicMock

import pytest

from app.config import Settings, settings
from app.services.admin import settings_admin
from app.services.admin.cron import parse_crontab
from app.services.admin.job_catalog import CATALOG


def test_vault_settings_defaults_and_structured_values():
    expected = {"request_overdue_hours": 24, "request_expire_hours": 72, "held_cas_hours": 24,
        "sender_allow_list": ["camsonline.com", "kfintech.com", "nsdl.co.in", "cdslindia.com"],
        "inbox_per_hour": 30, "registrar_by_amc": {}}
    for suffix, value in expected.items():
        key = "vault." + suffix
        assert settings_admin.setting_spec(key).default == value
        assert settings_admin._normalize(key, value) == value
    assert settings_admin._normalize("vault.sender_allow_list", ["mail.example.test"]) == ["mail.example.test"]
    assert settings_admin._normalize("vault.registrar_by_amc", {"Invented AMC": "cams"}) == {"Invented AMC": "cams"}


@pytest.mark.parametrize("suffix,value", [
    ("request_overdue_hours", 0), ("request_expire_hours", True), ("held_cas_hours", 25),
    ("inbox_per_hour", -1), ("sender_allow_list", "camsonline.com"),
    ("sender_allow_list", ["https://camsonline.com"]), ("sender_allow_list", ["*.camsonline.com"]),
    ("sender_allow_list", ["x@camsonline.com"]), ("sender_allow_list", [1]),
    ("registrar_by_amc", []), ("registrar_by_amc", {"Invented AMC": "unknown"}),
    ("registrar_by_amc", {"": "cams"}), ("registrar_by_amc", {"Invented AMC": 1}),
])
def test_vault_settings_refuse_invalid_values(suffix, value):
    with pytest.raises(settings_admin.SettingsError, match="invalid_setting_value"):
        settings_admin._normalize("vault." + suffix, value)


def test_vault_inbox_config_defaults_and_environment(monkeypatch):
    names = ("vault_inbox_domain", "vault_inbound_bucket", "vault_inbound_queue_url")
    for name in names:
        monkeypatch.delenv(name.upper(), raising=False)
    configured = Settings(_env_file=None)
    assert [getattr(configured, name) for name in names] == ["", "", ""]
    values = ("vault.example.test", "invented-vault-mail", "https://sqs.ap-south-1.amazonaws.com/000000000000/invented")
    for name, value in zip(names, values):
        monkeypatch.setenv(name.upper(), value)
    configured = Settings(_env_file=None)
    assert [getattr(configured, name) for name in names] == list(values)


def test_configured_inbox_values_reach_services(monkeypatch):
    from app.services.vault.inbox import inbox_address
    from app.services.vault.inbound_worker import configured_bucket
    monkeypatch.setattr(settings, "vault_inbox_domain", "vault.example.test")
    monkeypatch.setattr(settings, "vault_inbound_bucket", "invented-vault-mail")
    assert inbox_address(SimpleNamespace(token="abcdefgh12")) == "statements+abcdefgh12@vault.example.test"
    assert configured_bucket() == "invented-vault-mail"


def test_main_application_registers_vault_routes():
    from app.main import app
    paths = app.openapi()["paths"]
    assert {"/vault/documents", "/vault/upload", "/vault/request-plan", "/vault/requests",
        "/vault/inbox", "/vault/inbox/rotate", "/vault/passwords", "/vault/storage"} <= paths.keys()
    assert "post" in paths["/vault/inbox/items/{item_id}/unlock"]


def test_vault_jobs_match_recorded_cron_and_manual_rotation():
    root = Path(__file__).resolve().parents[4]
    entries = {row.name: row for row in parse_crontab((root / "deploy/leapswitch/crontab.leapswitch").read_text(encoding="utf-8"))}
    jobs = {row.name: row for row in CATALOG}
    for name, schedule, script in (
        ("vault-inbox-worker", "* * * * *", "vault_inbox_worker.py"),
        ("vault-hourly", "10 * * * *", "vault_hourly.py"),
        ("vault-rewrap-keys", "@manual", "vault_rewrap_keys.py"),
    ):
        job = jobs[name]
        assert job.schedule == schedule and job.recorded
        assert job.argv == ("scripts/jobs/" + script,)
        assert (root / "backend" / job.argv[0]).is_file()
        if schedule == "@manual":
            assert name not in entries
        elif name == "vault-inbox-worker":
            # Commented out of the crontab (and unrecorded) until VAULT_INBOUND_QUEUE_URL is set.
            assert job.requires_setting == "vault_inbound_queue_url"
            assert name not in entries
        else:
            assert entries[name].schedule == schedule and entries[name].argv == job.argv


def test_unconfigured_inbox_cron_skips_without_database_or_aws(monkeypatch, capsys):
    from scripts.jobs import vault_inbox_worker
    monkeypatch.setattr(settings, "vault_inbound_queue_url", "")
    session, poll = Mock(), Mock()
    monkeypatch.setattr(vault_inbox_worker, "SessionLocal", session)
    monkeypatch.setattr(vault_inbox_worker, "run_worker", poll)
    assert vault_inbox_worker.main() == 0
    assert 'JOB_SUMMARY {"processed":0,"skipped":1}' in capsys.readouterr().out
    session.assert_not_called()
    poll.assert_not_called()


def test_inbox_cron_passes_configured_queue_and_emits_summary(monkeypatch, capsys):
    from scripts.jobs import vault_inbox_worker
    queue = "https://sqs.ap-south-1.amazonaws.com/000000000000/invented"
    monkeypatch.setattr(settings, "vault_inbound_queue_url", queue)
    session = MagicMock()
    monkeypatch.setattr(vault_inbox_worker, "SessionLocal", session)
    poll = Mock(return_value=3)
    monkeypatch.setattr(vault_inbox_worker, "run_worker", poll)
    assert vault_inbox_worker.main() == 0
    poll.assert_called_once_with(session.return_value.__enter__.return_value, queue_url=queue)
    assert 'JOB_SUMMARY {"processed":3}' in capsys.readouterr().out
