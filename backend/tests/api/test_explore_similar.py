import inspect
import json
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.explore import lists
from tests.services.explore.test_similar import GOLDEN, NOW, USER, held, samples, settings  # noqa: F401

PATH = f"/explore/funds/{UUID(int=1)}/similar"


@pytest.fixture
def similar_client(db_session, held):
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


def test_api_golden_payload(similar_client, samples):
    response = similar_client.get(PATH)
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text())


def test_unknown_scheme_404(similar_client):
    response = similar_client.get(f"/explore/funds/{UUID(int=999)}/similar")
    assert response.status_code == 404
    assert response.json() == {"detail": {"code": "scheme_not_found"}}


def test_malformed_id_422(similar_client):
    assert similar_client.get("/explore/funds/bad/similar").status_code == 422


def test_scope_validation(similar_client, samples):
    assert similar_client.get(PATH, params={"scope": "bad"}).status_code == 400
    assert similar_client.get(PATH, params={"scope": str(UUID(int=999))}).status_code == 404


def test_sync_route():
    from app.api.explore_similar import similar_funds
    assert not inspect.iscoroutinefunction(similar_funds)
