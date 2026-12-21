import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.auth import router
from app.api.admin.origin import AdminOriginMiddleware
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminSigninSource, AdminAuditLog, AdminSession, AdminUser
from app.models.app_settings import AppSetting
from app.models.auth import AuthRequestGuard
from app.services.admin import signin
from app.services.settings import clear_settings_cache


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    monkeypatch.setattr(settings, "admin_hash_pepper", "invented-admin-test-pepper-123456789")
    sent = []

    class Provider:
        def send_email(self, to, subject, body, html_body=None):
            sent.append(body)

    monkeypatch.setattr(signin, "get_email_provider", lambda: Provider())
    clear_settings_cache()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminSigninSource.__table__, AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, AuthRequestGuard.__table__])
    with Session(engine) as db:
        db.add(AdminUser(email="invented.admin@example.test", name="Invented Admin", role="owner", status="invited"))
        db.commit()
    app = FastAPI()
    app.add_middleware(AdminOriginMiddleware)
    app.include_router(router)

    def database():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = database
    with TestClient(app, base_url="https://admin.unifolio.in", headers={"Origin": "https://admin.unifolio.in", "X-Forwarded-For": "192.0.2.7"}) as client:
        yield client, sent, engine
    engine.dispose()
    clear_settings_cache()


def test_unknown_and_known_email_answer_identically(api):
    client, sent, _ = api
    known = client.post("/admin/api/auth/email/request", json={"email": "invented.admin@example.test"})
    unknown = client.post("/admin/api/auth/email/request", json={"email": "unknown@example.test"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json() == {"sent": True}
    assert set(known.headers) == set(unknown.headers)
    for response in (known, unknown):
        cookie = response.headers["set-cookie"]
        assert "__Host-admin_session=" in cookie and "HttpOnly" in cookie and "Secure" in cookie
        assert "SameSite=strict" in cookie and "Path=/" in cookie and "Domain=" not in cookie
    assert len(sent) == 1


def test_email_only_sign_in_and_sign_out(api):
    client, sent, engine = api
    assert client.post("/admin/api/auth/email/request", json={"email": "invented.admin@example.test"}).status_code == 202
    pending = client.cookies.get("__Host-admin_session")
    code = re.search(r"\b\d{6}\b", sent[-1]).group()
    verified = client.post("/admin/api/auth/email/verify", json={"code": code})
    assert verified.status_code == 204 and verified.content == b""
    assert client.cookies.get("__Host-admin_session") != pending
    with Session(engine) as db:
        assert db.scalar(select(AdminUser)).status == "active"
        assert db.scalar(select(AdminSession).where(AdminSession.stage == "active")).ended_at is None
    result = client.post("/admin/api/auth/sign-out")
    assert result.status_code == 204 and result.content == b""
    assert not client.cookies.get("__Host-admin_session")
    with Session(engine) as db:
        assert db.scalar(select(AdminSession).where(AdminSession.stage == "active")).ended_at is not None


def test_right_code_cannot_be_replayed(api):
    client, sent, _ = api
    client.post("/admin/api/auth/email/request", json={"email": "invented.admin@example.test"})
    pending = client.cookies.get("__Host-admin_session")
    code = re.search(r"\b\d{6}\b", sent[-1]).group()
    assert client.post("/admin/api/auth/email/verify", json={"code": code}).status_code == 204
    client.cookies.clear()
    client.cookies.set("__Host-admin_session", pending)
    assert client.post("/admin/api/auth/email/verify", json={"code": code}).status_code == 401


def test_lockout_and_rate_limit(api):
    client, sent, _ = api
    client.post("/admin/api/auth/email/request", json={"email": "invented.admin@example.test"})
    code = re.search(r"\b\d{6}\b", sent[-1]).group()
    wrong = "000000" if code != "000000" else "999999"
    for _ in range(4):
        assert client.post("/admin/api/auth/email/verify", json={"code": wrong}).status_code == 401
    fifth = client.post("/admin/api/auth/email/verify", json={"code": wrong})
    assert fifth.status_code == 423 and 890 <= int(fifth.headers["Retry-After"]) <= 900
    locked = client.post("/admin/api/auth/email/verify", json={"code": code})
    assert locked.status_code == 423 and locked.json()["detail"] == "locked" and int(locked.headers["Retry-After"]) > 0
    again = client.post("/admin/api/auth/email/request", json={"email": "invented.admin@example.test"})
    assert again.status_code == 423 and int(again.headers["Retry-After"]) > 0
    for _ in range(8):
        assert client.post("/admin/api/auth/email/request", json={"email": "unknown@example.test"}).status_code == 202
    assert client.post("/admin/api/auth/email/request", json={"email": "unknown@example.test"}).status_code == 429


@pytest.mark.parametrize("path", ["totp/verify", "totp/enroll/start", "totp/enroll/confirm", "recovery-codes/regenerate"])
def test_deferred_routes_do_not_exist(api, path):
    client, _, _ = api
    assert client.post("/admin/api/auth/" + path, json={}).status_code == 404


def test_customer_bearer_token_cannot_verify(api):
    client, _, _ = api
    assert client.post("/admin/api/auth/email/verify", json={"code": "123456"}, headers={"Authorization": "Bearer invented-customer-token"}).status_code == 401
