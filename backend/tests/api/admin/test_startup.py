import pytest

from app.config import Settings
from app.api.admin.startup import assert_admin_config


def configured(**overrides):
    values = dict(environment="staging", admin_origin="https://admin.example.test",
                  admin_hash_pepper="invented-test-admin-pepper-123456789",
                  admin_worker_token="invented-test-worker-value-987654321")
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_startup_accepts_strong_distinct_secrets_and_cidrs():
    assert assert_admin_config(configured(admin_ip_allowlist="192.0.2.0/24, 2001:db8::/32")) is None


def test_startup_allows_empty_development_config():
    assert assert_admin_config(configured(environment="development", admin_origin="",
                                         admin_hash_pepper="", admin_worker_token="")) is None


@pytest.mark.parametrize("origin", ["", "http://admin.example.test", "https://", "https://admin.example.test/path",
                                   "https://admin.example.test?query=1", "https://admin.example.test#fragment",
                                   "https://user@admin.example.test", "https://admin.example.test:bad",
                                   "https://admin .example.test"])
def test_startup_rejects_invalid_origin(origin):
    with pytest.raises(RuntimeError, match="Refusing to start:.*ADMIN_ORIGIN"):
        assert_admin_config(configured(admin_origin=origin))


@pytest.mark.parametrize("field", ["admin_hash_pepper", "admin_worker_token"])
@pytest.mark.parametrize("value", ["", "short", "a" * 32])
def test_startup_rejects_weak_secrets(field, value):
    with pytest.raises(RuntimeError, match="Refusing to start:"):
        assert_admin_config(configured(**{field: value}))


@pytest.mark.parametrize("other", ["admin_worker_token", "export_pass_secret", "admin_origin"])
def test_startup_rejects_equal_secrets(other):
    value = "https://admin-long-origin.example.test" if other == "admin_origin" else "invented-test-admin-pepper-123456789"
    with pytest.raises(RuntimeError, match="Refusing to start:"):
        assert_admin_config(configured(**{"admin_hash_pepper": value, other: value}))


@pytest.mark.parametrize("allowlist", ["garbage", "192.0.2.1/24", "192.0.2.0/99", "192.0.2.0/24,", "192.0.2.0/24,invalid"])
def test_startup_rejects_invalid_allowlist(allowlist):
    with pytest.raises(RuntimeError, match="Refusing to start:.*ADMIN_IP_ALLOWLIST"):
        assert_admin_config(configured(admin_ip_allowlist=allowlist))


@pytest.mark.parametrize("field", ["admin_origin", "admin_hash_pepper", "admin_worker_token"])
def test_startup_rejects_admin_value_reused_by_other_setting(field):
    settings = configured()
    settings.export_pass_secret = getattr(settings, field)
    with pytest.raises(RuntimeError, match="Refusing to start:"):
        assert_admin_config(settings)
