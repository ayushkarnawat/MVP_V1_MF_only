from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.admins import router as admins_router
from app.api.admin.me import router as me_router
from app.api.admin.origin import AdminOriginMiddleware
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.reg_items import RegItem
from app.models.admin import AdminAuditLog, AdminSession, AdminUser
from app.models.app_settings import AppSetting, FeatureFlag
from app.services.admin import admins, session
from app.services.settings import clear_settings_cache


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    monkeypatch.setattr(settings, "environment", "staging")
    clear_settings_cache()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, FeatureFlag.__table__, RegItem.__table__])

    class Provider:
        def send_email(self, to, subject, body, html_body=None):
            pass

    monkeypatch.setattr(admins, "get_email_provider", lambda: Provider())
    with Session(engine) as db:
        owner = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner", status="active")
        db.add(owner)
        now = datetime.now(timezone.utc) - timedelta(minutes=5)
        row, token = session.start_pending(db, owner, ip="192.0.2.7", user_agent="Test", now=now)
        token = session.promote(db, row, "active", now=now)
        db.commit()
    app = FastAPI()
    app.add_middleware(AdminOriginMiddleware)
    app.include_router(admins_router)
    app.include_router(me_router)

    def database():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = database
    with TestClient(app, base_url="https://admin.unifolio.in", headers={"Origin": "https://admin.unifolio.in"}) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client, engine
    engine.dispose()
    clear_settings_cache()


def test_me_lists_permissions_without_sliding_idle_and_reads_feature_flag(api):
    client, engine = api
    with Session(engine) as db:
        before = db.scalar(select(AdminSession).where(AdminSession.stage == "active")).last_seen_at
    response = client.get("/admin/api/me")
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "owner" and "admins.manage" in body["permissions"]
    assert body["features"] == {"mfcentral": False} and body["environment"] == "staging"
    assert 0 < body["idle_seconds_left"] <= 1500 and body["session_seconds_left"] > 0
    with Session(engine) as db:
        assert db.scalar(select(AdminSession).where(AdminSession.stage == "active")).last_seen_at == before
        db.add(FeatureFlag(key="mfcentral", environment="staging", on=True, allow_list=[], approved_by=str(db.scalar(select(AdminUser.id)))))
        db.commit()
    clear_settings_cache()
    assert client.get("/admin/api/me").json()["features"] == {"mfcentral": True}


def test_session_extend_slides_idle_without_extending_absolute_expiry(api):
    client, engine = api
    with Session(engine) as db:
        row = db.scalar(select(AdminSession).where(AdminSession.stage == "active"))
        before, expires = row.last_seen_at, row.expires_at
    assert client.post("/admin/api/session/extend").status_code == 200
    with Session(engine) as db:
        row = db.scalar(select(AdminSession).where(AdminSession.stage == "active"))
        assert row.last_seen_at > before and row.expires_at == expires


def test_invite_change_role_deactivate_and_reason_validation(api):
    client, _ = api
    payload = {"email": "invented.ops@example.test", "name": "Invented Ops", "role": "ops", "reason": "Test"}
    invited = client.post("/admin/api/admins", json=payload)
    assert invited.status_code == 201
    target = invited.json()["id"]
    assert invited.json()["status"] == "invited"
    assert client.post(f"/admin/api/admins/{target}/role", json={"role": "support", "reason": "Test"}).json()["role"] == "support"
    assert client.post(f"/admin/api/admins/{target}/deactivate", json={"reason": "Test"}).json()["status"] == "deactivated"
    assert client.post("/admin/api/admins", json={**payload, "reason": "  "}).status_code == 400
    listing = client.get("/admin/api/admins").json()
    assert len(listing) == 2
    assert "token_hash" not in str(listing) and "ip_hash" not in str(listing)


def test_support_gets_403_on_admin_management(api):
    client, engine = api
    with Session(engine) as db:
        owner = db.scalar(select(AdminUser))
        owner.role = "support"
        db.commit()
    response = client.get("/admin/api/admins")
    assert response.status_code == 403 and response.json() == {"detail": "permission_denied"}


def test_owner_cannot_demote_or_deactivate_self(api):
    client, _ = api
    owner_id = client.get("/admin/api/me").json()["id"]
    assert client.post(f"/admin/api/admins/{owner_id}/role", json={"role": "ops", "reason": "Test"}).status_code == 403
    assert client.post(f"/admin/api/admins/{owner_id}/deactivate", json={"reason": "Test"}).status_code == 403


def test_reset_signin_and_revoke_session_routes(api):
    client, engine = api
    invited = client.post("/admin/api/admins", json={"email": "invented.ops@example.test", "name": "Invented Ops", "role": "ops", "reason": "Test"})
    target_id = invited.json()["id"]
    with Session(engine) as db:
        target = db.scalar(select(AdminUser).where(AdminUser.email == "invented.ops@example.test"))
        row, token = session.start_pending(db, target, ip=None, user_agent=None, now=datetime.now(timezone.utc))
        db.commit()
    reset = client.post(f"/admin/api/admins/{target_id}/reset-second-factor", json={"reason": "Test"})
    assert reset.status_code == 200 and reset.json()["status"] == "invited" and reset.json()["sessions"] == []
    with Session(engine) as db:
        own_session_id = str(db.scalar(select(AdminSession).where(AdminSession.stage == "active")).id)
    assert client.request("DELETE", f"/admin/api/admins/sessions/{own_session_id}", json={"reason": "Test"}).status_code == 204
    assert client.get("/admin/api/me").status_code == 401


def test_session_fields_match_frontend_contract_and_missing_ip_is_a_string(api):
    client, engine = api
    with Session(engine) as db:
        active = db.scalar(select(AdminSession).where(AdminSession.stage == "active"))
        active.ip_hash = None
        db.commit()
        expected_started = session._utc(active.created_at).isoformat().replace("+00:00", "Z")
    listing = client.get("/admin/api/admins")
    assert listing.status_code == 200
    row = listing.json()[0]["sessions"][0]
    assert set(row) == {"id", "started", "last_seen", "ip_masked"}
    assert row["started"] == expected_started
    assert isinstance(row["last_seen"], str) and isinstance(row["ip_masked"], str)
    assert row["ip_masked"] == "Unavailable"


def test_owner_grant_proposal_is_returned_and_approved_by_second_owner(api):
    client, engine = api
    with Session(engine) as db:
        second = AdminUser(email="second@example.test", name="Second", role="owner", status="active")
        db.add(second)
        now = datetime.now(timezone.utc)
        pending, token = session.start_pending(db, second, ip=None, user_agent=None, now=now)
        token = session.promote(db, pending, "active", now=now)
        db.commit()
    invited = client.post("/admin/api/admins", json={"email": "new-owner@example.test", "name": "New Owner",
                            "role": "owner", "reason": "Propose"})
    assert invited.status_code == 201
    body = invited.json()
    assert body["role"] != "owner" and body["status"] == "deactivated"
    proposal = body["pending_owner_grant_id"]
    assert isinstance(proposal, int)
    path = f"/admin/api/admins/owner-grants/{proposal}/approve"
    assert client.post(path, json={"reason": "Self approve"}).status_code == 403
    client.cookies.set(session.ADMIN_COOKIE, token)
    approved = client.post(path, json={"reason": "Reviewed"})
    assert approved.status_code == 200
    assert approved.json()["role"] == "owner" and approved.json()["status"] == "invited"
    assert approved.json()["pending_owner_grant_id"] is None
    assert client.post(path, json={"reason": "Replay"}).status_code == 409
