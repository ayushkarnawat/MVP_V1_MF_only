"""For Claude: in-process API checks, no external HTTP."""
from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.page_speed import router
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminSession, AdminUser
from app.models.app_settings import AppSetting
from app.models.page_speed import PageSpeed
from app.services.admin import session
from app.services.settings import clear_settings_cache


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    clear_settings_cache()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AppSetting.__table__, PageSpeed.__table__])
    with Session(engine) as db:
        owner = AdminUser(name="Invented Owner", email="owner@example.test", role="owner", status="active")
        db.add(owner)
        now = datetime.now(timezone.utc)
        pending, _ = session.start_pending(db, owner, ip=None, user_agent=None, now=now)
        token = session.promote(db, pending, "active", now=now)
        db.commit()
    app = FastAPI()
    app.include_router(router)
    def database():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client, engine
    engine.dispose()
    clear_settings_cache()


def test_admin_without_system_view_gets_403(api):
    client, engine = api
    with Session(engine) as db:
        db.scalar(select(AdminUser)).role = "reviewer"
        db.commit()
    assert client.get("/admin/api/page-speed").status_code == 403


def test_page_speed_default_contract_and_invalid_week(api):
    client, _ = api
    response = client.get("/admin/api/page-speed")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"week", "from", "to", "slow_parts", "total_parts", "slow_requests", "total_requests", "slowest", "rows"}
    assert body["week"] == "this" and body["slowest"] is None and body["rows"] == []
    for week in ("last", "4"):
        assert client.get("/admin/api/page-speed", params={"week": week}).json()["week"] == week
    assert client.get("/admin/api/page-speed?week=invalid").status_code == 422
    client.cookies.clear()
    assert client.get("/admin/api/page-speed").status_code == 401
