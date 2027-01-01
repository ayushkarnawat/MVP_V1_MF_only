from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.services.auth.session import get_data_user


def test_order_check_requires_consent(db_session):
    user = User(phone_number='+919000000071', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_data_user] = lambda: user
    try:
        res = TestClient(app).post('/mira/order-check', json={'lines': ['Buy', '₹5,000']})
        assert res.status_code == 404
        assert res.json()['code'] == 'not_enabled'
    finally:
        app.dependency_overrides.clear()


def test_order_check_lines_and_fields_roundtrip(db_session, monkeypatch):
    from types import SimpleNamespace
    from app.services import settings
    import app.services.mira.status as status
    monkeypatch.setattr(settings, 'flag_enabled', lambda *a, **kw: True)
    monkeypatch.setattr(status, 'load_status', lambda *a: SimpleNamespace(language='en', consent={'mira_pictures': 'given', 'mira_journal': None}))
    user = User(phone_number='+919000000072', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        client = TestClient(app)
        first = client.post('/mira/order-check', json={'lines': ['Buy', 'Dawn Equity Direct Growth', '₹5,000']})
        assert first.status_code == 200
        body = first.json()
        assert body['sheet'] == 'order'
        assert any(f['key'] == 'action' for f in body['fields'])

        updated = client.post('/mira/order-check', json={'fields': {'action': 'Buy', 'fund': 'Dawn Equity Direct Growth', 'amount': '10000'}})
        assert updated.status_code == 200
        assert updated.json()['sheet'] == 'order'
        assert any(f['key'] == 'amount' and f['value'] == '₹10,000' for f in updated.json()['fields'])
    finally:
        app.dependency_overrides.clear()
