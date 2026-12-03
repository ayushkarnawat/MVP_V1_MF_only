from app.config import Settings


def test_admin_settings_default_empty(monkeypatch):
    for name in ("ADMIN_ORIGIN", "ADMIN_HASH_PEPPER", "ADMIN_WORKER_TOKEN", "ADMIN_IP_ALLOWLIST"):
        monkeypatch.delenv(name, raising=False)

    configured = Settings(_env_file=None)

    assert configured.admin_origin == ""
    assert configured.admin_hash_pepper == ""
    assert configured.admin_worker_token == ""
    assert configured.admin_ip_allowlist == ""


def test_p1_0a_settings_defaults(monkeypatch):
    defaults = {
        "nse_filings_base_url": "https://www.nseindia.in",
        "vault_master_key": "",
        "vault_master_key_version": 1,
        "vault_master_key_previous": "",
        "vault_master_key_previous_version": 0,
        "vault_hmac_pepper": "",
        "unsubscribe_secret": "",
        "ses_feedback_topic_arn": "",
        "source_check_enabled": True,
    }
    for name in defaults:
        monkeypatch.delenv(name.upper(), raising=False)

    configured = Settings(_env_file=None)

    for name, expected in defaults.items():
        assert getattr(configured, name) == expected


def test_deployment_settings_have_safe_local_defaults():
    configured = Settings(_env_file=None)

    assert configured.allowed_origins == ""
    assert configured.environment == "development"


def test_deployment_settings_are_read_from_environment(monkeypatch):
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://staging.unifolio.example")
    monkeypatch.setenv("ENVIRONMENT", "staging")

    configured = Settings(_env_file=None)

    assert configured.allowed_origins == "https://staging.unifolio.example"
    assert configured.environment == "staging"
