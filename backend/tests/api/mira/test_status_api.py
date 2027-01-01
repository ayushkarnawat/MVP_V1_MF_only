import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from datetime import datetime, timezone


def test_status_route_404_when_flag_off(db_session):
    user = User(phone_number="+919000000031", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    try:
        response = TestClient(app).get("/mira/status")
        assert response.status_code == 404
        assert response.json()["code"] == "not_enabled"
    finally:
        app.dependency_overrides.clear()


def test_receipt_pdf_starts_existing_report_job(db_session, monkeypatch):
    from app.api.mira.status import consented_user
    import app.api.mira.receipts as receipts_api
    user = User(phone_number='+919000000032', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    seen = []

    async def start(db, owner, kind, params):
        seen.append((owner.id, kind, params))
        return {'job_id': 'synthetic-report-job', 'status': 'preparing'}

    monkeypatch.setattr(receipts_api, 'open_receipt', lambda *args: None)
    monkeypatch.setattr(receipts_api, '_start', start)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        response = TestClient(app).post('/mira/receipts/synthetic-id/pdf')
        assert response.status_code == 202
        assert response.json() == {'job_id': 'synthetic-report-job'}
        assert seen == [(user.id, 'mira_receipt', {'id': 'synthetic-id'})]
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def signed_in(db_session):
    user = User(phone_number='+919000000033', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    yield user, TestClient(app)
    app.dependency_overrides.clear()


def test_consent_can_be_taken_back_while_mira_is_off(signed_in):
    _, client = signed_in
    taken_back = client.put('/mira/consent', json={'key': 'mira', 'given': False})
    assert taken_back.status_code == 200 and taken_back.json()['consent']['mira'] is None
    given = client.put('/mira/consent', json={'key': 'mira', 'given': True})
    assert given.status_code == 404 and given.json()['code'] == 'not_enabled'


def test_refused_shapes_answer_in_the_same_form(signed_in, db_session, monkeypatch):
    import app.api.mira.status as routes
    user, client = signed_in
    from app.services.mira.status import set_preferences
    set_preferences(db_session, user, language='hi')
    real = routes.load_status
    monkeypatch.setattr(routes, 'flag_enabled', lambda *a, **k: True)
    monkeypatch.setattr(routes, 'load_status', lambda db, owner: real(db, owner).model_copy(
        update={'enabled': True, 'consent': {**real(db, owner).consent, 'mira': '2026-12-29'}}))
    unknown = client.get('/mira/sheets/nothing')
    assert unknown.status_code == 404 and set(unknown.json()) == {'code', 'message'}
    odd = client.put('/mira/preferences', json={'language': 'hi', 'secret': 'typed text'})
    assert odd.status_code == 422 and odd.json()['code'] == 'failed' and 'typed text' not in odd.text
    assert client.get('/mira/sheets/order').json()['message'] == 'यह मुझे नहीं मिला।'


def test_pdf_while_another_report_is_made(signed_in, monkeypatch):
    from fastapi.responses import JSONResponse
    import app.api.mira.receipts as receipts_api
    from app.api.mira.status import consented_user
    user, client = signed_in

    async def busy(*args):
        return JSONResponse(status_code=409, content={'code': 'export_in_progress'})

    monkeypatch.setattr(receipts_api, 'open_receipt', lambda *args: None)
    monkeypatch.setattr(receipts_api, '_start', busy)
    app.dependency_overrides[consented_user] = lambda: user
    answer = client.post('/mira/receipts/x/pdf')
    assert answer.status_code == 409 and 'report is being made' in answer.json()['message']
