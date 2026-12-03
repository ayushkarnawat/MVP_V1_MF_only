from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.jobs import router
from app.api.admin.origin import AdminOriginMiddleware
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminAuditLog, AdminSession, AdminUser, JobExecution, JobRegistry
from app.models.app_settings import AppSetting
from app.services.admin import run_now, session
from app.services.settings import clear_settings_cache


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    monkeypatch.setattr(settings, "admin_worker_token", "invented-worker-test-token")
    monkeypatch.setattr(settings, "worker_container_url", "http://worker.example.test:8008")
    monkeypatch.setattr(run_now.httpx, "post", lambda *args, **kwargs: SimpleNamespace(raise_for_status=lambda: None))
    clear_settings_cache()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, JobRegistry.__table__, JobExecution.__table__])
    with Session(engine) as db:
        actor = AdminUser(email="invented.ops@example.test", name="Invented Ops", role="ops", status="active")
        db.add(actor)
        now = datetime.now(timezone.utc)
        pending, _ = session.start_pending(db, actor, ip=None, user_agent=None, now=now)
        token = session.promote(db, pending, "active", now=now)
        db.commit()
    app = FastAPI()
    app.add_middleware(AdminOriginMiddleware)
    app.include_router(router)
    def database():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = database
    with TestClient(app, base_url="https://admin.unifolio.in", headers={"Origin": "https://admin.unifolio.in"}) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client, engine
    engine.dispose()
    clear_settings_cache()


def test_run_now_returns_202_and_conflict(api):
    client, engine = api
    body = {"params": {}, "dry_run": False, "reason": "Test"}
    response = client.post("/admin/api/jobs/nav-daily/run", json=body)
    assert response.status_code == 202
    with Session(engine) as db:
        assert db.get(JobExecution, response.json()["execution_id"]).status == "running"
    assert client.post("/admin/api/jobs/nav-daily/run", json=body).status_code == 409


def test_bad_params_reason_and_dry_run_are_422(api):
    client, _ = api
    for body in ({"params": {"unknown": 1}, "dry_run": False, "reason": "Test"},
                 {"params": {}, "dry_run": True, "reason": "Test"},
                 {"params": {}, "dry_run": False, "reason": "  "}):
        assert client.post("/admin/api/jobs/nav-daily/run", json=body).status_code == 422


def test_support_cannot_run_jobs(api):
    client, engine = api
    with Session(engine) as db:
        actor = db.scalar(select(AdminUser))
        actor.role = "support"
        db.commit()
    assert client.post("/admin/api/jobs/nav-daily/run", json={"params": {}, "dry_run": False, "reason": "Test"}).status_code == 403
