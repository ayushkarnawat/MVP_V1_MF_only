from types import SimpleNamespace
from uuid import uuid4

from app.services.auth.session import get_data_user


def test_data_source_status_not_loaded_for_empty_pin_directory(client):
    client.app.dependency_overrides[get_data_user] = lambda: SimpleNamespace(id=uuid4())
    try:
        response = client.get('/assets/data-sources')
    finally:
        client.app.dependency_overrides.pop(get_data_user, None)
    assert response.status_code == 200
    rows = {row['key']: row for row in response.json()}
    assert rows['india_post']['status'] == 'not_loaded'
    assert rows['nhb']['status'] == 'not_loaded'
    assert rows['delhi']['status'] == 'not_loaded'
