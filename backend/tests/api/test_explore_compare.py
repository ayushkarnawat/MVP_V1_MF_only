import json
from types import SimpleNamespace
from uuid import UUID

import pytest

from app.api.home import get_now_ist
from app.db.session import get_db
from app.main import app
from app.services.auth.session import get_data_user
from tests.services.explore.test_compare import GOLDEN, NOW, USER, no_portfolio, samples  # noqa: F401


def test_mount_requires_login(client):
    assert client.get(f"/explore/compare?ids={UUID(int=1)}").status_code == 401


@pytest.fixture
def authenticated(db_session):
    overrides = dict(app.dependency_overrides)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=USER)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    yield
    app.dependency_overrides.clear()
    app.dependency_overrides.update(overrides)


def test_api_golden_payload(client, authenticated, samples, monkeypatch):
    no_portfolio(monkeypatch)
    response = client.get("/explore/compare?ids=" + ",".join(str(UUID(int=i)) for i in (1, 2, 3)))
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text(encoding="utf-8"))


def test_four_ids_rejected(client, authenticated):
    response = client.get("/explore/compare?ids=" + ",".join(str(UUID(int=i)) for i in (1, 2, 3, 4)))
    assert response.status_code == 422
    assert response.json()["detail"] == {"code": "too_many", "max": 3, "message": "Compare takes up to 3 funds."}


@pytest.mark.parametrize("query,code,status", [("", "no_ids", 422), ("?ids=", "no_ids", 422), ("?ids=bad", "invalid_id", 422), (f"?ids={UUID(int=999)}", "scheme_not_found", 404)])
def test_empty_and_invalid_ids_422(client, authenticated, query, code, status):
    response = client.get("/explore/compare" + query)
    assert response.status_code == status and response.json()["detail"] == {"code": code}


def test_duplicate_id_collapsed(client, authenticated, samples):
    response = client.get("/explore/compare?ids=" + ",".join(str(UUID(int=i)) for i in (1, 2, 1, 4)))
    assert response.status_code == 200
    assert [r["scheme_id"] for r in response.json()["rows"]] == [str(UUID(int=i)) for i in (1, 2, 4)]
