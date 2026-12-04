import hashlib
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.deps import ANY_ADMIN, require_admin
from app.api.admin.origin import AdminOriginMiddleware
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminSession, AdminUser
from app.models.app_settings import AppSetting
from app.services.admin.session import ADMIN_COOKIE, promote, start_pending
from app.services.auth.session import get_current_session
from app.services.settings import clear_settings_cache


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    clear_settings_cache()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AppSetting.__table__])
    app = FastAPI()
    app.add_middleware(AdminOriginMiddleware)

    def database():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = database

    @app.get("/admin/api/me")
    def me(request: Request, admin=Depends(require_admin(ANY_ADMIN, touch=False))):
        return {"role": admin.role, "stage": request.state.admin_session.stage}

    @app.api_route("/admin/api/jobs", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def jobs(admin=Depends(require_admin("jobs.run"))):
        return {"ok": True}

    @app.get("/auth/me")
    def customer(session=Depends(get_current_session)):
        return {"ok": True}

    def cookie(*, role="owner", stage="active", status="active", elapsed=timedelta(minutes=5)):
        with Session(engine) as db:
            now = datetime.now(timezone.utc) - elapsed
            admin = AdminUser(email=f"invented.{role}.{stage}.{status}@example.test", name="Invented Admin", role=role, status=status)
            db.add(admin)
            db.flush()
            row, token = start_pending(db, admin, ip="192.0.2.7", user_agent="Test", now=now)
            if stage == "active":
                token = promote(db, row, "active", now=now)
            db.commit()
            return token

    with TestClient(app, base_url="https://admin.unifolio.in") as client:
        yield client, cookie, engine
    engine.dispose()
    clear_settings_cache()


def test_customer_token_rejected_on_admin_routes(api):
    client, _, _ = api
    response = client.get("/admin/api/me", headers={"Authorization": "Bearer invented-customer-token"})
    assert response.status_code == 401


def test_admin_cookie_rejected_on_customer_routes(api):
    client, cookie, _ = api
    client.cookies.set(ADMIN_COOKIE, cookie())
    assert client.get("/auth/me").status_code == 401


@pytest.mark.parametrize("host", ["ls-staging-api.example.test", "admin.unifolio.in.evil.test", "admin.unifolio.in:444"])
def test_admin_routes_404_on_wrong_host(api, host):
    client, _, _ = api
    assert client.get("/admin/api/me", headers={"Host": host}).status_code == 404
    assert client.get("/auth/me", headers={"Host": host}).status_code == 401


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("origin", [None, "https://evil.example.test", "https://admin.unifolio.in.evil.test"])
def test_unsafe_method_needs_matching_origin(api, method, origin):
    client, _, _ = api
    headers = {"Origin": origin} if origin is not None else {}
    assert client.request(method, "/admin/api/jobs", headers=headers).status_code == 403


def test_active_admin_and_matching_origin_are_accepted(api):
    client, cookie, _ = api
    client.cookies.set(ADMIN_COOKIE, cookie())
    assert client.get("/admin/api/me").json() == {"role": "owner", "stage": "active"}
    assert client.post("/admin/api/jobs", headers={"Origin": "https://admin.unifolio.in"}).json() == {"ok": True}


def test_trailing_slash_in_admin_origin_still_accepts_the_browser_origin(api, monkeypatch):
    # The start-up check allows ADMIN_ORIGIN="https://host/"; browsers send no slash.
    client, cookie, _ = api
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in/")
    client.cookies.set(ADMIN_COOKIE, cookie())
    assert client.post("/admin/api/jobs", headers={"Origin": "https://admin.unifolio.in"}).json() == {"ok": True}
    assert client.post("/admin/api/jobs", headers={"Origin": "https://evil.example.test"}).status_code == 403
    assert client.post("/admin/api/jobs", headers={"Origin": "https://admin.unifolio.in/"}).status_code == 403


def test_pending_session_rejected_everywhere(api):
    client, cookie, _ = api
    client.cookies.set(ADMIN_COOKIE, cookie(stage="email"))
    assert client.get("/admin/api/me").status_code == 401
    assert client.get("/admin/api/jobs").status_code == 401


def test_expired_session_rejected(api):
    client, cookie, engine = api
    client.cookies.set(ADMIN_COOKIE, cookie())
    with Session(engine) as db:
        row = db.query(AdminSession).filter_by(stage="active").one()
        row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    assert client.get("/admin/api/me").status_code == 401


def test_role_is_checked_on_server(api):
    client, cookie, _ = api
    client.cookies.set(ADMIN_COOKIE, cookie(role="support"))
    assert client.get("/admin/api/me").status_code == 200
    response = client.get("/admin/api/jobs")
    assert response.status_code == 403 and response.json() == {"detail": "permission_denied"}


def test_deactivated_admin_session_dies_at_once(api):
    client, cookie, engine = api
    token = cookie()
    client.cookies.set(ADMIN_COOKIE, token)
    with Session(engine) as db:
        admin = db.query(AdminUser).one()
        admin.status = "deactivated"
        db.commit()
    assert client.get("/admin/api/me").status_code == 401


def test_changed_role_takes_effect_on_next_request(api):
    client, cookie, engine = api
    client.cookies.set(ADMIN_COOKIE, cookie())
    assert client.get("/admin/api/jobs").status_code == 200
    with Session(engine) as db:
        admin = db.query(AdminUser).one()
        admin.role = "reviewer"
        db.commit()
    response = client.get("/admin/api/jobs")
    assert response.status_code == 403 and response.json() == {"detail": "permission_denied"}


def test_me_does_not_extend_idle(api):
    client, cookie, engine = api
    token = cookie()
    client.cookies.set(ADMIN_COOKIE, token)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    with Session(engine) as db:
        before = db.query(AdminSession).filter_by(token_hash=token_hash).one().last_seen_at
    assert client.get("/admin/api/me").status_code == 200
    with Session(engine) as db:
        assert db.query(AdminSession).filter_by(token_hash=token_hash).one().last_seen_at == before
    assert client.get("/admin/api/jobs").status_code == 200
    with Session(engine) as db:
        assert db.query(AdminSession).filter_by(token_hash=token_hash).one().last_seen_at > before


@pytest.mark.parametrize("ip,expected", [("192.0.2.7", 200), ("198.51.100.7", 403), ("invalid", 403)])
def test_ip_allowlist_blocks_outside_address(api, monkeypatch, ip, expected):
    client, cookie, _ = api
    client.cookies.set(ADMIN_COOKIE, cookie())
    monkeypatch.setattr(settings, "admin_ip_allowlist", "192.0.2.0/24")
    assert client.get("/admin/api/me", headers={"X-Forwarded-For": ip}).status_code == expected


def test_empty_origin_allows_local_development(api, monkeypatch):
    client, cookie, _ = api
    client.cookies.set(ADMIN_COOKIE, cookie())
    monkeypatch.setattr(settings, "admin_origin", "")
    assert client.post("/admin/api/jobs", headers={"Host": "localhost", "Origin": "http://localhost:5173"}).status_code == 200


@pytest.mark.parametrize("authenticated", [True, False])
def test_admin_private_reads_are_never_cacheable(api, authenticated):
    client, cookie, _ = api
    if authenticated:
        client.cookies.set(ADMIN_COOKIE, cookie())
    response = client.get("/admin/api/me")
    assert response.status_code == (200 if authenticated else 401)
    assert response.headers.get("cache-control") == "no-store"
    assert "cache-control" not in client.get("/auth/me").headers
