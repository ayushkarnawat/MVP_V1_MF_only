from types import SimpleNamespace
from uuid import uuid4

from app.services.assets import flag_gate
from app.services.auth.session import get_data_user


def test_consent_routes_404_when_flag_off(client, monkeypatch):
    client.app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=uuid4())
    monkeypatch.setattr(flag_gate, 'flag_enabled', lambda *args, **kwargs: False)
    for method in (client.get, client.post, client.delete):
        response = method('/assets/consent')
        assert response.status_code == 404
        assert response.json() == {'detail': {'code': 'not_found'}}


def test_data_source_status_not_loaded_for_empty_pin_directory(client):
    client.app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=uuid4())
    response = client.get('/assets/data-sources')
    assert response.status_code == 200
    rows = {row['key']: row for row in response.json()}
    assert rows['india_post']['status'] == 'not_loaded'
    assert rows['nhb']['status'] == 'not_loaded'
    assert rows['delhi']['status'] == 'not_loaded'
