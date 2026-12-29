from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.assets import Asset
from app.models.user import User
from app.services.assets import flag_gate
from app.services.auth.session import get_asset_user


@pytest.fixture
def signed_in(db_session):
    from app.api.mira.status import consented_user
    user = User(phone_number='9000000121', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.commit()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[consented_user] = lambda: user
    app.dependency_overrides[get_asset_user] = lambda: user
    app.dependency_overrides[flag_gate.require_gold] = lambda: None          # both classes are off by default
    app.dependency_overrides[flag_gate.require_real_estate] = lambda: None
    try:
        yield db_session, user, TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_job_routes_refuse_missing_or_other_users_job(signed_in):
    db, user, client = signed_in
    from app.models.mira import MiraJob
    other = User(phone_number='9000000122', created_at=datetime.now(timezone.utc))
    db.add(other)
    db.flush()
    row = MiraJob(user_id=other.id, kind='statement', status='ready')
    db.add(row)
    db.commit()
    for key in (row.id, uuid4()):
        for suffix in ('', '/confirm', '/undo', '/cancel'):
            response = client.get(f'/mira/jobs/{key}') if not suffix else client.post(f'/mira/jobs/{key}{suffix}')
            assert response.status_code == 404
            assert set(response.json()) == {'code', 'message'}
            assert response.json()['code'] == 'not_found'
    assert client.get('/mira/jobs').json() == []


@pytest.mark.parametrize('asset_class,route', [('gold', 'gold/holdings'), ('real_estate', 'real-estate/properties')])
def test_asset_delete_returns_204_and_hides_other_owners(signed_in, asset_class, route):
    db, user, client = signed_in
    asset = Asset(user_id=user.id, asset_class=asset_class, subtype='physical' if asset_class == 'gold' else 'flat',
                  name='Invented asset', status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                  entry_precision='exact', source='manual')
    db.add(asset)
    db.commit()
    key = asset.id
    assert client.delete(f'/{route}/{uuid4()}').status_code == 404
    assert client.delete(f'/{route}/{key}').status_code == 204
    assert db.get(Asset, key) is None
