from app.config import Settings


def test_admin_settings_default_empty(monkeypatch):
    for name in ("ADMIN_ORIGIN", "ADMIN_HASH_PEPPER", "ADMIN_WORKER_TOKEN", "ADMIN_IP_ALLOWLIST"):
        monkeypatch.delenv(name, raising=False)

    configured = Settings(_env_file=None)

    assert configured.admin_origin == ""
    assert configured.admin_hash_pepper == ""
    assert configured.admin_worker_token == ""
    assert configured.admin_ip_allowlist == ""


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
