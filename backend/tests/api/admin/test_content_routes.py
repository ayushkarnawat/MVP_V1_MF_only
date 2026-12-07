from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.admin.content import router as content_router
from app.api.admin.origin import AdminOriginMiddleware
from app.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.models.admin import AdminAuditLog, AdminUser
from app.models.admin_modules import ContentVersion
from app.services.admin import content, session
from app.services.settings import clear_settings_cache


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def api(monkeypatch, engine):
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    monkeypatch.setattr(settings, "environment", "staging")
    clear_settings_cache()
    with Session(engine) as db:
        owner = AdminUser(email="invented.owner@example.test", name="Invented Owner", role="owner", status="active")
        db.add(owner)
        now = datetime.now(timezone.utc) - timedelta(minutes=5)
        row, token = session.start_pending(db, owner, ip="192.0.2.7", user_agent="Test", now=now)
        token = session.promote(db, row, "active", now=now)
        db.commit()
    app = FastAPI()
    app.add_middleware(AdminOriginMiddleware)
    app.include_router(content_router)

    def database():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = database
    with TestClient(app, base_url="https://admin.unifolio.in", headers={"Origin": "https://admin.unifolio.in"}) as client:
        client.cookies.set(session.ADMIN_COOKIE, token)
        yield client
    clear_settings_cache()


def _seed(engine):
    with Session(engine) as db:
        assert content.seed_consents_at_startup(db)
        db.commit()


def test_startup_seed_creates_vault_drafts_once_as_system(engine):
    with Session(engine) as db:
        assert content.seed_consents_at_startup(db) == []  # no owner yet: nothing to attribute the drafts to
        owner = AdminUser(email="o@example.test", name="Owner", role="owner", status="active")
        db.add(owner)
        db.commit()
    _seed(engine)
    with Session(engine) as db:
        assert content.seed_consents_at_startup(db) == []
        db.commit()
        rows = db.scalars(select(ContentVersion).order_by(ContentVersion.key)).all()
        assert [(r.key, r.version, r.status) for r in rows] == [("vault_forwarding", 1, "draft"), ("vault_storing", 1, "draft")]
        assert all(r.needs_legal_ok and r.approved_by is None and r.published_at is None for r in rows)
        forwarding = rows[0].body["text"]
        assert "If we cannot tell whose a document is, we hold it for up to 24 hours" in forwarding
        assert rows[1].body["text"] == content.VAULT_CONSENT_TEXT["vault_storing"]
        assert not db.scalars(select(ContentVersion).where(ContentVersion.key == "mfcentral_fetch")).all()
        audits = db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "content.draft")).all()
        assert len(audits) == 2 and all(a.actor_id is None and a.actor_label == "system" for a in audits)


def test_startup_seed_never_redrafts_an_existing_row(engine):
    with Session(engine) as db:
        owner = AdminUser(email="o@example.test", name="Owner", role="owner", status="active")
        db.add(owner)
        db.flush()
        row = content.draft(db, owner, kind="consent", key="vault_storing", body={"text": "Owner's own text"},
                            effective_from=datetime(2026, 12, 3).date(), reason="Custom")
        content.approve(db, owner, row.id, reason="ok")
        db.commit()
    _seed(engine)
    with Session(engine) as db:
        rows = db.scalars(select(ContentVersion).where(ContentVersion.key == "vault_storing")).all()
        assert len(rows) == 1 and rows[0].status == "approved" and rows[0].body == {"text": "Owner's own text"}


def test_initialize_admin_registry_seeds_consents(monkeypatch, engine):
    import app.main as main
    with Session(engine) as db:
        db.add(AdminUser(email="o@example.test", name="Owner", role="owner", status="active"))
        db.commit()
    monkeypatch.setattr(main, "SessionLocal", sessionmaker(bind=engine, autoflush=False))
    main._initialize_admin_registry()
    main._initialize_admin_registry()
    with Session(engine) as db:
        keys = sorted(r.key for r in db.scalars(select(ContentVersion)).all())
    # Explore seeds its own consent and explainer rows (explore_*); this test is about the Vault consents.
    assert [k for k in keys if not k.startswith("explore_")] == ["vault_forwarding", "vault_storing"]


def test_list_returns_readable_labels_and_filters_by_kind(api, engine):
    _seed(engine)
    rows = api.get("/admin/api/content?kind=consent").json()
    assert {r["label"] for r in rows} == {"Vault: storing documents", "Vault: forwarding statements by email"}
    assert all(r["version_label"] == "v1 draft" and r["effective_label"] == "Needs legal OK"
               and r["accepted_label"] == "—" for r in rows)
    assert api.get("/admin/api/content?kind=tutorial").json() == []
    assert len(api.get("/admin/api/content").json()) == 2


def test_approve_and_publish_return_the_updated_row(api, engine):
    _seed(engine)
    row = next(r for r in api.get("/admin/api/content?kind=consent").json() if r["key"] == "vault_storing")
    approved = api.post(f"/admin/api/content/{row['id']}/approve", json={"reason": "Legal OK"})
    assert approved.status_code == 200 and approved.json()["status"] == "approved"
    assert approved.json()["effective_label"] != "Needs legal OK"
    published = api.post(f"/admin/api/content/{row['id']}/publish", json={"reason": "Release"})
    assert published.status_code == 200
    body = published.json()
    assert body["status"] == "published" and body["published_at"] and body["version_label"] == "v1"
    assert body["accepted_label"] == "0"
    again = api.post(f"/admin/api/content/{row['id']}/publish", json={"reason": "Release"})
    assert again.status_code == 422 and again.json()["detail"] == "Content is not publishable"


def test_seed_route_still_works(api, engine):
    response = api.post("/admin/api/content/seed")
    assert response.status_code == 200
    assert sorted(response.json()["created"]) == ["vault_forwarding:v1", "vault_storing:v1"]
    assert api.post("/admin/api/content/seed").json() == {"created": []}


def test_startup_seeds_for_an_invited_first_owner(engine):
    # The owner created by admin_bootstrap is "invited" until the first sign-in, and the drafts must already be
    # there when they sign in to publish the Vault consent.
    from app.services.admin.content import seed_consents_at_startup
    with Session(engine) as db:
        db.add(AdminUser(email="o@example.test", name="Owner", role="owner", status="invited"))
        db.commit()
        created = seed_consents_at_startup(db)
        db.commit()
        assert sorted(r.key for r in created) == ["vault_forwarding", "vault_storing"]
