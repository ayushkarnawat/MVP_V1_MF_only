import asyncio
from datetime import date
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import reports, what_if
from app.db.session import get_db
from app.services.auth.session import get_data_user
from app.services.export import jobs
from app.services.reports import registry, runner, what_if_doc
from app.services.reports.document import TableBlock
from app.services.vault.documents import list_documents
from tests.services.reports.test_runner import report_rig
from tests.services.export.test_browser_pool import Clock, FakeSlotBackend
from tests.services.tax.test_whatif import replacements, request
from tests.services.tax.test_whatif_lots import whatif_book
from tests.services.vault.test_vault_documents import family


@pytest.fixture
def api(whatif_book, report_rig, monkeypatch):
    b = whatif_book
    monkeypatch.setattr(registry, '_KINDS', registry._KINDS.copy())
    monkeypatch.setattr(what_if_doc, 'today_ist', lambda: date(2026, 11, 25))
    backend = FakeSlotBackend(Clock())
    monkeypatch.setattr(reports, 'FlockSlotBackend', lambda: backend)
    async def later(*args):
        pass
    monkeypatch.setattr(reports, 'run_document', later)
    app = FastAPI()
    app.include_router(what_if.router)
    app.dependency_overrides[get_db] = lambda: b.db
    app.dependency_overrides[get_data_user] = lambda: b.user
    with TestClient(app) as client:
        yield client


def body(b, **updates):
    return {'request': replacements(b, **updates).model_dump(mode='json'), 'title': 'My comparison'}


def test_whatif_report_preserves_missing_surcharge_notice(whatif_book):
    b = whatif_book
    document = what_if_doc.build_what_if_document(b.db, b.user, body(b), lambda *args: None)
    assert 'Surcharge is not included.' in document.model_dump_json()


def test_what_if_report_saved_for_member(api, whatif_book, report_rig):
    b = whatif_book
    payload = body(b)
    response = api.post('/what-if/report', json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result['status'] == 'preparing' and UUID(result['job_id'])
    asyncio.run(runner.run_document(result['job_id'], b.user.id, 'what_if', payload))
    docs = list_documents(b.db, user_id=b.user.id, member_id=b.member.id, kind='report')
    assert len(docs) == 1
    assert (docs[0].report_kind, docs[0].title, docs[0].member_id) == ('what_if', 'My comparison', b.member.id)
    assert docs[0].report_params['request']['member_id'] == str(b.member.id)
    assert docs[0].report_params['request']['sells'][0]['value'] == '1000000'
    state = jobs.read_job(result['job_id'])
    assert (state['status'], state['pages']) == ('ready', 3)
    assert state['saved_document_id'] == str(docs[0].id)
    assert jobs.open_pdf_once(result['job_id']) == report_rig[2]


@pytest.mark.parametrize('missing', [True, False])
def test_family_scope_422(api, whatif_book, missing):
    payload = body(whatif_book, member_id=None)
    if missing:
        payload['request'].pop('member_id')
    response = api.post('/what-if/report', json=payload)
    assert response.status_code == 422
    assert response.json()['detail']['code'] == 'member_required'


def test_unavailable_before_registration_503(api, whatif_book, monkeypatch):
    monkeypatch.setattr(registry, '_KINDS', {})
    response = api.post('/what-if/report', json=body(whatif_book))
    assert response.status_code == 503
    assert response.json()['detail'] == 'report_kind_unavailable'


def test_nothing_to_save_before_compare(api, whatif_book):
    payload = {'request': request(whatif_book).model_dump(mode='json'), 'title': 'Unfinished'}
    response = api.post('/what-if/report', json=payload)
    assert response.status_code == 422
    assert response.json()['detail']['code'] == 'nothing_to_save'
    assert list_documents(whatif_book.db, user_id=whatif_book.user.id, member_id=None, kind='report') == []


def test_foreign_member_404(api, whatif_book, family):
    response = api.post('/what-if/report', json=body(whatif_book, member_id=family[1][1].id))
    assert response.status_code == 404


@pytest.mark.parametrize('title', ['', 'x' * 121])
def test_invalid_title_422(api, whatif_book, title):
    payload = body(whatif_book)
    payload['title'] = title
    assert api.post('/what-if/report', json=payload).status_code == 422


def test_document_has_six_contents(api, whatif_book):
    b = whatif_book
    params = registry.report_kind('what_if').validate(b.db, b.user, body(b))
    document = what_if_doc.build_what_if_document(b.db, b.user, params, lambda *args: None)
    assert document.file_name == 'What-If_Rahul-Example_2026-11-25.pdf'
    assert document.rule_version == 'v2026.1'
    assert [p.heading for p in document.parts] == [
        'Your inputs and assumptions', 'Cost and tax lines, each with its rule',
        'Keep vs switch result and break-even', 'Sensitivity grid',
        'Difference if sold in each year', 'A calculator, not a recommendation']
    text = document.model_dump_json()
    for value in ['Beacon Large Cap Fund', 'Crest Flexi Cap Fund', 'Delta Large & Mid Cap Fund',
                  '971221', '435844', '11.15', 'v2026.1', '11%', '13%']:
        assert value in text
    costs = document.parts[1].blocks[0]
    assert isinstance(costs, TableBlock)
    assert ['STT', '10', '0.001% on an equity fund sale'] in costs.rows
    grid = document.parts[3].blocks[0]
    assert len(grid.rows) == 5 and grid.rows[2][4] == '435844'
    projection = document.parts[4].blocks[0]
    assert len(projection.rows) == 10
    assert projection.rows[-1] == ['10', '435844']
    assert 'Estimates are not guaranteed.' in text
