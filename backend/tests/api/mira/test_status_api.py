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
        with TestClient(app) as client:
            response = client.get("/mira/status")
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
        with TestClient(app) as client:
            response = client.post('/mira/receipts/synthetic-id/pdf')
        assert response.status_code == 202
        assert response.json() == {'job_id': 'synthetic-report-job'}
        assert seen == [(user.id, 'mira_receipt', {'id': 'synthetic-id'})]
    finally:
        app.dependency_overrides.clear()
