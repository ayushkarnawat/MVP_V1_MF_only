import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api.home import get_now_ist
from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user
from tests.services.explore.test_scheme_details import GOLDEN, NOW, ID, sample, tax_seed

PATH = f'/explore/funds/{ID}/scheme-details'


@pytest.fixture
def details_client(db_session):
    previous = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: User(id=uuid4())
    app.dependency_overrides[get_now_ist] = lambda: NOW
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous)


def test_mount_requires_login(client):
    assert client.get(f'/explore/funds/{uuid4()}/scheme-details').status_code == 401


def test_api_golden_payload(details_client, sample):
    response = details_client.get(PATH)
    assert response.status_code == 200
    assert response.json() == json.loads(GOLDEN.read_text())


def test_unknown_scheme_404(details_client):
    response = details_client.get(f'/explore/funds/{uuid4()}/scheme-details')
    assert response.status_code == 404
    assert response.json() == {'detail': 'Scheme not found.'}


def test_malformed_id_422(details_client):
    assert details_client.get('/explore/funds/bad/scheme-details').status_code == 422


def test_unavailable_sections_over_the_wire(details_client, db_session, sample):
    from app.models.tax import TaxRuleRow
    db_session.delete(sample[1])
    db_session.query(TaxRuleRow).delete()
    db_session.flush()
    response = details_client.get(PATH)
    assert response.status_code == 200
    assert response.json()['facts'] == {'status': 'unavailable', 'reason': 'no_source'}
    assert response.json()['tax'] == {'status': 'unavailable', 'reason': 'no_tax_rule'}
    assert response.json()['identity']['name'] == sample[0].name
