from inspect import iscoroutinefunction
from types import SimpleNamespace

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_overview import NOW, SID, UID, fund, payload


def test_mount_requires_login(client):
    assert client.get(f"/explore/funds/{SID}/overview").status_code == 401


def test_authenticated_golden_and_unknown(client, fund):
    from app.main import app
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = lambda: fund
    try:
        response = client.get(f"/explore/funds/{SID}/overview")
        assert response.status_code == 200
        assert response.json() == payload(fund)
        assert client.get(f"/explore/funds/{UID}/overview").status_code == 404
    finally:
        app.dependency_overrides.pop(get_data_user)
        app.dependency_overrides.pop(get_now_ist)
        app.dependency_overrides[get_db] = previous


def test_sync_route(fund):
    from app.api.explore_overview import get_overview
    assert not iscoroutinefunction(get_overview)
    result = get_overview(SID, SimpleNamespace(id=UID), fund, NOW)
    assert result.model_dump(mode="json") == payload(fund)
