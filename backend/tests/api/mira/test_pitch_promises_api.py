from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.user import User


def test_pitches_and_promises_roundtrip_and_idempotent_save(db_session):
    user = User(phone_number='+919000000098', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        client = TestClient(app)
        created = client.post('/mira/pitches', json={
            'text': 'Pay ₹1 lakh a year for 10 years, double your money to ₹20 lakh at year 20',
            'source': 'paste',
        })
        assert created.status_code == 200
        sheet = created.json()
        assert sheet['sheet'] == 'pitch'
        pitch_id = sheet['id']

        patched = client.patch(f'/mira/pitches/{pitch_id}', json={
            'sliders': {'pay': '100000', 'years': '10', 'get': '2000000', 'end': '20'},
        })
        assert patched.status_code == 200
        assert patched.json()['id'] == pitch_id

        first_save = client.post('/mira/promises', json={'pitch_id': pitch_id, 'person': 'Agent Rao'})
        second_save = client.post('/mira/promises', json={'pitch_id': pitch_id, 'person': 'Agent Rao'})
        assert first_save.status_code == 200 and second_save.status_code == 200
        assert first_save.json()['id'] == second_save.json()['id']
        assert first_save.json()['return_by'] is None

        listed = client.get('/mira/promises')
        assert listed.status_code == 200 and len(listed.json()) == 1

        updated = client.patch(f"/mira/promises/{first_save.json()['id']}", json={'status': 'matches'})
        assert updated.status_code == 200 and updated.json()['status'] == 'matches'

        deleted = client.delete(f"/mira/promises/{first_save.json()['id']}")
        assert deleted.status_code == 204
        assert client.get('/mira/promises').json() == []
    finally:
        app.dependency_overrides.clear()
