import json
from inspect import iscoroutinefunction
from types import SimpleNamespace

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_rolling_stats import GOLDEN, NOW, SID, UID, fund, payload


def test_mount_requires_login(client):
    assert client.get(f"/explore/funds/{SID}/rolling-stats").status_code == 401


def test_authenticated_golden_and_unknown(client, fund):
    from app.main import app
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = lambda: fund
    try:
        response = client.get(f"/explore/funds/{SID}/rolling-stats")
        assert response.status_code == 200
        assert response.json() == json.loads(GOLDEN.read_text())
        assert client.get(f"/explore/funds/{UID}/rolling-stats").status_code == 404
        assert client.get(f"/explore/funds/{SID}/rolling-stats?window=12").json() == payload(fund, 12)
    finally:
        app.dependency_overrides.pop(get_data_user)
        app.dependency_overrides.pop(get_now_ist)
        app.dependency_overrides[get_db] = previous


def test_window_validated(client, fund):
    from app.main import app
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    try:
        assert client.get(f"/explore/funds/{SID}/rolling-stats?window=7").status_code == 422
    finally:
        app.dependency_overrides.pop(get_data_user)


def test_sync_route(fund):
    from app.api.explore_rolling_stats import get_rolling_stats
    assert not iscoroutinefunction(get_rolling_stats)
    assert get_rolling_stats(SID, SimpleNamespace(id=UID), fund, NOW).model_dump(mode="json") == payload(fund)
