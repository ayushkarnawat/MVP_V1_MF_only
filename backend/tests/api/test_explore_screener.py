import json
from types import SimpleNamespace

import pytest

from app.db.session import get_db
from app.main import app
from app.services.auth.session import get_data_user
from app.services.explore import lists
from tests.services.explore.test_screener import GOLDEN, NOW, USER, samples  # noqa: F401


def test_mount_requires_login(client):
    assert client.get("/explore/funds").status_code == 401


@pytest.fixture
def authenticated(db_session):
    overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=USER)
    app.dependency_overrides[lists.utc_now] = lambda: NOW
    yield
    app.dependency_overrides.clear()
    app.dependency_overrides.update(overrides)


def test_api_golden_payload(client, authenticated, samples):
    response = client.get("/explore/funds?category=flexi_cap&cost_max=1.0")
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text(encoding="utf-8"))


@pytest.mark.parametrize("query", ["size=24", "size=51", "page=0", "page=10001", "dir=bad", "plan=bad", "risk=extreme", "history_min=0", "history_min=1.5", "cost_max=nan", "cost_max=-1", "ret3y_min=1e999", "sort=name%20DESC"])
def test_invalid_parameters(client, authenticated, query):
    assert client.get("/explore/funds?" + query).status_code == 422


def test_size_min_is_crore(client, authenticated, samples):
    response = client.get("/explore/funds?size_min=3")
    assert response.status_code == 200
    assert [row["scheme_id"] for row in response.json()["rows"]] == [str(samples[n].scheme_id) for n in (2, 1)]
