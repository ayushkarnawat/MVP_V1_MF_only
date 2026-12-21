import hashlib
from datetime import date, datetime, timedelta, timezone
from http.cookies import SimpleCookie

import pytest
from fastapi import Response
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.admin import AdminSession, AdminUser
from app.models.app_settings import AppSetting
from app.services.admin import session
from app.services.settings import clear_settings_cache


NOW = datetime(2026, 12, 1, 10, tzinfo=timezone.utc)


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


@pytest.fixture
def db():
    clear_settings_cache()
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AppSetting.__table__])
    with Session(engine) as db:
        yield db
    engine.dispose()
    clear_settings_cache()


@pytest.fixture
def owner(db):
    owner = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner", status="active")
    db.add(owner)
    db.flush()
    return owner


def start(db, owner):
    return session.start_pending(db, owner, ip="192.0.2.7", user_agent="Invented Agent", now=NOW)


def test_pending_stores_hash_and_metadata_only(db, owner):
    row, token = start(db, owner)
    assert len(token) >= 43
    assert row.id is not None and row.stage == "email"
    assert row.token_hash == hashlib.sha256(token.encode()).hexdigest()
    assert row.ip_hash is not None and row.ip_hash != "192.0.2.7"
    assert row.user_agent == "Invented Agent"
    assert utc(row.expires_at) == NOW + timedelta(hours=8)
    assert utc(row.created_at) == utc(row.last_seen_at) == NOW
    assert row.code_hash is None and row.code_attempts == 0


def test_unknown_admin_gets_random_token_without_a_row(db):
    first_row, first = start(db, None)
    second_row, second = start(db, None)
    assert first_row is second_row is None
    assert first != second and len(first) >= 43
    assert db.scalars(select(AdminSession)).all() == []


def test_admin_cookie_is_secure_and_host_only():
    response = Response()
    session.set_cookie(response, "invented-session-token")
    cookies = SimpleCookie(response.headers["set-cookie"])
    cookie = cookies["__Host-admin_session"]
    assert cookie.value == "invented-session-token"
    assert cookie["httponly"] and cookie["secure"]
    assert cookie["samesite"] == "strict" and cookie["path"] == "/"
    assert cookie["domain"] == ""


def test_resolve_unknown_token_and_deactivated_admin(db, owner):
    row, token = start(db, owner)
    assert session.resolve(db, "invented-invalid-token", now=NOW, touch=False) is None
    assert session.resolve(db, token, now=NOW, touch=False).id == row.id
    owner.status = "deactivated"
    db.flush()
    assert session.resolve(db, token, now=NOW, touch=False) is None


def test_me_does_not_extend_idle(db, owner):
    row, token = start(db, owner)
    later = NOW + timedelta(minutes=5)
    assert session.resolve(db, token, now=later, touch=False).id == row.id
    assert utc(row.last_seen_at) == NOW
    assert session.resolve(db, token, now=later, touch=True).id == row.id
    assert utc(row.last_seen_at) == later


@pytest.mark.parametrize("elapsed,valid", [(timedelta(minutes=29, seconds=59), True), (timedelta(minutes=30), False)])
def test_idle_limit_boundary(db, owner, elapsed, valid):
    row, token = start(db, owner)
    assert (session.resolve(db, token, now=NOW + elapsed, touch=False) is not None) is valid


def test_absolute_limit_applies_even_while_busy(db, owner):
    row, token = start(db, owner)
    row.last_seen_at = NOW + timedelta(hours=7, minutes=59)
    db.flush()
    assert session.resolve(db, token, now=NOW + timedelta(hours=8), touch=True) is None


def test_limits_come_from_settings(db, owner):
    db.add_all([AppSetting(key="admin.session_idle_minutes", value=5, effective_from=date(2026, 1, 1), approved_by=str(owner.id)),
                AppSetting(key="admin.session_max_hours", value=2, effective_from=date(2026, 1, 1), approved_by=str(owner.id))])
    db.flush()
    row, token = start(db, owner)
    assert utc(row.expires_at) == NOW + timedelta(hours=2)
    assert session.resolve(db, token, now=NOW + timedelta(minutes=5), touch=False) is None
    row.last_seen_at = NOW + timedelta(hours=1, minutes=59)
    db.flush()
    assert session.resolve(db, token, now=NOW + timedelta(hours=2), touch=False) is None


def test_promote_issues_new_token_and_kills_old(db, owner):
    old, token = start(db, owner)
    old.code_hash = "invented-code-hash"
    new_token = session.promote(db, old, "active", now=NOW + timedelta(minutes=1))
    assert new_token != token
    assert session.resolve(db, token, now=NOW + timedelta(minutes=1), touch=False) is None
    new = session.resolve(db, new_token, now=NOW + timedelta(minutes=1), touch=False)
    assert new.id != old.id and new.stage == "active"
    assert new.code_hash is None
    assert utc(new.created_at) == NOW and utc(new.expires_at) == NOW + timedelta(hours=8)
    assert new.ip_hash == old.ip_hash and new.user_agent == old.user_agent
    with pytest.raises(ValueError):
        session.promote(db, old, "active", now=NOW + timedelta(minutes=2))


@pytest.mark.parametrize("stage", ["email", "totp", "enroll", "unknown"])
def test_promote_rejects_other_stages(db, owner, stage):
    row, token = start(db, owner)
    with pytest.raises(ValueError):
        session.promote(db, row, stage, now=NOW)
    assert session.resolve(db, token, now=NOW, touch=False) is not None


def test_promote_rejects_expired_session(db, owner):
    row, token = start(db, owner)
    with pytest.raises(ValueError):
        session.promote(db, row, "active", now=NOW + timedelta(minutes=30))


def test_revoke_and_revoke_all_only_end_live_sessions(db, owner):
    first, first_token = start(db, owner)
    second, second_token = start(db, owner)
    session.revoke(db, first.id, "Test single revoke")
    assert first.end_reason == "Test single revoke"
    assert session.resolve(db, first_token, now=NOW, touch=False) is None
    assert db.scalar(select(AdminSession.end_reason).where(AdminSession.id == first.id)) == "Test single revoke"
    assert first.end_reason == "Test single revoke"
    assert session.revoke_all_for(db, owner.id, "Test all revoke") == 1
    assert session.resolve(db, second_token, now=NOW, touch=False) is None
    assert second.end_reason == "Test all revoke"
    assert first.end_reason == "Test single revoke"
    assert session.revoke_all_for(db, owner.id, "Repeated") == 0
