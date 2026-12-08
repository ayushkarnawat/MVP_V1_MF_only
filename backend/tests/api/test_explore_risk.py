from inspect import iscoroutinefunction
from types import SimpleNamespace

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_risk_section import NOW, SID, UID, fund, golden


def test_mount_requires_login(client):
    assert client.get(f"/explore/funds/{SID}/risk").status_code == 401


def test_authenticated_golden_and_unknown(client, fund):
    from app.main import app
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = lambda: fund
    try:
        response = client.get(f"/explore/funds/{SID}/risk")
        assert response.status_code == 200
        assert response.json() == golden()
        assert client.get(f"/explore/funds/{UID}/risk").status_code == 404
    finally:
        app.dependency_overrides.pop(get_data_user)
        app.dependency_overrides.pop(get_now_ist)
        app.dependency_overrides[get_db] = previous


def test_sync_route(fund):
    from app.api.explore_risk import get_risk
    assert not iscoroutinefunction(get_risk)
    assert get_risk(SID, SimpleNamespace(id=UID), fund, NOW).model_dump(mode="json") == golden()
