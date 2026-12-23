from datetime import datetime, timezone

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.collector_deps import require_collector
from app.api.admin.deps import require_admin
from app.api.admin.origin import AdminOriginMiddleware
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminAuditLog, AdminSession, AdminUser
from app.models.app_settings import AppSetting
from app.models.pipelines import CollectorDevice
from app.services.admin.session import ADMIN_COOKIE, promote, start_pending
from app.services.intake.devices import create_device


EXTENSION = "chrome-extension://" + "a" * 32
ADMIN = "https://admin.example.test"


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_origin", ADMIN)
    monkeypatch.setattr(settings, "collector_extension_origin", EXTENSION)
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__,
                                          AdminAuditLog.__table__, CollectorDevice.__table__,
                                          AppSetting.__table__])
    app = FastAPI()
    app.add_middleware(AdminOriginMiddleware)
    def database():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = database
    @app.api_route("/admin/api/collector/due", methods=["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE"])
    def collector(identity=Depends(require_collector)):
        return {"ok": True}
    for path in ("/admin/api/me", "/admin/api/jobs", "/admin/api/collector", "/admin/api/collectors"):
        def admin(identity=Depends(require_admin("pipelines.run", touch=False))):
            return {"ok": True}
        app.add_api_route(path, admin, methods=["GET", "POST"])
    with Session(engine) as db:
        owner = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner", status="active")
        db.add(owner)
        db.commit()
        _, key = create_device(db, owner, "Invented laptop")
        now = datetime.now(timezone.utc)
        row, _ = start_pending(db, owner, ip="192.0.2.7", user_agent="Test", now=now)
        cookie = promote(db, row, "active", now=now)
        db.commit()
    with TestClient(app, base_url=ADMIN) as client:
        yield client, key, cookie
    engine.dispose()


def test_collector_key_opens_no_other_admin_address(api):
    client, key, _ = api
    statuses = [client.get(path, headers={"Authorization": f"Collector {key}"}).status_code
                for path in ("/admin/api/me", "/admin/api/jobs", "/admin/api/collector", "/admin/api/collectors")]
    assert all(status in (401, 403) for status in statuses)


def test_admin_cookie_is_ignored_on_collector_addresses(api):
    client, _, cookie = api
    client.cookies.set(ADMIN_COOKIE, cookie)
    response = client.get("/admin/api/collector/due")
    assert (response.status_code, response.json()) == (401, {"detail": "collector_key_invalid"})


@pytest.mark.parametrize("origin", [ADMIN, "null", "chrome-extension://" + "b" * 32])
def test_only_the_extension_origin_may_post_to_collector(api, origin):
    client, key, _ = api
    response = client.post("/admin/api/collector/due", headers={"Authorization": f"Collector {key}", "Origin": origin})
    assert (response.status_code, response.json()) == (403, {"detail": "origin_denied"})
    response = client.post("/admin/api/collector/due", headers={"Authorization": f"Collector {key}", "Origin": EXTENSION})
    assert response.status_code == 200
    assert not any(name.startswith("access-control-") for name in response.headers)


def test_collector_get_without_origin_needs_a_key(api):
    client, key, _ = api
    assert client.get("/admin/api/collector/due").status_code == 401
    assert client.get("/admin/api/collector/due", headers={"Authorization": f"Collector {key}"}).status_code == 200


def test_other_admin_addresses_keep_todays_rule(api):
    client, _, cookie = api
    client.cookies.set(ADMIN_COOKIE, cookie)
    assert client.post("/admin/api/jobs", headers={"Origin": EXTENSION}).status_code == 403
    assert client.post("/admin/api/jobs", headers={"Origin": ADMIN}).status_code == 200


@pytest.mark.parametrize("method", ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
def test_empty_setting_closes_collector_addresses(api, monkeypatch, method):
    client, key, _ = api
    monkeypatch.setattr(settings, "collector_extension_origin", "")
    assert client.request(method, "/admin/api/collector/due", headers={"Authorization": f"Collector {key}"}).status_code == 404
