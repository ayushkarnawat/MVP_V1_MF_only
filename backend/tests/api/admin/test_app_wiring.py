import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminSigninSource, AdminAuditLog, AdminSession, AdminUser, JobExecution, JobRegistry
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.auth import AuthRequestGuard


def test_admin_routers_lifespan_registry_and_customer_only_cors(monkeypatch):
    monkeypatch.setattr(settings, "environment", "development")
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine, tables=[AdminSigninSource.__table__, AdminUser.__table__, AdminSession.__table__, AdminAuditLog.__table__,
                                            AppSetting.__table__, FeatureFlag.__table__, AuthRequestGuard.__table__,
                                            JobRegistry.__table__, JobExecution.__table__])
    factory = sessionmaker(bind=engine)
    monkeypatch.setattr(main, "SessionLocal", factory)
    def database():
        with factory() as db:
            yield db
    previous = main.app.dependency_overrides.get(get_db)
    main.app.dependency_overrides[get_db] = database
    try:
        with TestClient(main.app, base_url="https://admin.unifolio.in") as client:
            for path in ("today", "jobs", "admins", "audit", "me", "audit/verify"):
                response = client.get("/admin/api/" + path, headers={"Origin": "http://localhost:5173"})
                assert response.status_code == 401
                assert "access-control-allow-origin" not in response.headers
            assert client.get("/health", headers={"Origin": "http://localhost:5173"}).headers["access-control-allow-origin"] == "http://localhost:5173"
            assert client.get("/admin/api/jobs", headers={"Host": "customer.example.test"}).status_code == 404
            assert client.post("/admin/api/auth/email/request", json={"email": "unknown@example.test"}, headers={"Origin": "https://admin.unifolio.in"}).status_code == 202
            assert client.post("/admin/api/sign-out", headers={"Origin": "https://admin.unifolio.in"}).status_code == 401
            with factory() as db:
                assert db.get(JobRegistry, "watch-missed-runs") is not None
                assert db.get(JobRegistry, "admin-audit-verify-daily") is not None
    finally:
        if previous is None:
            main.app.dependency_overrides.pop(get_db, None)
        else:
            main.app.dependency_overrides[get_db] = previous
        engine.dispose()


def test_lifespan_refuses_bad_admin_origin(monkeypatch):
    monkeypatch.setattr(settings, "environment", "staging")
    monkeypatch.setattr(settings, "admin_origin", "http://admin.example.test")
    monkeypatch.setattr(main, "_assert_export_pass_secret_configured", lambda: None)
    monkeypatch.setattr(main, "_assert_export_api_origin_configured", lambda: None)
    with pytest.raises(RuntimeError, match="ADMIN_ORIGIN"):
        with TestClient(main.app):
            pass
