import json

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user
from tests.services.explore.test_scenarios import F, GOLDEN, samples

PATH = f"/explore/funds/{F}/scenarios"


@pytest.fixture
def scenario_client(db_session):
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=F)
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_mount_requires_login(client):
    assert client.get(PATH).status_code == 401


def test_api_golden_payload(scenario_client, samples):
    response = scenario_client.get(PATH)
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text())


def test_unknown_scheme_404(scenario_client):
    assert scenario_client.get(PATH).status_code == 404
