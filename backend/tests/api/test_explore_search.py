import asyncio
import json

import httpx
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user
from tests.services.explore.test_search import GOLDEN, NOW, USER, seed


def test_mount_requires_login(client):
    assert client.get("/explore/search", params={"q": "amber"}).status_code == 401


def test_golden_shape(db_session, monkeypatch):
    from app.api import explore_search
    seed(db_session)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=USER)
    monkeypatch.setattr(explore_search, "utc_now", lambda: NOW)
    try:
        # No `with`: entering the client runs the app lifespan, which syncs the admin job registry against the real engine, not db_session.
        client = TestClient(app)
        response = client.get("/explore/search?q=amber")
        assert response.status_code == 200
        assert response.json() == json.loads(GOLDEN.read_text(encoding="utf-8"))
        assert client.get("/explore/search?q=amber&limit=0").status_code == 422
        assert client.get("/explore/search?q=amber&limit=51").status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_async_search(db_session, monkeypatch):
    from app.api import explore_search
    seed(db_session)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=USER)
    monkeypatch.setattr(explore_search, "utc_now", lambda: NOW)

    async def check():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/explore/search?q=amber")
            assert response.status_code == 200
            assert response.json() == json.loads(GOLDEN.read_text(encoding="utf-8"))
    try:
        asyncio.run(check())
    finally:
        app.dependency_overrides.clear()
