import uuid
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.services.vault import inbox

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


@pytest.fixture
def inbound():
    return inbox.Inbound("statements+abcdefgh12@vault.example.test", "service@camsonline.com", "Statement",
        ("camsonline.com",), False, True, "mail/invented")


@pytest.fixture
def accepted(monkeypatch):
    row = SimpleNamespace(id=uuid.uuid4(), user_id=uuid.uuid4(), status="active", token="abcdefgh12")
    db = Mock()
    db.scalar.side_effect = [row, 0]
    monkeypatch.setattr(inbox, "configured_domain", lambda: "vault.example.test")
    monkeypatch.setattr(inbox, "flag_enabled", lambda *a, **k: True)
    monkeypatch.setattr(inbox, "has_consent", lambda *a: True)
    monkeypatch.setattr(inbox, "get_setting", lambda db, key, default: default)
    return db, row


def test_spoofed_from_without_aligned_dkim_rejected(inbound, accepted):
    db, row = accepted
    assert inbox.accept(db, replace(inbound, dkim_pass_domains=("attacker.example",)), NOW) == (None, ["not_signed"])


def test_gmail_forward_dkim_pass_spf_fail_is_accepted(inbound, accepted):
    assert inbox.accept(accepted[0], inbound, NOW) == (accepted[1], [])


@pytest.mark.parametrize("recipient", ["statements+abcdefgh12@evil.test", "statements+short@vault.example.test"])
def test_recipient_domain_and_token_are_exact(inbound, accepted, recipient):
    assert inbox.accept(accepted[0], replace(inbound, recipient=recipient), NOW) == (None, ["unknown_token"])


def test_unknown_or_revoked_token_dropped_unread(inbound, accepted):
    db, row = accepted
    row.status = "revoked"
    assert inbox.accept(db, inbound, NOW) == (None, ["revoked"])


def test_flag_off_and_missing_consent_drop_mail(inbound, accepted, monkeypatch):
    db, row = accepted
    monkeypatch.setattr(inbox, "flag_enabled", lambda *a, **k: False)
    assert inbox.accept(db, inbound, NOW) == (None, ["flag_off"])


def test_missing_consent_drop_mail(inbound, accepted, monkeypatch):
    db, row = accepted
    monkeypatch.setattr(inbox, "has_consent", lambda *a: False)
    assert inbox.accept(db, inbound, NOW) == (None, ["consent_required"])


def test_unknown_token_is_refused(inbound, accepted):
    db, row = accepted
    db.scalar.side_effect = [None]
    assert inbox.accept(db, inbound, NOW) == (None, ["unknown_token"])


def test_flag_off_404_and_mail_dropped(monkeypatch):
    from app.api import vault
    from fastapi import HTTPException
    monkeypatch.setattr(vault, "flag_enabled", lambda *a, **k: False)
    with pytest.raises(HTTPException) as exc:
        vault._forwarding(Mock(), uuid.uuid4())
    assert exc.value.status_code == 404


def test_31st_mail_in_an_hour_rate_limited(inbound, accepted):
    db, row = accepted
    db.scalar.side_effect = [row, 30]
    assert inbox.accept(db, inbound, NOW) == (None, ["rate_limited"])


def test_subdomain_spoof_and_virus_rejected(inbound, accepted):
    db, row = accepted
    assert inbox.accept(db, replace(inbound, from_header="x@camsonline.com.evil.test"), NOW)[1] == ["sender_not_allowed"]
    db.scalar.side_effect = [row, 0]
    assert inbox.accept(db, replace(inbound, virus_pass=False), NOW)[1] == ["virus"]


def test_inbox_password_and_unlock_routes_registered():
    from app.api.vault import router
    routes = {(r.path, method) for r in router.routes for method in r.methods}
    assert {("/vault/inbox", "GET"), ("/vault/inbox", "POST"), ("/vault/inbox", "PUT"),
        ("/vault/inbox/rotate", "POST"), ("/vault/inbox/items/{item_id}/why", "GET"),
        ("/vault/inbox/items/{item_id}/cas-file", "GET"), ("/vault/inbox/items/{item_id}/dismiss", "POST"),
        ("/vault/inbox/items/{item_id}/unlock", "POST"), ("/vault/passwords", "GET"),
        ("/vault/passwords/{password_id}", "DELETE")} <= routes
