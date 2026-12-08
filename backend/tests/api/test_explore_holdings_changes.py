import json
from inspect import iscoroutinefunction
from types import SimpleNamespace
from uuid import UUID

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_holdings_changes import GOLDENS, NOW, SID, fund


@pytest.mark.parametrize("route", ["months", "holdings-changes"])
def test_mount_requires_login(client, route):
    assert client.get(f"/explore/funds/{SID}/{route}").status_code == 401


@pytest.mark.parametrize("route,golden", [("months", "holdings_months"), ("holdings-changes", "holdings_changes")])
def test_authenticated_golden_and_unknown(client, fund, route, golden):
    from app.main import app
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UUID(int=1))
    app.dependency_overrides[get_now_ist] = lambda: NOW
    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = lambda: fund
    try:
        response = client.get(f"/explore/funds/{SID}/{route}")
        assert response.status_code == 200
        assert response.json() == json.loads((GOLDENS / f"{golden}.json").read_text())
        assert client.get(f"/explore/funds/{UUID(int=2)}/{route}").status_code == 404
    finally:
        app.dependency_overrides.pop(get_data_user)
        app.dependency_overrides.pop(get_now_ist)
        app.dependency_overrides[get_db] = previous


def test_sync_route():
    from app.api.explore_holdings_changes import get_holdings_changes, get_holdings_months
    assert not iscoroutinefunction(get_holdings_changes)
    assert not iscoroutinefunction(get_holdings_months)
