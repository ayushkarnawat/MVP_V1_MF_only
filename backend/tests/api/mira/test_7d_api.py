"""For Claude: API checks; no external services or real models."""
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.mira.errors import MiraError


@pytest.fixture
def owner(db_session):
    row = User(phone_number='+919000009702', created_at=datetime.now(timezone.utc))
    db_session.add(row); db_session.flush()
    return row


def test_status_off_query_budget_through_http(db_session, owner):
    from app.api.mira.status import router
    from app.services.settings import clear_settings_cache
    app = FastAPI()
    app.include_router(router, prefix='/mira')
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: owner
    clear_settings_cache()
    queries = []
    def count(*args):
        queries.append(1)
    binding = db_session.get_bind()
    event.listen(binding, 'before_cursor_execute', count)
    try:
        with TestClient(app) as client:
            assert client.get('/mira/status').status_code == 404
        assert len(queries) <= 2
    finally:
        event.remove(binding, 'before_cursor_execute', count)
        clear_settings_cache()


@pytest.mark.parametrize('again', [False, True])
def test_receipt_report_expired_is_404_through_http(db_session, owner, monkeypatch, again):
    from app.api import reports
    from app.services.mira import status
    from app.services.reports import mira_receipt_doc
    from tests.services.mira.test_watches_reminders import _active_status
    app = FastAPI()
    app.include_router(reports.router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: owner
    monkeypatch.setattr(status, 'load_status', lambda *a: _active_status())
    def expired(*args):
        raise MiraError('not_found')
    monkeypatch.setattr(mira_receipt_doc, 'open_receipt', expired)
    monkeypatch.setattr(reports, 'again_params', lambda *a, **k: ('mira_receipt', {'id': 'missing'}))
    with TestClient(app) as client:
        response = (client.post(f'/reports/{uuid4()}/again') if again else
                    client.post('/reports', json={'kind': 'mira_receipt', 'params': {'id': 'missing'}}))
    assert response.status_code == 404
