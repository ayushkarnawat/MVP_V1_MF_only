import asyncio
import base64
import subprocess
import sys

import pytest

from app import main


@pytest.fixture
def deployed(monkeypatch):
    monkeypatch.setattr(main.settings, "environment", "staging")
    monkeypatch.setattr(main.settings, "vault_master_key_previous", "")
    monkeypatch.setattr(main.settings, "vault_master_key_previous_version", 0)
    monkeypatch.setattr(main.settings, "vault_storage_backend", "s3")


@pytest.mark.parametrize("field", ["vault_master_key", "vault_hmac_pepper", "unsubscribe_secret", "vault_master_key_previous"])
@pytest.mark.parametrize("value", ["", "not-base64", base64.b64encode(b"short").decode()])
def test_deployed_vault_rejects_invalid_keys(monkeypatch, deployed, field, value):
    monkeypatch.setattr(main.settings, field, value)
    if field == "vault_master_key_previous":
        monkeypatch.setattr(main.settings, "vault_master_key_previous_version", 2)
    with pytest.raises(RuntimeError):
        main._assert_vault_keys_configured()


@pytest.mark.parametrize("other", ["pan_encryption_key", "vault_hmac_pepper"])
def test_master_key_cannot_share_another_domain(monkeypatch, deployed, other):
    monkeypatch.setattr(main.settings, "vault_master_key", getattr(main.settings, other))
    with pytest.raises(RuntimeError):
        main._assert_vault_keys_configured()


@pytest.mark.parametrize("previous,version,current", [("", 2, 1), ("key", 0, 1), ("key", 1, 1), ("key", -1, 1), ("", 0, 0)])
def test_vault_rotation_versions_must_be_consistent(monkeypatch, deployed, previous, version, current):
    monkeypatch.setattr(main.settings, "vault_master_key_previous", main.settings.vault_master_key if previous else "")
    monkeypatch.setattr(main.settings, "vault_master_key_previous_version", version)
    monkeypatch.setattr(main.settings, "vault_master_key_version", current)
    with pytest.raises(RuntimeError):
        main._assert_vault_keys_configured()


def test_valid_vault_keys_and_development_bypass(monkeypatch, deployed):
    main._assert_vault_keys_configured()
    monkeypatch.setattr(main.settings, "vault_master_key_previous", base64.b64encode(b"p" * 32).decode())
    monkeypatch.setattr(main.settings, "vault_master_key_previous_version", 2)
    main._assert_vault_keys_configured()
    monkeypatch.setattr(main.settings, "environment", "development")
    monkeypatch.setattr(main.settings, "vault_master_key", "")
    main._assert_vault_keys_configured()


@pytest.mark.parametrize("environment", ["staging", "production"])
@pytest.mark.parametrize("backend", ["local", "", "S3"])
def test_deployed_vault_refuses_non_s3_storage(monkeypatch, deployed, environment, backend):
    # Local disk loses every vault document on redeploy; only S3 is accepted outside development.
    monkeypatch.setattr(main.settings, "environment", environment)
    monkeypatch.setattr(main.settings, "vault_storage_backend", backend)
    with pytest.raises(RuntimeError, match="VAULT_STORAGE_BACKEND must be s3"):
        main._assert_vault_keys_configured()


def test_development_allows_local_vault_storage(monkeypatch):
    monkeypatch.setattr(main.settings, "environment", "development")
    monkeypatch.setattr(main.settings, "vault_storage_backend", "local")
    main._assert_vault_keys_configured()


def test_lifespan_refuses_missing_vault_key(monkeypatch, deployed):
    # Valid admin settings let the real startup validation reach the vault check.
    monkeypatch.setattr(main.settings, "admin_origin", "https://admin.vault-startup.example.test")
    monkeypatch.setattr(main.settings, "admin_hash_pepper", "test-pepper-0123456789-abcdefghijkl")
    monkeypatch.setattr(main.settings, "admin_worker_token", "test-worker-9876543210-zyxwvutsrqpo")
    monkeypatch.setattr(main.settings, "admin_ip_allowlist", "127.0.0.1/32")
    monkeypatch.setattr(main, "_assert_export_pass_secret_configured", lambda: None)
    monkeypatch.setattr(main, "_assert_export_api_origin_configured", lambda: None)
    monkeypatch.setattr(main.settings, "vault_master_key", "")
    async def boot():
        async with main.lifespan(main.app):
            pytest.fail("served traffic without vault key")
    with pytest.raises(RuntimeError, match="VAULT_MASTER_KEY"):
        asyncio.run(boot())


def test_models_package_registers_stored_objects_in_fresh_process():
    result = subprocess.run([sys.executable, "-c", "import app.models; from app.db.base import Base; assert 'stored_objects' in Base.metadata.tables"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
