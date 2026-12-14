import json

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import lists
from tests.services.explore.test_stock_funds import GOLDEN, NOW, USER, held, samples

PATH = "/explore/stocks/INE0EX000001/funds"


@pytest.fixture
def stock_client(db_session, held):
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=USER)
    app.dependency_overrides[lists.utc_now] = lambda: NOW
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_mount_requires_login(client):
    assert client.get(PATH).status_code == 401


def test_api_golden_payload(stock_client, samples):
    response = stock_client.get(PATH)
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text())


@pytest.mark.parametrize("query", ["size=24", "size=51", "page=0", "plan=bad"])
def test_invalid_paging_422(stock_client, query):
    assert stock_client.get(f"{PATH}?{query}").status_code == 422


def test_unknown_and_malformed_isin_are_empty(stock_client):
    for isin in ("bad", "INE0EX999999"):
        response = stock_client.get(f"/explore/stocks/{isin}/funds")
        assert response.status_code == 200
        assert response.json()["reason"] == "unknown_isin"


def test_scope_validation(stock_client):
    assert stock_client.get(PATH, params={"scope": "bad"}).status_code == 400
    assert stock_client.get(PATH, params={"scope": "00000000-0000-0000-0000-000000000999"}).status_code == 404
