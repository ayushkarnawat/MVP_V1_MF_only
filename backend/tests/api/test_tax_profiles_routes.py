from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from app.api.tax_profiles import router
from app.db.session import get_db
from app.services.auth.session import get_data_user
from tests.services.tax.test_profiles import family, seeded  # noqa: F401


@pytest.fixture
def api(seeded, family):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: seeded
    app.dependency_overrides[get_data_user] = lambda: family[0]
    with TestClient(app) as client:
        yield client


def test_family_list_and_save(api, family):
    result = api.get('/tax-profiles')
    assert result.status_code == 200
    body = result.json()
    assert [m['name'] for m in body['members']] == ['Rahul Sharma', 'Priya Sharma', 'Asha Sharma']
    assert body['choices']['slabs']['old'] == ['0', '0.05', '0.20', '0.30']
    assert body['choices']['bands'][-1] == ['above_5cr', '0.25', '0.37']
    assert body['rules_version'] == 'v2026.1'
    path = f'/household-members/{family[1][0].id}/tax-profile'
    saved = api.put(path, json={'regime': 'new', 'slab_rate': '0.30'}).json()
    assert saved['slab_rate'] == '0.30'
    assert saved['member_id'] == str(family[1][0].id)
    assert api.get('/tax-profiles').json()['members'][0]['slab_rate'] == '0.30'


def test_slab_fits_regime(api, family):
    response = api.put(f'/household-members/{family[1][0].id}/tax-profile',
                       json={'regime': 'old', 'slab_rate': '0.10'})
    assert (response.status_code, response.json()) == (422, {'detail': 'slab_not_in_regime'})


def test_foreign_member_is_404(api, family):
    response = api.put(f'/household-members/{family[3].id}/tax-profile', json={'regime': 'new'})
    assert response.status_code == 404


@pytest.mark.parametrize('body', [{'slab_rate': 0.3}, {'slab_rate': 'NaN'}, {'income_band': 'invalid'}, {'extra': 1}])
def test_invalid_request_is_422(api, family, body):
    assert api.put(f'/household-members/{family[1][0].id}/tax-profile', json=body).status_code == 422


def test_routes_require_data_user(seeded):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: seeded
    with TestClient(app) as client:
        assert client.get('/tax-profiles').status_code == 401


def test_real_application_mounts_tax_routes():
    from app.main import app
    client = TestClient(app)
    assert client.get('/tax-profiles').status_code == 401
    assert client.get('/admin/api/tax-rules?tax_year=2026-27').status_code == 401
    assert client.get('/admin/api/reference/tax_class_overrides').status_code == 401
