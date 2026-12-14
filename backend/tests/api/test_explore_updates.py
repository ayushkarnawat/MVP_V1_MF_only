import json
from inspect import iscoroutinefunction
from types import SimpleNamespace
from uuid import UUID

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_fund_updates import GOLDEN, NOW, SID, fund


def test_mount_requires_login(client):
    assert client.get(f"/explore/funds/{SID}/updates").status_code == 401


def test_authenticated_golden_and_unknown(client, fund):
    from app.main import app
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UUID(int=1))
    app.dependency_overrides[get_now_ist] = lambda: NOW
    app.dependency_overrides[get_db] = lambda: fund
    try:
        response = client.get(f"/explore/funds/{SID}/updates")
        assert response.status_code == 200
        assert response.json() == json.loads(GOLDEN.read_text())
        response = client.get(f"/explore/funds/{UUID(int=999)}/updates")
        assert response.status_code == 404 and response.json()["detail"] == "Scheme not found."
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_invalid_kind_is_validation_error(client, fund):
    from app.main import app
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UUID(int=1))
    app.dependency_overrides[get_now_ist] = lambda: NOW
    app.dependency_overrides[get_db] = lambda: fund
    try:
        assert client.get(f"/explore/funds/{SID}/updates?kind=cost").status_code == 422
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_sync_route(fund):
    from app.api.explore_updates import get_updates
    assert not iscoroutinefunction(get_updates)
    assert get_updates(SID, None, SimpleNamespace(id=UUID(int=1)), fund, NOW).model_dump(mode="json") == json.loads(GOLDEN.read_text())
