from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.user import User
from tests.services.mira.conftest import no_websites


@pytest.mark.parametrize('endpoint', ['jobs', 'order-check'])
@pytest.mark.parametrize('flag,consent,code', [(False, True, 'not_enabled'), (True, False, 'consent_needed')])
def test_picture_inputs_require_current_consent(db_session, monkeypatch, endpoint, flag, consent, code):
    from importlib import import_module
    route = import_module('app.api.mira.' + endpoint.replace('-', '_'))
    user = User(phone_number='9000000771', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    from app.services import settings
    import app.services.mira.status as status
    monkeypatch.setattr(settings, 'flag_enabled', lambda *a, **kw: flag)
    monkeypatch.setattr(status, 'load_status', lambda *a: SimpleNamespace(language='en', consent={'mira_pictures': 'given' if consent else None}))
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        client = TestClient(app)
        response = client.post('/mira/jobs', data={'kind':'papers', 'rows':'[{"text":"policy"}]'}) if endpoint == 'jobs' else client.post('/mira/order-check', json={'lines':['Buy','₹500']})
        assert response.json()['code'] == code
    finally:
        app.dependency_overrides.clear()


def test_typed_order_needs_no_picture_consent(db_session, monkeypatch):
    from app.services import settings
    import app.services.mira.status as status
    user = User(phone_number='9000000772', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    monkeypatch.setattr(settings, 'flag_enabled', lambda *a, **kw: False)
    monkeypatch.setattr(status, 'load_status', lambda *a: SimpleNamespace(language='en', consent={'mira_pictures': None}))
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        response = TestClient(app).post('/mira/order-check', json={'fields':{'action':'buy','fund':'Dawn Equity','amount':'500'}})
        assert response.status_code == 200
    finally:
        app.dependency_overrides.clear()
