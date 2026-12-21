import json
from inspect import iscoroutinefunction
from types import SimpleNamespace
import pytest
from app.api.home import get_now_ist
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.explore.test_growth import SID, UID, NOW, fund, GOLDEN as GROWTH
from tests.services.explore.test_returns_table import peers, GOLDEN as RETURNS

@pytest.mark.parametrize("path", ["growth", "returns"])
def test_login_required(client, path):
    assert client.get(f"/explore/funds/{SID}/{path}").status_code == 401

def test_golden_routes_and_validation(client, peers):
    from app.main import app
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=UID)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    previous = app.dependency_overrides[get_db]
    app.dependency_overrides[get_db] = lambda: peers
    try:
        for path, golden in [("growth", GROWTH), ("returns", RETURNS)]:
            response = client.get(f"/explore/funds/{SID}/{path}")
            assert response.status_code == 200 and response.json() == json.loads(golden.read_text())
            assert client.get(f"/explore/funds/{UID}/{path}").status_code == 404
        assert client.get(f"/explore/funds/{SID}/growth?period=2Y").status_code == 422
    finally:
        app.dependency_overrides.pop(get_data_user)
        app.dependency_overrides.pop(get_now_ist)
        app.dependency_overrides[get_db] = previous

def test_sync_route_and_period_validation(fund):
    from fastapi.dependencies.utils import get_dependant
    from app.api.explore_growth import get_fund_growth, get_fund_returns
    assert not iscoroutinefunction(get_fund_growth) and not iscoroutinefunction(get_fund_returns)
    assert get_fund_growth(SID, SimpleNamespace(id=UID), fund, NOW).period == "1Y"
    assert get_fund_returns(SID, SimpleNamespace(id=UID), fund, NOW).status == "ready"
    field = next(f for f in get_dependant(path="/funds/{scheme_id}/growth", call=get_fund_growth).query_params if f.name == "period")
    for period in ("1M", "3M", "6M", "1Y", "3Y", "5Y", "10Y", "max"):
        assert not field.validate(period, {}, loc=("query", "period"))[1]
    assert field.validate("2Y", {}, loc=("query", "period"))[1]
