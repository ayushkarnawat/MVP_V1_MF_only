import re
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.base import Base
from app.models.admin import AdminSigninSource, AdminAuditLog, AdminSession, AdminUser
from app.models.app_settings import AppSetting
from app.models.auth import AuthRequestGuard
from app.services.admin import signin, session
from app.services.admin.audit import verify_chain
from app.services.admin.crypto import hash_code
from app.services.settings import clear_settings_cache
from scripts import admin_bootstrap


NOW = datetime(2026, 12, 1, 10, tzinfo=timezone.utc)
IP = "192.0.2.7"
EMAIL = "invented.admin@example.test"


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setattr(settings, "admin_hash_pepper", "invented-admin-test-pepper-123456789")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    clear_settings_cache()
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AdminSigninSource.__table__, AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, AuthRequestGuard.__table__])
    with Session(engine) as db:
        yield db
    engine.dispose()
    clear_settings_cache()


@pytest.fixture
def owner(db):
    row = AdminUser(email=EMAIL, name="Invented Admin", role="owner", status="active")
    db.add(row)
    db.commit()
    return row


@pytest.fixture
def sent(monkeypatch):
    messages = []

    class Provider:
        def send_email(self, to, subject, body, html_body=None):
            messages.append({"to": to, "subject": subject, "body": body, "html_body": html_body})

    monkeypatch.setattr(signin, "get_email_provider", lambda: Provider())
    return messages


def request(db, email=EMAIL, now=NOW, ip=IP):
    return signin.request_email(db, email, ip=ip, user_agent="Invented Agent", now=now)


def code(sent):
    return re.search(r"\b\d{6}\b", sent[-1]["body"]).group()


def test_email_code_gives_active_session_directly(db, owner, sent):
    pending = request(db, " INVENTED.ADMIN@EXAMPLE.TEST ")
    row = db.scalar(select(AdminSession).where(AdminSession.stage == "email"))
    assert row.code_hash == hash_code(code(sent))
    assert (row.code_expires_at.replace(tzinfo=timezone.utc) - NOW) == timedelta(minutes=5)
    active = signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    assert active != pending
    assert session.resolve(db, pending, now=NOW, touch=False) is None
    assert session.resolve(db, active, now=NOW, touch=False).stage == "active"
    assert owner.last_sign_in_at is not None and owner.failed_attempts == 0
    assert [row.action for row in db.scalars(select(AdminAuditLog))] == ["signin.ok"]
    assert verify_chain(db).ok


def test_invited_admin_becomes_active_only_after_right_code(db, owner, sent):
    owner.status = "invited"
    db.commit()
    pending = request(db)
    assert owner.status == "invited"
    active = signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    assert owner.status == "active"
    assert session.resolve(db, active, now=NOW, touch=False) is not None


def test_unknown_and_deactivated_emails_send_nothing_and_have_no_audit(db, owner, sent):
    owner.status = "deactivated"
    db.commit()
    tokens = [request(db), request(db, "unknown@example.test")]
    assert len(set(tokens)) == 2 and all(len(token) >= 43 for token in tokens)
    assert sent == []
    assert db.scalars(select(AdminSession)).all() == []
    assert db.scalars(select(AdminAuditLog)).all() == []


def test_five_wrong_codes_lock_15_minutes_and_cannot_reset_by_resending(db, owner, sent):
    pending = request(db)
    correct = code(sent)
    wrong = "000000" if correct != "000000" else "999999"
    for index in range(5):
        pending = request(db, now=NOW + timedelta(seconds=index))
        with pytest.raises(signin.SigninError) as error:
            signin.verify_email(db, pending, wrong, ip=IP, now=NOW + timedelta(seconds=index))
        # The fifth wrong code locks the account and says so (423), not "wrong code".
        assert (error.value.status_code, error.value.detail) == ((423, "locked") if index == 4 else (401, "invalid_code"))
    assert error.value.retry_after == 15 * 60
    assert owner.failed_attempts == 5 and owner.locked_until is not None
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, pending, correct, ip=IP, now=NOW + timedelta(seconds=5))
    assert (error.value.status_code, error.value.detail, error.value.retry_after) == (423, "locked", 15 * 60 - 1)
    with pytest.raises(signin.SigninError) as error:
        request(db, now=NOW + timedelta(minutes=1))
    assert (error.value.status_code, error.value.retry_after) == (423, 14 * 60 + 4)
    assert len(sent) == 1
    actions = [row.action for row in db.scalars(select(AdminAuditLog).order_by(AdminAuditLog.id))]
    assert actions.count("signin.failed") == 5 and actions.count("signin.locked") == 1
    locked = db.scalar(select(AdminAuditLog).where(AdminAuditLog.action == "signin.locked"))
    assert locked.actor_id is None and locked.reason == "IP 192.0.•.•"
    later = NOW + timedelta(minutes=16)
    pending = request(db, now=later)
    active = signin.verify_email(db, pending, code(sent), ip=IP, now=later)
    assert owner.failed_attempts == 0 and owner.locked_until is None
    assert session.resolve(db, active, now=later, touch=False) is not None
    assert verify_chain(db).ok


def test_email_code_expires_after_5_minutes(db, owner, sent):
    pending = request(db)
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, pending, code(sent), ip=IP, now=NOW + timedelta(minutes=5))
    assert error.value.status_code == 401
    assert owner.status == "active"


def test_resends_at_same_timestamp_return_live_pending_cookies(db, owner, sent):
    for _ in range(3):
        pending = request(db)
        row = session.resolve(db, pending, now=NOW, touch=False)
        assert row is not None and row.stage == "email"
    assert len(sent) == 1


def test_failure_count_survives_error_and_resend_across_db_sessions(db, owner, sent):
    request(db)
    correct = code(sent)
    wrong = "000000" if correct != "000000" else "999999"
    for index in range(1, 6):
        now = NOW + timedelta(seconds=index)
        with Session(db.get_bind(), autoflush=False) as attempt:
            pending = request(attempt, now=now)
            with pytest.raises(signin.SigninError) as error:
                signin.verify_email(attempt, pending, wrong, ip=IP, now=now)
            assert (error.value.status_code, error.value.detail) == ((423, "locked") if index == 5 else (401, "invalid_code"))
        with Session(db.get_bind(), autoflush=False) as persisted:
            admin = persisted.scalar(select(AdminUser).where(AdminUser.email == EMAIL))
            assert admin.failed_attempts == index
            source = persisted.get(AdminSigninSource, (admin.id, signin._ip_hash(IP)))
            assert source.failed_attempts == index
            if index == 5:
                assert session._utc(source.locked_until) == now + timedelta(minutes=15)


def test_resend_throttled_60s_and_old_cookie_dies(db, owner, sent):
    first = request(db)
    original = code(sent)
    second = request(db, now=NOW + timedelta(seconds=59))
    assert len(sent) == 1 and second != first
    assert session.resolve(db, first, now=NOW, touch=False) is None
    with pytest.raises(signin.SigninError):
        signin.verify_email(db, first, original, ip=IP, now=NOW + timedelta(seconds=59))
    active = signin.verify_email(db, second, original, ip=IP, now=NOW + timedelta(seconds=59))
    assert session.resolve(db, active, now=NOW + timedelta(seconds=59), touch=False) is not None
    request(db, now=NOW + timedelta(seconds=60))
    assert len(sent) == 2


def test_code_and_cookie_cannot_be_replayed(db, owner, sent):
    pending = request(db)
    signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    assert error.value.status_code == 401


def test_per_address_limit_counts_unknowns_and_knowns(db, owner, sent):
    for index in range(10):
        request(db, f"unknown{index}@example.test")
    with pytest.raises(signin.SigninError) as error:
        request(db)
    assert error.value.status_code == 429 and sent == []
    assert db.scalars(select(AdminAuditLog)).all() == []
    assert len(request(db, ip="198.51.100.7")) >= 43
    assert len(request(db, now=NOW + timedelta(minutes=10))) >= 43


def test_ip_allowlist_applies_to_request_and_verify(db, owner, sent, monkeypatch):
    monkeypatch.setattr(settings, "admin_ip_allowlist", "192.0.2.0/24")
    request(db, ip="198.51.100.7")
    assert sent == []
    pending = request(db)
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, pending, code(sent), ip="198.51.100.7", now=NOW)
    assert error.value.status_code == 403


def test_per_address_limit_normalizes_ipv6(db, sent):
    for _ in range(10):
        request(db, "unknown@example.test", ip="2001:db8::1")
    with pytest.raises(signin.SigninError) as error:
        request(db, "unknown@example.test", ip="2001:0db8:0000:0000:0000:0000:0000:0001")
    assert error.value.status_code == 429


def test_failed_delivery_returns_opaque_token_and_allows_retry(db, owner, sent, monkeypatch, caplog):
    class FailingProvider:
        def send_email(self, to, subject, body, html_body=None):
            raise signin.EmailSendError("Invented delivery failure")

    monkeypatch.setattr(signin, "get_email_provider", lambda: FailingProvider())
    token = request(db)
    assert session.resolve(db, token, now=NOW, touch=False) is None
    assert "Invented delivery failure" not in caplog.text
    retry = []

    class WorkingProvider:
        def send_email(self, to, subject, body, html_body=None):
            retry.append(body)

    monkeypatch.setattr(signin, "get_email_provider", lambda: WorkingProvider())
    request(db, now=NOW + timedelta(seconds=1))
    assert len(retry) == 1


def test_failed_delivery_is_recorded_by_type_without_the_address(db, owner, monkeypatch, caplog):
    class FailingProvider:
        def send_email(self, to, subject, body, html_body=None):
            raise signin.EmailSendError("Invented delivery failure for invented.admin@example.test")

    monkeypatch.setattr(signin, "get_email_provider", lambda: FailingProvider())
    caplog.set_level("WARNING")
    request(db)  # still returns a token (202), revealing nothing
    rows = db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "signin.delivery_failed")).all()
    assert len(rows) == 1 and rows[0].actor_id is None and "EmailSendError" in rows[0].reason
    assert "EmailSendError" in caplog.text
    recorded = str([(r.target, r.reason, r.after) for r in rows]) + caplog.text
    assert EMAIL not in recorded and "Invented delivery failure" not in recorded
    assert verify_chain(db).ok


def test_correct_code_from_another_cookie_is_rejected(db, owner, sent):
    pending = request(db)
    with pytest.raises(signin.SigninError):
        signin.verify_email(db, "invented-customer-cookie", code(sent), ip=IP, now=NOW)
    assert session.resolve(db, pending, now=NOW, touch=False).stage == "email"


def test_sign_out_revokes_active_session(db, owner, sent):
    pending = request(db)
    active = signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    signin.sign_out(db, active, ip=IP, now=NOW)
    assert session.resolve(db, active, now=NOW, touch=False) is None


def test_codes_and_identifiers_are_not_in_audit_or_logs(db, owner, sent, caplog):
    pending = request(db)
    signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    records = str([(row.target, row.before, row.after, row.reason) for row in db.scalars(select(AdminAuditLog))])
    for sensitive in (code(sent), pending, EMAIL, IP):
        assert sensitive not in records and sensitive not in caplog.text


def test_bootstrap_creates_one_owner_only(db):
    owner = admin_bootstrap.create_owner(db, email=EMAIL, name="Invented Owner")
    assert owner.role == "owner" and owner.status == "invited"
    with pytest.raises(ValueError):
        admin_bootstrap.create_owner(db, email="second@example.test", name="Second Invented")
    second = admin_bootstrap.create_owner(db, email="second@example.test", name="Second Invented", force_second=True)
    assert second.role == "owner" and db.scalar(select(AdminUser).where(AdminUser.id == second.id)) is not None


def test_other_ip_cannot_replace_pending_but_account_lock_applies_everywhere(db, owner, sent):
    legitimate = request(db)
    legitimate_code = code(sent)
    attacker_ip = "198.51.100.9"
    for index in range(5):
        pending = request(db, ip=attacker_ip, now=NOW + timedelta(seconds=index))
        wrong = "000000" if code(sent) != "000000" else "999999"
        with pytest.raises(signin.SigninError) as error:
            signin.verify_email(db, pending, wrong, ip=attacker_ip, now=NOW + timedelta(seconds=index))
        assert (error.value.status_code, error.value.detail) == ((423, "locked") if index == 4 else (401, "invalid_code"))
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, legitimate, legitimate_code, ip=IP, now=NOW + timedelta(seconds=6))
    assert (error.value.status_code, error.value.detail) == (423, "locked")


def test_pending_code_cannot_charge_another_ip(db, owner, sent):
    pending = request(db)
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, pending, code(sent), ip="198.51.100.9", now=NOW)
    assert (error.value.status_code, error.value.detail) == (401, "invalid_code")
    active = signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    assert session.resolve(db, active, now=NOW, touch=False) is not None


def test_expired_code_ends_pending_without_audit_flood(db, owner, sent):
    pending = request(db)
    for _ in range(3):
        with pytest.raises(signin.SigninError) as error:
            signin.verify_email(db, pending, code(sent), ip=IP, now=NOW + timedelta(minutes=5))
        assert (error.value.status_code, error.value.detail) == (401, "invalid_code")
    row = db.scalar(select(AdminSession).where(AdminSession.token_hash == session._hash_token(pending)))
    assert row.ended_at is not None and row.end_reason == "code_expired"
    assert db.scalars(select(AdminAuditLog)).all() == []


def test_verify_rate_limit_counts_invalid_cookies_and_survives_sessions(db, owner, sent):
    for _ in range(10):
        with Session(db.get_bind()) as attempt:
            with pytest.raises(signin.SigninError) as error:
                signin.verify_email(attempt, "unknown", "000000", ip=IP, now=NOW)
            assert error.value.status_code == 401
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, "unknown", "000000", ip=IP, now=NOW)
    assert (error.value.status_code, error.value.detail) == (429, "rate_limited")
    assert db.scalars(select(AdminAuditLog)).all() == []
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, "unknown", "000000", ip="198.51.100.9", now=NOW)
    assert error.value.status_code == 401


@pytest.mark.parametrize("days,allowed", [(7, True), (8, False)])
def test_old_invitations_cannot_request_email_codes(db, owner, sent, days, allowed):
    owner.status = "invited"
    owner.created_at = NOW - timedelta(days=days)
    db.commit()
    pending = request(db)
    assert bool(sent) == allowed
    if not allowed:
        assert db.scalars(select(AdminSession)).all() == []
        with pytest.raises(signin.SigninError) as error:
            signin.verify_email(db, pending, "000000", ip=IP, now=NOW)
        assert (error.value.status_code, error.value.detail) == (401, "invalid_code")


def test_invitation_expiring_during_pending_code_cannot_verify(db, owner, sent):
    owner.status = "invited"
    owner.created_at = NOW - timedelta(days=7) + timedelta(minutes=1)
    db.commit()
    pending = request(db)
    with pytest.raises(signin.SigninError) as error:
        signin.verify_email(db, pending, code(sent), ip=IP, now=NOW + timedelta(minutes=2))
    assert (error.value.status_code, error.value.detail) == (401, "invalid_code")
    assert owner.status == "invited"


def test_invitation_age_setting_is_honored(db, owner, sent):
    owner.status = "invited"
    owner.created_at = NOW - timedelta(days=8)
    db.add(AppSetting(key="admin.invite_expiry_days", value=10, effective_from=NOW.date(),
                      set_by=str(owner.id), approved_by=str(owner.id), reason="Test"))
    db.commit()
    pending = request(db)
    assert len(sent) == 1
    active = signin.verify_email(db, pending, code(sent), ip=IP, now=NOW)
    assert session.resolve(db, active, now=NOW, touch=False) is not None


def test_wrong_tries_across_addresses_lock_account_until_exact_expiry(db, owner, sent):
    for index in range(5):
        ip = f"192.0.2.{index+10}"
        now = NOW + timedelta(seconds=index)
        pending = request(db, ip=ip, now=now)
        wrong = "000000" if code(sent) != "000000" else "999999"
        with pytest.raises(signin.SigninError):
            signin.verify_email(db, pending, wrong, ip=ip, now=now)
    assert owner.failed_attempts == 5
    expiry = NOW + timedelta(minutes=15, seconds=4)
    assert session._utc(owner.locked_until) == expiry
    count = len(sent)
    with pytest.raises(signin.SigninError) as error:
        request(db, ip="198.51.100.10", now=expiry-timedelta(microseconds=1))
    assert (error.value.status_code, error.value.retry_after) == (423, 1)
    assert len(sent) == count
    with pytest.raises(signin.SigninError):
        signin.verify_email(db, pending, code(sent), ip=ip, now=NOW+timedelta(seconds=5))
    pending = request(db, ip="198.51.100.10", now=expiry)
    active = signin.verify_email(db, pending, code(sent), ip="198.51.100.10", now=expiry)
    assert session.resolve(db, active, now=expiry, touch=False).stage == "active"
    assert owner.failed_attempts == 0 and owner.locked_until is None


def test_email_cooldown_is_account_wide(db, owner, sent):
    request(db)
    request(db, ip="198.51.100.10", now=NOW+timedelta(seconds=59))
    assert len(sent) == 1
    request(db, ip="198.51.100.11", now=NOW+timedelta(seconds=60))
    assert len(sent) == 2


def test_code_email_cap_survives_rotating_addresses_and_db_sessions(db, owner, sent):
    for index in range(5):
        with Session(db.get_bind()) as attempt:
            request(attempt, ip=f"192.0.2.{index+10}", now=NOW+timedelta(minutes=index))
    token = request(db, ip="198.51.100.10", now=NOW+timedelta(minutes=5))
    unknown = request(db, "unknown@example.test", ip="198.51.100.11", now=NOW+timedelta(minutes=5))
    assert len(token) >= 43 and len(unknown) >= 43
    assert session.resolve(db, token, now=NOW+timedelta(minutes=5), touch=False) is None
    assert len(sent) == 5
    request(db, ip="198.51.100.10", now=NOW+timedelta(minutes=10))
    assert len(sent) == 6
