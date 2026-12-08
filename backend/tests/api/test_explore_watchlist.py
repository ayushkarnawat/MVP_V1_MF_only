from types import SimpleNamespace

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_watchlist import NOW, SID, UID, OTHER, watch_db, add, payload


@pytest.mark.parametrize("method,path,body", [("get", "/explore/watchlist", None),
    ("put", f"/explore/watchlist/{SID}", {"alerts": True}),
    ("delete", f"/explore/watchlist/{SID}", None)])
def test_mount_requires_login(client, method, path, body):
    assert client.request(method, path, json=body).status_code == 401


def test_authenticated_crud_and_isolation(client, watch_db):
    from app.main import app
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    app.dependency_overrides[get_db] = lambda: watch_db
    try:
        response = client.put(f"/explore/watchlist/{SID}", json={"alerts": True})
        assert response.status_code == 200
        assert response.json()["alerts"] is True
        assert client.get("/explore/watchlist").json() == payload(watch_db)
        assert client.put(f"/explore/watchlist/{OTHER}", json={"alerts": False}).status_code == 404
        app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=OTHER)
        assert client.get("/explore/watchlist").json()["rows"] == []
        assert client.delete(f"/explore/watchlist/{SID}").status_code == 204
        app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
        assert client.delete(f"/explore/watchlist/{SID}").status_code == 204
        assert client.delete(f"/explore/watchlist/{SID}").status_code == 204
        assert client.get("/explore/watchlist").json()["rows"] == []
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_sync_routes_match_service(watch_db):
    from app.api.explore_watchlist import read_watchlist, save_watchlist, remove_watchlist, WatchlistIn
    user = SimpleNamespace(id=UID)
    assert save_watchlist(SID, WatchlistIn(alerts=True), user, watch_db, NOW).alerts
    assert read_watchlist(user, watch_db, NOW).model_dump(mode="json") == payload(watch_db)
    remove_watchlist(SID, user, watch_db)
    assert payload(watch_db)["rows"] == []


def test_event_pipeline_does_not_emit_watchlist_alert(watch_db, monkeypatch):
    import asyncio
    from app.services.events import registry
    from app.models.notifications import Notification
    from sqlalchemy import select
    add(watch_db, alerts=True)
    draft = registry.EventDraft(None, "manager_changed", str(SID), NOW.date(),
        {"fund": "Cedar Growth", "managers": "Example Manager"}, "pipeline-manager")
    monkeypatch.setattr(registry, "GENERATORS", {"manager_changed": lambda db, ctx: [draft]})
    context = registry.EventContext(UID, None, None, NOW, registry.PriorWindow(NOW.date(), NOW.date()))
    assert asyncio.run(registry._run(watch_db, context)).written == 1
    # Off until the lines are built from reference data (Opus review R1-08).
    assert watch_db.scalars(select(Notification)).all() == []
