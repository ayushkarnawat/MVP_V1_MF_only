from inspect import iscoroutinefunction
from types import SimpleNamespace
import json

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_sector_history import GOLDEN, NOW, SID, UID, fund


def test_mount_requires_login(client):
    assert client.get(f"/explore/funds/{SID}/sectors").status_code == 401


@pytest.fixture
def authenticated(client, fund):
    from app.main import app
    previous = dict(app.dependency_overrides)
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    app.dependency_overrides[get_db] = lambda: fund
    try:
        yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_authenticated_golden_and_unknown(authenticated):
    response = authenticated.get(f"/explore/funds/{SID}/sectors")
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text())
    assert authenticated.get(f"/explore/funds/{UID}/sectors").status_code == 404


@pytest.mark.parametrize("months", [0, 1, 13, 48, "invalid"])
def test_months_param_validated(authenticated, months):
    assert authenticated.get(f"/explore/funds/{SID}/sectors?months={months}").status_code == 422


@pytest.mark.parametrize("months", [12, 24, 36])
def test_months_param_accepted(authenticated, months):
    response = authenticated.get(f"/explore/funds/{SID}/sectors?months={months}")
    assert response.status_code == 200
    assert response.json()["requested_months"] == months


def test_sync_route(fund):
    from app.api.explore_sector_history import get_sector_history
    assert not iscoroutinefunction(get_sector_history)
    assert get_sector_history(SID, 12, SimpleNamespace(id=UID), fund, NOW).model_dump(mode="json") == json.loads(GOLDEN.read_text())
