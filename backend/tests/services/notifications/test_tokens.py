import base64
import hashlib
import hmac
import json
import uuid

import pytest

from app.config import settings
from app.services.notifications.tokens import make_unsubscribe_token, read_unsubscribe_token, unsubscribe_url


def test_token_round_trips_and_binds_account_and_kind():
    account = uuid.uuid4()
    token = make_unsubscribe_token(account, "monthly_reminder")
    assert read_unsubscribe_token(token) == (account, "monthly_reminder")
    payload, signature = token.split(".")
    assert len(signature) == 64
    assert str(account) not in token
    assert read_unsubscribe_token(payload + "." + "0" * 64) is None
    changed = base64.urlsafe_b64encode(json.dumps({"account_id": str(uuid.uuid4()), "kind": "monthly_reminder"}).encode()).decode().rstrip("=")
    assert read_unsubscribe_token(changed + "." + signature) is None
    other_signature = hmac.new(b"other-secret", payload.encode(), hashlib.sha256).hexdigest()
    assert read_unsubscribe_token(payload + "." + other_signature) is None


@pytest.mark.parametrize("bad", ["", "abc", "x.y", "a.b.c", ".", "☃.abc", "a" * 5000])
def test_bad_tokens_return_none(bad):
    assert read_unsubscribe_token(bad) is None


@pytest.mark.parametrize("data", [None, [], {}, {"account_id": "invalid", "kind": "monthly_reminder"},
                                   {"account_id": str(uuid.UUID(int=1)), "kind": "security_account"},
                                   {"account_id": str(uuid.UUID(int=1)), "kind": "unknown"},
                                   {"account_id": str(uuid.UUID(int=1)), "kind": ["monthly_reminder"]}])
def test_even_correctly_signed_invalid_payloads_are_refused(data):
    payload = base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    signature = hmac.new(settings.unsubscribe_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    assert read_unsubscribe_token(payload + "." + signature) is None


@pytest.mark.parametrize("kind", ["security_account", "import_needs_you", "product_notice", "unknown"])
def test_token_for_a_required_or_unknown_kind_is_refused_at_issue_time(kind):
    with pytest.raises(ValueError):
        make_unsubscribe_token(uuid.uuid4(), kind)


def test_empty_secret_never_issues_or_accepts_tokens(monkeypatch):
    token = make_unsubscribe_token(uuid.uuid4(), "monthly_reminder")
    monkeypatch.setattr(settings, "unsubscribe_secret", "")
    assert read_unsubscribe_token(token) is None
    with pytest.raises(ValueError):
        make_unsubscribe_token(uuid.uuid4(), "monthly_reminder")


def test_unsubscribe_url_uses_api_origin_then_frontend(monkeypatch):
    account = uuid.uuid4()
    monkeypatch.setattr(settings, "export_api_origin", "https://api.example.test/")
    monkeypatch.setattr(settings, "frontend_base_url", "https://app.example.test/")
    url = unsubscribe_url(account, "monthly_reminder")
    assert url.startswith("https://api.example.test/notifications/unsubscribe/")
    assert read_unsubscribe_token(url.rsplit("/", 1)[1]) == (account, "monthly_reminder")
    monkeypatch.setattr(settings, "export_api_origin", "")
    assert unsubscribe_url(account, "monthly_reminder").startswith("https://app.example.test/notifications/unsubscribe/")
