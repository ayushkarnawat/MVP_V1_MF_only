from dataclasses import asdict
from datetime import datetime, timezone
from uuid import uuid4
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, Request, Response

from app.models.enums import ConsentAction
from app.models.notifications import Notification, NotificationDelivery, NotificationKind
from app.models.real_estate_ref import PinDirectory
from app.models.user import User
from app.services.assets import consent, flag_gate, privacy, sources
from app.services.notifications.kinds import KIND_SEED
from app.api.assets import get_consent, give_consent, withdraw_consent


@pytest.mark.parametrize('action', [None, ConsentAction.GIVEN, ConsentAction.WITHDRAWN])
def test_consent_routes_404_when_flag_off(db_session, monkeypatch, action):
    monkeypatch.setattr(flag_gate, 'flag_enabled', lambda *args, **kwargs: False)
    user = SimpleNamespace(id=uuid4())
    with pytest.raises(HTTPException) as error:
        if action is None:
            get_consent(Response(), user, db_session)
        else:
            route = give_consent if action == ConsentAction.GIVEN else withdraw_consent
            route(Request({'type': 'http'}), user, db_session, datetime.now(timezone.utc))
    assert error.value.status_code == 404


@pytest.mark.parametrize('action', [None, ConsentAction.GIVEN, ConsentAction.WITHDRAWN])
def test_shared_consent_preserves_403_when_flag_off(db_session, monkeypatch, action):
    monkeypatch.setattr(flag_gate, 'flag_enabled', lambda *args, **kwargs: False)
    with pytest.raises(HTTPException) as error:
        if action is None:
            consent.status(db_session, uuid4())
        else:
            consent.change(db_session, user_id=uuid4(), action=action, evidence=None,
                           now=datetime.now(timezone.utc))
    assert error.value.status_code == 403


def test_withdrawal_clears_notifications(db_session):
    now = datetime.now(timezone.utc)
    users = [User(phone_number='test-asset-withdrawal-1', created_at=now),
             User(phone_number='test-asset-withdrawal-2', created_at=now)]
    db_session.add_all(users)
    db_session.add(NotificationKind(**asdict(next(k for k in KIND_SEED if k.key == 'asset_value_stale'))))
    db_session.flush()
    notices = [Notification(account_id=users[0].id, kind='asset_value_stale', title='Test',
                            body='Test', dedupe_key='asset-test'),
               Notification(account_id=users[0].id, kind='security_account', title='Test',
                            body='Test', dedupe_key='security-test'),
               Notification(account_id=users[1].id, kind='asset_value_stale', title='Test',
                            body='Test', dedupe_key='other-asset-test')]
    db_session.add_all(notices)
    db_session.flush()
    for notice in notices:
        db_session.add(NotificationDelivery(notification_id=notice.id, account_id=notice.account_id,
                       kind=notice.kind, channel='email', status='pending', dedupe_key=notice.dedupe_key))
    db_session.flush()
    privacy.delete_for_user(db_session, users[0].id)
    assert {n.dedupe_key for n in db_session.query(Notification)} == {'security-test', 'other-asset-test'}
    assert {d.dedupe_key for d in db_session.query(NotificationDelivery)} == {'security-test', 'other-asset-test'}


def test_data_source_status_not_loaded_for_empty_pin_directory(db_session):
    result = {row.key: row.model_dump() for row in sources.data_sources(db_session)}
    assert result['india_post']['status'] == 'not_loaded'
    assert result['nhb']['status'] == 'not_loaded'
    assert result['delhi']['status'] == 'not_loaded'
    db_session.add(PinDirectory(pin='110001', office_name='Synthetic Office', office_type='SO',
                               district='Synthetic District', state_code='DL'))
    db_session.flush()
    result = {row.key: row.model_dump() for row in sources.data_sources(db_session)}
    assert result['india_post']['status'] == 'loaded'
    assert result['nhb']['status'] == 'not_loaded'
    assert result['delhi']['status'] == 'not_loaded'
