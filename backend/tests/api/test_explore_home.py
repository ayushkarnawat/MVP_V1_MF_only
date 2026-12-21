from inspect import iscoroutinefunction
from types import SimpleNamespace
from uuid import UUID

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_home import NOW, golden, market


def test_mount_requires_login(client):
    assert client.get("/explore/home").status_code == 401


def test_authenticated_home_golden(client, market):
    from app.main import app
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UUID(int=99))
    app.dependency_overrides[get_now_ist] = lambda: NOW
    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = lambda: market
    try:
        response = client.get("/explore/home")
        assert response.status_code == 200
        assert response.json() == golden()
    finally:
        app.dependency_overrides.pop(get_data_user)
        app.dependency_overrides.pop(get_now_ist)
        app.dependency_overrides[get_db] = previous


def test_sync_home_route(market):
    from app.api.explore_home import get_home
    assert not iscoroutinefunction(get_home)
    assert get_home(SimpleNamespace(id=UUID(int=99)), market, NOW).model_dump(mode="json") == golden()
