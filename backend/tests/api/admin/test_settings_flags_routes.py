from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.origin import AdminOriginMiddleware
from app.api.admin.settings_flags import router
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminAuditLog, AdminSession, AdminUser
from app.models.app_settings import AppSetting, FeatureFlag
from app.services.admin import session
from app.services.settings import clear_settings_cache, flag_enabled


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    monkeypatch.setattr(settings, "environment", "production")
    clear_settings_cache()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, FeatureFlag.__table__])
    tokens = {}
    with Session(engine) as db:
        for name, role in (("owner", "owner"), ("second", "owner"), ("ops", "ops"), ("support", "support")):
            actor = AdminUser(email=f"invented.{name}@example.test", name=f"Invented {name}", role=role, status="active")
            db.add(actor)
            now = datetime.now(timezone.utc)
            pending, token = session.start_pending(db, actor, ip=None, user_agent=None, now=now)
            tokens[name] = session.promote(db, pending, "active", now=now)
        db.commit()
    app = FastAPI()
    app.add_middleware(AdminOriginMiddleware)
    app.include_router(router)
    def database():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = database
    with TestClient(app, base_url="https://admin.unifolio.in", headers={"Origin": "https://admin.unifolio.in"}) as client:
        yield client, tokens, engine
    engine.dispose()
    clear_settings_cache()


def login(client, tokens, name):
    client.cookies.clear()
    client.cookies.set(session.ADMIN_COOKIE, tokens[name])


def test_setting_proposal_approval_and_rejection(api):
    client, tokens, engine = api
    login(client, tokens, "ops")
    payload = {"key": "reminders.weekly_cap", "value": 2, "effective_from": "2026-01-01", "reason": "Test"}
    proposed = client.post("/admin/api/settings", json=payload)
    assert proposed.status_code == 201
    row_id = proposed.json()["id"]
    with Session(engine) as db:
        assert db.get(AppSetting, row_id).approved_by is None
    assert client.post(f"/admin/api/settings/{row_id}/approve", json={"reason": "Review"}).status_code == 403
    login(client, tokens, "owner")
    assert client.post(f"/admin/api/settings/{row_id}/approve", json={"reason": "Review"}).status_code == 204
    login(client, tokens, "ops")
    rejected = client.post("/admin/api/settings", json={**payload, "value": 3}).json()["id"]
    login(client, tokens, "owner")
    assert client.post(f"/admin/api/settings/{rejected}/reject", json={"reason": "Reject"}).status_code == 204
    assert client.post(f"/admin/api/settings/{rejected}/approve", json={"reason": "Review"}).status_code == 409
    assert client.post("/admin/api/settings/rollback", json={"key": "reminders.weekly_cap", "to_row_id": row_id, "effective_from": "2026-01-01", "reason": "Restore"}).status_code == 201


def test_production_flag_requires_different_owner_and_kill_is_immediate(api):
    client, tokens, engine = api
    login(client, tokens, "owner")
    payload = {"key": "mfcentral", "environment": "production", "on": True, "allow_list": [], "reason": "Test"}
    response = client.post("/admin/api/flags", json=payload)
    assert response.status_code == 201
    row_id = response.json()["id"]
    assert client.post(f"/admin/api/flags/{row_id}/approve", json={"reason": "Review"}).status_code == 403
    login(client, tokens, "second")
    assert client.post(f"/admin/api/flags/{row_id}/approve", json={"reason": "Review"}).status_code == 204
    with Session(engine) as db:
        assert flag_enabled(db, "mfcentral")
    login(client, tokens, "owner")
    assert client.post("/admin/api/flags/kill", json={"key": "mfcentral", "environment": "production", "reason": "Emergency"}).status_code == 201
    with Session(engine) as db:
        assert not flag_enabled(db, "mfcentral")


def test_ops_can_stage_and_support_cannot_write(api):
    client, tokens, _ = api
    payload = {"key": "mfcentral", "environment": "production", "on": True, "allow_list": [], "reason": "Test"}
    login(client, tokens, "ops")
    assert client.post("/admin/api/flags", json=payload).status_code == 403
    assert client.post("/admin/api/flags", json={**payload, "environment": "staging"}).status_code == 201
    login(client, tokens, "support")
    assert client.post("/admin/api/flags", json={**payload, "environment": "staging"}).status_code == 403
    assert client.post("/admin/api/settings", json={"key": "reminders.weekly_cap", "value": 2, "effective_from": "2026-01-01", "reason": "Test"}).status_code == 403


def test_invalid_and_secret_values_are_rejected(api):
    client, tokens, _ = api
    login(client, tokens, "owner")
    payload = {"key": "xray.change_pct", "value": "-1", "effective_from": "2026-01-01", "reason": "Test"}
    assert client.post("/admin/api/settings", json=payload).status_code == 400
    assert client.post("/admin/api/settings", json={**payload, "key": "access_token"}).status_code == 400
    assert client.post("/admin/api/settings", json={**payload, "value": "0.5", "reason": "  "}).status_code == 400
