import asyncio

import httpx
import pytest
from fastapi import FastAPI

from app.api.freshness import router
from app.api.home import get_now_ist
from app.api.portfolio_insights import router as insights_router
from app.db.session import get_db
from app.models.mfc_hit import MfcHit
from app.models.user import User
from app.services.auth.session import get_data_user
from tests.services.test_freshness_family import NOW, cover, enable_mfc, member


@pytest.fixture
def runtime(db_session):
    app = FastAPI()
    app.include_router(router)
    app.include_router(insights_router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_now_ist] = lambda: NOW
    return app


def get(app, path):
    async def request():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            return await client.get(path)
    return asyncio.run(request())


def login(app, db, row):
    user = db.get(User, row.user_id)
    app.dependency_overrides[get_data_user] = lambda: user


def test_requires_login(runtime):
    assert get(runtime, "/freshness").status_code == 401


def test_only_own_members(runtime, db_session):
    own = member(db_session)
    other = User(phone_number="9000000002", created_at=NOW)
    db_session.add(other)
    db_session.flush()
    member(db_session, "Foreign", other)
    login(runtime, db_session, own)
    response = get(runtime, "/freshness")
    assert response.status_code == 200
    assert [r["member_id"] for r in response.json()["rows"]] == [str(own.id)]


def test_flag_off_hides_fetch_route(runtime, db_session):
    own = member(db_session)
    cover(db_session, own, NOW.date(), "mfcentral")
    login(runtime, db_session, own)
    body = get(runtime, "/freshness").json()
    assert (body["as_of"], body["amber_days"], body["red_days"], body["mfc_live"]) == ("2026-11-30", 30, 35, False)
    assert body["rows"][0]["routes"] == ["upload_cas"] and body["rows"][0]["note"] is None


def test_flag_on_quota_wait(runtime, db_session):
    own = member(db_session)
    enable_mfc(db_session)
    for ref in ("one", "two"):
        db_session.add(MfcHit(member_id=own.id, user_id=own.user_id, request_ref=ref, reserved_at=NOW))
    db_session.flush()
    login(runtime, db_session, own)
    body = get(runtime, "/freshness").json()
    assert body["mfc_live"] is True
    assert (body["rows"][0]["note"], body["rows"][0]["wait_until"]) == ("wait_until", "2026-12-30")


def test_insights_freshness_field_equals_endpoint(runtime, db_session):
    own = member(db_session)
    member(db_session, "Asha")
    cover(db_session, own, NOW.date())
    login(runtime, db_session, own)
    rows = get(runtime, "/freshness").json()["rows"]
    aggregate = get(runtime, "/household/aggregate/portfolio-insights")
    assert aggregate.status_code == 200
    assert aggregate.json()["freshness"] == rows
    scoped = get(runtime, f"/household-members/{own.id}/portfolio-insights")
    assert scoped.status_code == 200
    assert scoped.json()["freshness"] == [r for r in rows if r["member_id"] == str(own.id)]
