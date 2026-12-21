from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.api.admin import deps
from app.db.session import get_db
from app.main import app
from app.models.admin import AdminSession, AdminUser
from app.services.admin import session
from tests.services.admin.test_scorer_v2_admin import MONTH, NOW, SID, db, record


@pytest.fixture
def api(db, monkeypatch):
    monkeypatch.setattr(settings, "admin_origin", "https://admin.unifolio.in")
    monkeypatch.setattr(settings, "admin_ip_allowlist", "")
    AdminSession.__table__.create(db.get_bind(), checkfirst=True)
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW if tz is not None else NOW.replace(tzinfo=None)
    monkeypatch.setattr(deps, "datetime", Clock)
    tokens = {}
    for role in ("owner", "ops", "support", "reviewer"):
        actor = AdminUser(name=f"Example {role}", email=f"{role}.routes@example.test", role=role, status="active")
        db.add(actor)
        now = datetime(2026, 12, 9, 10, tzinfo=timezone.utc)
        pending, _ = session.start_pending(db, actor, ip=None, user_agent=None, now=now)
        tokens[role] = session.promote(db, pending, "active", now=now)
    db.commit()
    app.dependency_overrides[get_db] = lambda: db
    client = TestClient(app, base_url="https://admin.unifolio.in",
                        headers={"Origin": "https://admin.unifolio.in"})
    try:
        yield client, tokens
    finally:
        client.close()
        app.dependency_overrides.pop(get_db, None)


def login(client, tokens, role):
    client.cookies.clear()
    client.cookies.set(session.ADMIN_COOKIE, tokens[role])


def test_routes_list_publish_keep(api, db):
    client, tokens = api
    login(client, tokens, "owner")
    response = client.get("/admin/api/scorer-v2/held?on=2026-12-09")
    assert response.status_code == 200
    assert response.json() == {"as_of": "2026-11-30", "rows": [{"scheme_id": str(SID),
        "fund_name": "Example Fund 1", "plan": "Regular", "old_score": "70.0", "old_band": "Good",
        "new_score": "45.0", "new_band": "Below Average", "move": "−25.0", "held_reason": None,
        "why": "Review needed", "incomplete_reason": None}]}
    body = {"as_of": "2026-11-30", "scheme_ids": [str(SID)], "reason": "Reviewed"}
    assert client.post("/admin/api/scorer-v2/publish", json=body).json() == {"changed": 1}
    record(db, as_of=MONTH.replace(month=12, day=31))
    db.commit()
    body["as_of"] = "2026-12-31"
    assert client.post("/admin/api/scorer-v2/keep", json=body).json() == {"changed": 1}
    assert client.get("/admin/api/scorer-v2/held?on=2026-12-31").json() == {"as_of": None, "rows": []}


@pytest.mark.parametrize("role", ["ops", "support", "reviewer"])
def test_actions_require_owner_role(api, role):
    client, tokens = api
    login(client, tokens, role)
    assert client.get("/admin/api/scorer-v2/held").status_code == 403
    for action in ("publish", "keep"):
        assert client.post(f"/admin/api/scorer-v2/{action}", json={
            "as_of": "2026-11-30", "reason": "Reviewed"}).status_code == 403


@pytest.mark.parametrize("reason", ["", "   "])
def test_actions_require_reason(api, reason):
    client, tokens = api
    login(client, tokens, "owner")
    for action in ("publish", "keep"):
        assert client.post(f"/admin/api/scorer-v2/{action}", json={
            "as_of": "2026-11-30", "reason": reason}).status_code == 422


def test_routes_mounted_without_login(api):
    client, _ = api
    assert client.get("/admin/api/scorer-v2/held").status_code == 401
    for action in ("publish", "keep"):
        assert client.post(f"/admin/api/scorer-v2/{action}", json={
            "as_of": "2026-11-30", "reason": "Reviewed"}).status_code == 401
