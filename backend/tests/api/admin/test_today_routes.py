from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.admin.audit import router as audit_router
from app.api.admin.jobs import router as jobs_router, history_router
from app.api.admin.today import router as today_router
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminAuditLog, AdminSession, AdminUser, JobExecution, JobRegistry
from app.models.app_settings import AppSetting
from app.services.admin import session
from app.services.admin.audit import audit
from app.services.admin.job_catalog import sync_registry
from app.services.settings import clear_settings_cache


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    clear_settings_cache()
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, JobRegistry.__table__, JobExecution.__table__])
    with Session(engine) as db:
        sync_registry(db)
        owner = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner", status="active")
        db.add(owner)
        now = datetime.now(timezone.utc)
        pending, token = session.start_pending(db, owner, ip=None, user_agent=None, now=now)
        token = session.promote(db, pending, "active", now=now)
        for index in range(3):
            audit(db, owner, "settings.propose", "invented", before={"key": "xray.change_pct", "value": index}, after={"key": "xray.change_pct", "value": index + 1}, reason="=1+1" if index == 0 else "Test")
        db.add(JobExecution(job="nav-daily", started_at=now, ended_at=now, status="ok", triggered_by="cron", log_excerpt="Invented private log"))
        db.commit()
    app = FastAPI()
    app.include_router(today_router)
    app.include_router(jobs_router)
    app.include_router(history_router)
    app.include_router(audit_router)
    def database():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = database
    with TestClient(app) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client, engine
    engine.dispose()
    clear_settings_cache()


def test_today_exact_top_level_shape_and_reviewer_denied(api):
    client, engine = api
    response = client.get("/admin/api/today")
    assert response.status_code == 200
    assert set(response.json()) == {"generated_at", "tiles", "needs_a_person", "data_this_month", "recent_runs"}
    with Session(engine) as db:
        db.scalar(select(AdminUser)).role = "reviewer"
        db.commit()
    assert client.get("/admin/api/today").status_code == 403
    assert client.get("/admin/api/jobs").status_code == 403
