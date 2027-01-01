from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.mira.status import consented_user
from app.db.session import get_db
from app.main import app
from app.models.mira import MiraOutgoing
from app.models.user import User


@pytest.fixture
def signed_in(db_session):
    user = User(phone_number='+919000000041', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    try:
        yield TestClient(app), user
    finally:
        app.dependency_overrides.clear()


def test_outgoings_get_and_sheet_have_the_same_contract(signed_in):
    client, _ = signed_in
    result = client.get('/mira/outgoings?month=2027-01')
    assert result.status_code == 200
    assert result.json()['sheet'] == 'month'
    assert result.json() == client.get('/mira/sheets/month?month=2027-01').json()


def test_outgoings_rejects_foreign_member(signed_in):
    client, _ = signed_in
    response = client.get(f'/mira/outgoings?month=2027-01&member_id={uuid4()}')
    assert response.status_code == 404 and response.json()['code'] == 'not_found'


def test_outgoing_post_requires_yes_and_has_no_user_input(signed_in, db_session):
    client, _ = signed_in
    body = {'label': 'Invented premium', 'amount': '500', 'frequency': 'annual', 'next_date': '2027-01-15'}
    assert client.post('/mira/outgoings', json=body).status_code == 422
    assert db_session.scalar(select(MiraOutgoing)) is None
    assert client.post('/mira/outgoings', json={**body, 'confirmed': True, 'user_id': str(uuid4())}).status_code == 422
    response = client.post('/mira/outgoings?month=2028-01', json={**body, 'confirmed': True})
    assert response.status_code == 200 and response.json()['sheet'] == 'month'
    assert db_session.scalar(select(MiraOutgoing)).amount_encrypted != '500'


def test_outgoing_delete_unknown_is_not_found(signed_in):
    client, _ = signed_in
    response = client.delete(f'/mira/outgoings?id={uuid4()}')
    assert response.status_code == 404 and response.json()['code'] == 'not_found'


def test_retry_on_another_worker_returns_the_same_month(signed_in, db_session):
    from app.services.mira import outgoings
    client, user = signed_in
    body = dict(label='Invented Rent', amount='25000', frequency='monthly', next_date='2027-01-01', confirmed=True)
    first = client.post('/mira/outgoings?month=2027-01', json=body)
    if hasattr(outgoings, '_RECENT_ADDS'):
        outgoings._RECENT_ADDS.clear()
    second = client.post('/mira/outgoings?month=2027-01', json=body)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert len(list(db_session.scalars(select(MiraOutgoing).where(MiraOutgoing.user_id == user.id)))) == 1


def test_adding_for_one_person_answers_with_the_view_that_was_open(signed_in, db_session):
    from app.models.user import HouseholdMember
    from datetime import datetime, timezone
    from app.models.enums import Relationship
    client, user = signed_in
    member = HouseholdMember(user_id=user.id, name='Invented Person', relationship=Relationship.SELF,
                             created_at=datetime.now(timezone.utc))
    db_session.add(member)
    db_session.flush()
    body = {'amount': '500', 'frequency': 'monthly', 'next_date': '2027-01-15', 'confirmed': True}
    client.post('/mira/outgoings?month=2027-01', json={**body, 'label': 'Rent for all'})
    family = client.post('/mira/outgoings?month=2027-01', json={**body, 'label': 'Own', 'member_id': str(member.id)}).json()
    family_rows = next(b for b in family['right'] if b['type'] == 'rows')['rows']
    assert 'Own' in family_rows[0]['sub'] and 'Rent for all' in family_rows[0]['sub']
    one = client.post(f'/mira/outgoings?month=2027-01&member_id={member.id}',
                      json={**body, 'label': 'Own too', 'member_id': str(member.id)}).json()
    one_rows = next(b for b in one['right'] if b['type'] == 'rows')['rows']
    assert 'Own' in one_rows[0]['sub'] and 'Own too' in one_rows[0]['sub']
    assert 'Rent for all' not in one_rows[0]['sub']
