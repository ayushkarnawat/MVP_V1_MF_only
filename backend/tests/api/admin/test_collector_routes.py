import pytest

from app.models.pipelines import PipelineIntake
from app.schemas.pipelines import DueList, Intake, UploadResult
from app.services.admin.session import ADMIN_COOKIE
from tests.api.admin.test_pipeline_routes import api, BODY, BASE, COLLECTOR, DATA

ADDRESSES = [('GET', '/due'), ('POST', '/intakes'), ('GET', '/intakes/1'),
             ('POST', '/intakes/1/files'), ('DELETE', '/intakes/1/files/' + 'a' * 64),
             ('POST', '/intakes/1/cancel')]
ADDRESSES += [('POST', '/intakes/1/check'), ('POST', '/intakes/1/save')]


def test_collector_upload_records_device_and_forces_extension_source(api):
    api.client.cookies.clear()
    api.client.headers['Authorization'] = f'Collector {api.key}'
    assert DueList.model_validate(api.client.get(COLLECTOR + '/due?period=2026-11-30').json())
    response = api.client.post(COLLECTOR + '/intakes', json=BODY)
    assert response.status_code == 201
    intake = Intake.model_validate(response.json())
    assert intake.source == 'extension'
    path = COLLECTOR + f'/intakes/{intake.id}'
    assert api.client.post(COLLECTOR + '/intakes', json=BODY).status_code == 200
    response = api.client.post(path + '/files', files={'file': ('invented.xls', DATA)},
                               data={'page_url': 'https://example.test/disclosures'})
    upload = UploadResult.model_validate(response.json())
    assert upload.file.device_id == api.device.id
    assert api.db.get(PipelineIntake, intake.id).files[0]['device_id'] == str(api.device.id)
    assert Intake.model_validate(api.client.get(path).json()).id == intake.id
    assert Intake.model_validate(api.client.delete(path + '/files/' + upload.file.sha256).json()).files == []
    assert Intake.model_validate(api.client.post(path + '/cancel').json()).status == 'cancelled'


@pytest.mark.parametrize('method,path', ADDRESSES)
def test_collector_addresses_refuse_admin_cookie_without_key(api, method, path):
    assert ADMIN_COOKIE in api.client.cookies
    response = api.client.request(method, COLLECTOR + path, json=BODY)
    assert (response.status_code, response.json()) == (401, {'detail': 'collector_key_invalid'})


@pytest.mark.parametrize('method,path', ADDRESSES)
def test_collector_addresses_refuse_a_key_after_permission_is_lost(api, method, path):
    api.admin.role = 'reviewer'
    api.db.commit()
    response = api.client.request(method, COLLECTOR + path,
        headers={'Authorization': f'Collector {api.key}'}, json=BODY)
    assert (response.status_code, response.json()) == (401, {'detail': 'collector_key_invalid'})


def test_no_collector_history_devices_or_remove_address(api):
    paths = api.app.openapi()['paths']
    assert 'get' not in paths[COLLECTOR + '/intakes']
    assert not any(path.startswith(COLLECTOR + '/collectors') or
                   path.startswith(COLLECTOR + '/') and path.endswith('/remove') for path in paths)
    api.client.headers['Authorization'] = f'Collector {api.key}'
    assert api.client.post(COLLECTOR + '/intakes/1/remove', json={'reason': 'Invented reason'}).status_code == 404
