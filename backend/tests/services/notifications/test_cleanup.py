import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models.notifications import EmailSuppression, Notification, NotificationDelivery, NotificationPreference
from app.models.user import HouseholdMember, User
from tests.services.notifications.test_notifications_service import NOW, accounts, send


def seed(db, users):
    rows = []
    for index, user in enumerate(users):
        member = HouseholdMember(user_id=user.id, name='Invented person', created_at=NOW)
        db.add(member)
        db.flush()
        db.add(NotificationPreference(account_id=user.id, kind='*', channel='*', member_id=member.id, on=True))
        row = send(db, user, kind='report_ready', key=str(index))
        rows.append(row)
    db.commit()
    return rows


def test_purge_old_removes_items_older_than_90_days_and_keeps_boundary(db_session, accounts):
    from app.services.notifications.cleanup import purge_old
    rows = [send(db_session, accounts[0], key=str(days), now=NOW - timedelta(days=days)) for days in (91, 90, 89)]
    db_session.commit()
    for row in rows:
        db_session.refresh(row)
    assert purge_old(db_session, now=NOW) == 1
    db_session.commit()
    assert set(db_session.scalars(select(Notification.id))) == {row.id for row in rows[1:]}
    assert len(db_session.scalars(select(NotificationDelivery)).all()) == 2
    assert purge_old(db_session, now=NOW) == 0


def test_delete_for_user_removes_every_row_of_the_account_only(db_session, accounts):
    from app.services.notifications.cleanup import delete_for_user
    rows = seed(db_session, accounts)
    # A pre-account delivery still attributed to this account must also go.
    db_session.add(NotificationDelivery(account_id=accounts[0].id, kind='security_account', channel='email', dedupe_key='required'))
    db_session.add(EmailSuppression(address_hash='f' * 64, address_masked='a***@e***.test', reason='complaint'))
    db_session.commit()
    delete_for_user(db_session, accounts[0].id)
    db_session.commit()
    assert db_session.scalars(select(Notification.id)).all() == [rows[1].id]
    assert len(db_session.scalars(select(NotificationDelivery)).all()) == 1
    assert len(db_session.scalars(select(NotificationPreference)).all()) == 1
    assert len(db_session.scalars(select(EmailSuppression)).all()) == 1


def test_account_deletion_cascade_calls_it(db_session, accounts):
    from app.services.auth.account_deletion import hard_delete_expired_accounts
    seed(db_session, accounts)
    removed_id, kept_id = accounts[0].id, accounts[1].id
    accounts[0].pending_deletion = True
    accounts[0].deletion_scheduled_at = NOW - timedelta(days=1)
    db_session.commit()
    assert hard_delete_expired_accounts(db_session, now=NOW) == 1
    assert db_session.get(User, removed_id) is None
    for model in (Notification, NotificationDelivery, NotificationPreference):
        assert {r.account_id for r in db_session.scalars(select(model))} == {kept_id}


def test_export_rows_have_no_address_hash_or_facts_and_are_account_scoped(db_session, accounts):
    from app.services.notifications.cleanup import export_for_user
    rows = seed(db_session, accounts)
    exported = export_for_user(db_session, accounts[0].id)
    assert len(exported) == 1
    assert set(exported[0]) == {'kind', 'title', 'body', 'link', 'created_at', 'read_at'}
    assert exported[0]['kind'] == rows[0].kind and exported[0]['created_at'].tzinfo == NOW.tzinfo
    assert export_for_user(db_session, uuid.uuid4()) == []


def test_purge_job_prints_the_count_and_exits_zero(db_session, accounts, capsys):
    from scripts.jobs import purge_notifications
    send(db_session, accounts[0], now=datetime.now(timezone.utc) - timedelta(days=91))
    db_session.commit()
    assert purge_notifications.main(db_session) == 0
    text = capsys.readouterr().out
    assert 'NOTIFICATIONS_PURGED count=1' in text
    assert 'JOB_SUMMARY {"purged":1}' in text.splitlines()
    assert db_session.scalars(select(Notification)).all() == []


def test_purge_old_also_removes_old_audit_rows_without_a_notification(db_session, accounts):
    from app.services.notifications.cleanup import purge_old
    for days, key in ((91, 'old-otp'), (89, 'new-otp')):
        db_session.add(NotificationDelivery(kind='security_account', channel='email', status='sent', attempts=1,
                                            dedupe_key=key, created_at=NOW - timedelta(days=days)))
    db_session.add(NotificationDelivery(account_id=accounts[0].id, kind='security_account', channel='email',
                                        status='sent', attempts=1, dedupe_key='old-account',
                                        created_at=NOW - timedelta(days=91)))
    db_session.commit()
    assert purge_old(db_session, now=NOW) == 0  # the count is still notifications purged
    db_session.commit()
    assert {row.dedupe_key for row in db_session.scalars(select(NotificationDelivery))} == {'new-otp'}
