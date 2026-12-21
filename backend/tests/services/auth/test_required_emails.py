import uuid
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.config import settings
from app.models.notifications import NotificationDelivery, NotificationKind
from app.models.user import User
from app.services.auth import otp, head_change, contact_change_events as contact
from app.services.auth.email_provider import EmailSendError
from app.services.auth import email_templates as templates
from app.services.notifications import service
from app.services.notifications.kinds import KIND_SEED


class Mailbox:
    def __init__(self, error=None):
        self.sent = []
        self.error = error
    def send_email(self, to, subject, body, html_body=None):
        self.sent.append((to, subject, body, html_body, {}))
        if self.error:
            raise self.error
    def send_with_headers(self, to, subject, body, html_body=None, *, headers=None):
        self.sent.append((to, subject, body, html_body, headers))
        if self.error:
            raise self.error
        return "provider-id"


@pytest.fixture
def setup(db_session, monkeypatch):
    db_session.add_all(NotificationKind(**asdict(item)) for item in KIND_SEED if item.key != "security_account")
    user = User(phone_number="+919000000001", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.commit()
    mailbox = Mailbox()
    monkeypatch.setattr(settings, "email_delivery_mode", "ses")
    for module in (otp, head_change, contact):
        monkeypatch.setattr(module, "get_email_provider", lambda: mailbox)
    monkeypatch.setattr(otp, "generate_otp", lambda: "741852")
    return user, mailbox


def rows(db):
    return db.scalars(select(NotificationDelivery)).all()


def required(db, mailbox, **kw):
    return service.send_required_now(db, kind="security_account", to="Alice@Example.test", subject="Private subject", text="code 741852 https://example.test/#token=secret", html="private html", dedupe_key=kw.pop("dedupe_key", "test"), provider=mailbox, **kw)


def test_required_dedupes_and_stores_no_secret(db_session, setup):
    user, mailbox = setup
    row = required(db_session, mailbox, account_id=user.id)
    assert required(db_session, mailbox, account_id=user.id).id == row.id
    assert len(mailbox.sent) == 1
    assert mailbox.sent[0][4] == {}
    assert row.status == "sent" and row.provider_id == "provider-id" and row.attempts == 1
    assert row.to_masked == "a***@e***.test"
    dump = repr(row.__dict__)
    for secret in ("Alice@Example.test", "741852", "https://example.test", "Private subject", "private html"):
        assert secret not in dump
    second = service.send_required_now(db_session, kind="security_account", to="alice@example.test", subject="s", text="t", html=None, dedupe_key="second", provider=mailbox)
    assert row.to_hash == second.to_hash and len(row.to_hash) == 64


def test_required_audit_rolls_back_with_callers_transaction(db_session, setup):
    user, mailbox = setup
    user.email = "rolled-back@example.test"
    required(db_session, mailbox)
    db_session.rollback()
    assert db_session.get(User, user.id).email is None
    assert rows(db_session) == []
    assert len(mailbox.sent) == 1


def test_required_failure_is_audited_without_retry_or_secret(db_session, setup):
    error = EmailSendError("private recipient and token")
    mailbox = Mailbox(error)
    with pytest.raises(EmailSendError) as caught:
        required(db_session, mailbox)
    assert caught.value is error
    row = rows(db_session)[0]
    assert (row.status, row.error, row.attempts, row.next_attempt_at) == ("failed", "EmailSendError", 1, None)
    assert "private recipient" not in repr(row.__dict__)


def test_otp_resend_dedupes_per_generation_and_preserves_template(db_session, setup):
    _, mailbox = setup
    request, code = otp.create_otp_request(db_session, "alice@example.test", channel="email")
    assert code is None
    expected = ("Your Unifolio verification code", "Your Unifolio verification code is 741852. It expires in 5 minutes. If you didn't request it, contact us at support@unifolio.in.", templates.otp_email_html("741852", 5))
    assert mailbox.sent[0][1:4] == expected
    first = rows(db_session)[0]
    assert first.dedupe_key == f"otp:{request.id}:{request.created_at.replace(tzinfo=timezone.utc).isoformat()}"
    request.created_at -= timedelta(minutes=2)
    db_session.commit()
    again, _ = otp.create_otp_request(db_session, "alice@example.test", channel="email")
    assert again.id == request.id and len(mailbox.sent) == 2
    assert len({r.dedupe_key for r in rows(db_session)}) == 2


def test_otp_failure_does_not_engage_throttle(db_session, setup):
    _, mailbox = setup
    mailbox.error = EmailSendError("no mail")
    with pytest.raises(EmailSendError):
        otp.create_otp_request(db_session, "alice@example.test", channel="email")
    assert db_session.query(otp.OtpRequest).count() == 0
    assert rows(db_session)[0].status == "failed"


@pytest.mark.parametrize("role", ["new_head_changed", "old_head_changed", "old_head_undo", "reversed"])
def test_head_notices_preserve_each_template_and_are_audited(db_session, setup, role):
    user, mailbox = setup
    request = SimpleNamespace(id=uuid.uuid4(), user_id=user.id, undo_expires_at=datetime(2026,12,8,tzinfo=timezone.utc), snapshot={})
    if role == "reversed":
        head_change._send_reversal_notices(db_session, request, restored_head_name="Old", other_head_name="New", new_head_emails=["new@example.test"], old_head_emails=["old@example.test"])
        expected = templates.head_change_reversed_email(restored_head_name="Old", other_head_name="New")
        index = 0
    else:
        head_change._send_completion_notices(db_session, request, new_head_name="New", old_head_name="Old", new_head_email="new@example.test", old_head_emails=["old@example.test"], undo_token="private-undo")
        index = {"new_head_changed":0,"old_head_changed":1,"old_head_undo":2}[role]
        if role == "old_head_undo":
            expected = templates.head_change_undo_email(undo_url=settings.frontend_base_url.rstrip("/") + "/undo-head-change#token=private-undo", valid_until=request.undo_expires_at)
        else:
            builder = templates.head_changed_for_new_head_email if index == 0 else templates.head_changed_for_old_head_email
            expected = builder(new_head_name="New", old_head_name="Old")
    assert mailbox.sent[index][1:4] == expected
    assert len(rows(db_session)) == len(mailbox.sent)
    assert all(r.status == "sent" and r.account_id == user.id for r in rows(db_session))
    assert "private-undo" not in repr([r.__dict__ for r in rows(db_session)])


def test_contact_notice_preserves_template_and_is_audited(db_session, setup):
    user, mailbox = setup
    contact.send_contact_change_notice(db_session, account_id=user.id, channel="email", old_value="old@example.test", account_email="new@example.test", new_value="new@example.test", raw_token="private-reverse")
    expected = templates.contact_changed_email(channel="email", new_value_masked=contact.mask_value("email", "new@example.test"), reverse_url=settings.frontend_base_url.rstrip("/") + "/reverse-contact-change#token=private-reverse&channel=email")
    assert mailbox.sent[0][1:4] == expected
    row = rows(db_session)[0]
    assert row.account_id == user.id and row.status == "sent"
    assert "private-reverse" not in repr(row.__dict__)


def test_contact_route_passes_session_and_account_and_persists_audit(client, monkeypatch):
    from tests.api.test_contact_change_routes import _signup, _db
    token, user_id = _signup(client, "+919300000099")
    db = _db(client)
    db.add_all(NotificationKind(**asdict(item)) for item in KIND_SEED if item.key != "security_account")
    user = db.get(User, uuid.UUID(user_id))
    user.email = "old@example.test"
    user.onboarding_completed_at = datetime.now(timezone.utc)
    db.commit()
    mailbox = Mailbox()
    monkeypatch.setattr(contact, "get_email_provider", lambda: mailbox)
    headers = {"Authorization": f"Bearer {token}"}
    requested = client.post("/auth/contact-change/request", json={"channel":"email", "identifier":"new@example.test"}, headers=headers)
    verified = client.post("/auth/contact-change/verify", json={"channel":"email", "identifier":"new@example.test", "otp":requested.json()["otp"]}, headers=headers)
    assert verified.status_code == 200
    db.expire_all()
    assert [(r.account_id,r.status) for r in rows(db)] == [(user.id,"sent")]
    assert len(mailbox.sent) == 1



@pytest.mark.parametrize("reversed", [False, True])
def test_head_notice_send_failures_are_recorded_and_logged_without_raising(db_session, setup, caplog, reversed):
    from app.models.auth import HeadChangeRequest
    from app.models.user import HouseholdMember
    user, mailbox = setup
    members = [HouseholdMember(user_id=user.id, name=name, created_at=datetime.now(timezone.utc)) for name in ("Old", "New")]
    db_session.add_all(members)
    db_session.flush()
    request = HeadChangeRequest(user_id=user.id, from_member_id=members[0].id, to_member_id=members[1].id,
                                expires_at=datetime.now(timezone.utc) + timedelta(days=1), undo_expires_at=datetime.now(timezone.utc) + timedelta(days=1), snapshot={})
    db_session.add(request)
    db_session.commit()
    mailbox.error = EmailSendError("private-token-and-recipient")
    if reversed:
        head_change._send_reversal_notices(db_session, request, restored_head_name="Old", other_head_name="New", new_head_emails=["new@example.test"], old_head_emails=["old@example.test"])
    else:
        head_change._send_completion_notices(db_session, request, new_head_name="New", old_head_name="Old", new_head_email="new@example.test", old_head_emails=["old@example.test"], undo_token="private-undo")
    assert all(r.status == "failed" and r.error == "EmailSendError" for r in rows(db_session))
    assert len(rows(db_session)) == (2 if reversed else 3)
    assert "EmailSendError" in caplog.text and "private-token-and-recipient" not in caplog.text


def test_contact_audit_commit_failure_does_not_fail_a_completed_change(client, monkeypatch, caplog):
    from sqlalchemy.orm import Session
    from app.api import auth as auth_api
    from tests.api.test_contact_change_routes import _signup, _db
    token, user_id = _signup(client, "+919300000098")
    db = _db(client)
    user = db.get(User, uuid.UUID(user_id))
    user.email = "old@example.test"
    user.onboarding_completed_at = datetime.now(timezone.utc)
    db.commit()
    mailbox = Mailbox()
    monkeypatch.setattr(contact, "get_email_provider", lambda: mailbox)
    original_notice, original_commit = auth_api.send_contact_change_notice, Session.commit
    def notice(session, **kwargs):
        original_notice(session, **kwargs)
        session.info["fail_audit_commit"] = True
    def commit(session):
        if session.info.pop("fail_audit_commit", False):
            raise RuntimeError("private-database-details")
        return original_commit(session)
    monkeypatch.setattr(auth_api, "send_contact_change_notice", notice)
    monkeypatch.setattr(Session, "commit", commit)
    headers = {"Authorization": f"Bearer {token}"}
    requested = client.post("/auth/contact-change/request", json={"channel":"email", "identifier":"new@example.test"}, headers=headers)
    verified = client.post("/auth/contact-change/verify", json={"channel":"email", "identifier":"new@example.test", "otp":requested.json()["otp"]}, headers=headers)
    assert verified.status_code == 200
    db.expire_all()
    assert db.get(User, uuid.UUID(user_id)).email == "new@example.test"
    assert len(mailbox.sent) == 1
    assert "RuntimeError" in caplog.text and "private-database-details" not in caplog.text
