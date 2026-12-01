import hashlib
import hmac

import pytest

from app.config import settings
from app.services.admin.crypto import hash_code, mask_email, mask_ip, redact


def test_hash_code_is_keyed(monkeypatch):
    monkeypatch.setattr(settings, "admin_hash_pepper", "invented-test-pepper-one")
    first = hash_code("invented-code")
    assert first == hmac.new(b"invented-test-pepper-one", b"invented-code", hashlib.sha256).hexdigest()
    monkeypatch.setattr(settings, "admin_hash_pepper", "invented-test-pepper-two")
    assert hash_code("invented-code") != first
    assert len(first) == 64


@pytest.mark.parametrize("value,expected", [
    ("PAN ABCDE1234F ok", "PAN [pan] ok"),
    ("Authorization: Bearer invented-test-value", "Authorization: Bearer [token]"),
    ("token=invented-test-value&ok=1", "token=[token]&ok=1"),
    ("TOKEN=invented-test-value", "TOKEN=[token]"),
    ("raw " + "a" * 64, "raw [token]"),
    ("raw " + "Z" * 32 + "==", "raw [token]"),
    ("mail invented.person@example.test", "mail i•••@example.test"),
    ("job finished: 12 rows", "job finished: 12 rows"),
])
def test_redact_masks_pan_and_tokens(value, expected):
    assert redact(value) == expected


@pytest.mark.parametrize("value,expected", [
    ("?access_token=abc123secret", "?access_token=[token]"),
    ("?refresh_token=abc123secret&ok=1", "?refresh_token=[token]&ok=1"),
    ('{"token": "abc123secret"}', '{"token": "[token]"}'),
])
def test_redact_masks_access_refresh_and_json_tokens(value, expected):
    assert redact(value) == expected


def test_redact_masks_lowercase_pan():
    assert redact("PAN abcde1234f ok") == "PAN [pan] ok"


def test_mask_email_and_ip():
    assert mask_email("invented@example.test") == "i•••@example.test"
    assert mask_ip("192.0.2.7") == "192.0.•.•"
    assert mask_ip("2001:db8:1234:5678::1") == "2001:db8:1234:5678:•:•:•:•"
