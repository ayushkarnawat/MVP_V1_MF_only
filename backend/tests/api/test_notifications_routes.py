import asyncio
import json
import uuid
from dataclasses import asdict
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import select

from app.api.notifications import router
from app.db.session import get_db
from app.models.notifications import Notification, NotificationDelivery, NotificationKind, NotificationPreference
from app.models.user import HouseholdMember, User
from app.services.auth.session import get_current_user
from app.services.notifications.kinds import KIND_SEED
from app.services.notifications.tokens import make_unsubscribe_token
from app.services.settings import clear_settings_cache
from tests.services.notifications.test_feedback import signer, payload


def test_feedback_route_returns_403_without_valid_signature_and_200_with(env, signer, monkeypatch):
    from app.services.notifications import feedback
    signed, cert = signer
    monkeypatch.setattr(feedback, '_fetch', lambda url: cert)
    request = env[-1]
    delivery = NotificationDelivery(account_id=env[1][0].id, kind='report_ready', channel='email', provider_id='message-1', dedupe_key='route-feedback')
    env[0].add(delivery)
    env[0].commit()
    env[-2].dependency_overrides.pop(get_current_user)
    message = signed(payload=payload('Delivery'))
    assert request('POST', '/notifications/ses-feedback', json={**message, 'Signature': 'bad'}).status_code == 403
    for changes in ({'TopicArn': 'wrong-topic'}, {'Type': 'UnsubscribeConfirmation'}):
        assert request('POST', '/notifications/ses-feedback', json={**message, **changes}).status_code == 403
    env[0].refresh(delivery)
    assert delivery.status == 'pending'
    response = request('POST', '/notifications/ses-feedback', content=json.dumps(message), headers={'Content-Type': 'text/plain; charset=UTF-8'})
    assert response.status_code == 200 and response.json() == {'ok': True}
    env[0].refresh(delivery)
    assert delivery.status == 'delivered'


@pytest.fixture
def env(db_session, monkeypatch):
    clear_settings_cache()
    db_session.add_all(NotificationKind(**asdict(k)) for k in KIND_SEED if k.key != "security_account")
    users = [User(phone_number=f"+91000000001{i}", created_at=datetime.now(timezone.utc)) for i in (1, 2)]
    db_session.add_all(users)
    db_session.flush()
    members = [HouseholdMember(user_id=u.id, name=f"Person {i}", created_at=datetime.now(timezone.utc)) for i, u in enumerate(users)]
    db_session.add_all(members)
    db_session.commit()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_current_user] = lambda: users[0]
    monkeypatch.setattr("app.services.auth.head_change_consent.consent_outdated_reason", lambda *args: None)

    def request(method, path, **kwargs):
        async def run():
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="https://example.test") as client:
                return await client.request(method, path, **kwargs)
        return asyncio.run(run())

    yield db_session, users, members, app, request
    clear_settings_cache()


def item(env, *, owner=0, days=0, visible=True, read=False, kind="monthly_reminder"):
    db, users, _, _, _ = env
    now = datetime.now(timezone.utc)
    row = Notification(account_id=users[owner].id, kind=kind, title="Reminder", body="An update is due.", link="/", facts={}, dedupe_key=str(uuid.uuid4()), show_in_app=visible, created_at=now - timedelta(days=days), read_at=now if read else None)
    db.add(row)
    db.commit()
    return row


def test_list_is_newest_first_and_only_own_visible_items(env):
    older = item(env, days=2)
    newer = item(env)
    item(env, owner=1)
    item(env, visible=False)
    item(env, days=91)
    response = env[-1]("GET", "/notifications")
    assert response.status_code == 200
    assert [r["id"] for r in response.json()] == [str(newer.id), str(older.id)]
    assert set(response.json()[0]) == {"id", "kind", "title", "body", "link", "read_at", "created_at"}


def test_list_filters_and_unread_count_match(env):
    unread = item(env)
    item(env, read=True)
    item(env, kind="report_ready")
    item(env, days=91)
    item(env, visible=False)
    item(env, owner=1)
    request = env[-1]
    assert [r["id"] for r in request("GET", "/notifications?unread=true&kind=monthly_reminder").json()] == [str(unread.id)]
    assert len(request("GET", "/notifications?unread=false").json()) == 1
    assert request("GET", "/notifications/unread-count").json() == {"count": 2}
    assert len(request("GET", "/notifications?limit=1").json()) == 1
    for limit in (0, 201):
        assert request("GET", f"/notifications?limit={limit}").status_code == 422


def test_mark_read_is_idempotent_and_404_for_another_account(env):
    own, other, hidden, old = item(env), item(env, owner=1), item(env, visible=False), item(env, days=91)
    request = env[-1]
    assert request("POST", f"/notifications/{own.id}/read").status_code == 204
    first = own.read_at
    assert request("POST", f"/notifications/{own.id}/read").status_code == 204
    assert own.read_at == first
    for row in (other, hidden, old):
        assert request("POST", f"/notifications/{row.id}/read").status_code == 404


def test_read_all_marks_only_the_callers_visible_current_items(env):
    own, other, hidden, old = item(env), item(env, owner=1), item(env, visible=False), item(env, days=91)
    assert env[-1]("POST", "/notifications/read-all").json() == {"updated": 1}
    env[0].refresh(own)
    assert own.read_at is not None
    assert all(r.read_at is None for r in (other, hidden, old))
    assert env[-1]("POST", "/notifications/read-all").json() == {"updated": 0}


def test_sqlite_loaded_notifications_support_listing_and_read_all(env):
    from app.api.notifications import list_notifications, read_all

    db, users, _, _, _ = env
    own, other, hidden, old = item(env), item(env, owner=1), item(env, visible=False), item(env, days=91)
    for row in (own, other, hidden, old):
        db.refresh(row)
    assert own.created_at.tzinfo is timezone.utc
    assert list_notifications(limit=50, user=users[0], db=db) == [own]
    assert read_all(user=users[0], db=db) == {"updated": 1}
    db.refresh(own)
    assert own.read_at.tzinfo is timezone.utc
    assert all(row.read_at is None for row in (other, hidden, old))
    assert read_all(user=users[0], db=db) == {"updated": 0}


@pytest.mark.parametrize("method,path", [("GET", "/notifications"), ("GET", "/notifications/unread-count"), ("POST", "/notifications/read-all"), ("POST", f"/notifications/{uuid.UUID(int=1)}/read"), ("GET", "/notifications/preferences"), ("PUT", "/notifications/preferences")])
def test_routes_need_a_signed_in_data_user_and_reconsent(env, monkeypatch, method, path):
    app, request = env[-2:]
    app.dependency_overrides.pop(get_current_user)
    assert request(method, path, json={} if method == "PUT" else None).status_code == 401
    app.dependency_overrides[get_current_user] = lambda: env[1][0]
    monkeypatch.setattr("app.services.auth.head_change_consent.consent_outdated_reason", lambda *args: "head_changed")
    assert request(method, path, json={} if method == "PUT" else None).status_code == 403


def test_preferences_show_required_kinds_locked_and_on(env):
    result = env[-1]("GET", "/notifications/preferences")
    assert result.status_code == 200
    body = result.json()
    assert set(body) == {"kinds", "snooze_until", "monthly_day"}
    # Mira is off here, so her two kinds are not offered.
    assert {k["kind"] for k in body["kinds"]} == {k.key for k in KIND_SEED} - {"mira_watch", "personal_reminder"}
    for kind in body["kinds"]:
        if kind["required"]:
            for channel in ("in_app", "email"):
                assert kind[channel] is None or kind[channel] == {"on": True, "locked": True}


@pytest.mark.parametrize("entry", [
    {"kind": "security_account", "channel": "email", "on": False},
    {"kind": "unknown", "channel": "email", "on": False},
    {"kind": "product_notice", "channel": "email", "on": True},
    {"kind": "monthly_reminder", "channel": "sms", "on": True},
])
def test_invalid_preference_is_422_and_batch_is_atomic(env, entry):
    response = env[-1]("PUT", "/notifications/preferences", json={"items": [{"kind": "monthly_reminder", "channel": "email", "on": False}, entry]})
    assert response.status_code == 422
    assert env[0].scalars(select(NotificationPreference)).all() == []


def test_preference_put_is_idempotent_and_member_scoped_rows_are_separate(env):
    db, users, members, _, request = env
    items = [{"kind": "monthly_reminder", "channel": "email", "on": False}, {"kind": "monthly_reminder", "channel": "email", "on": True, "member_id": str(members[0].id)}]
    for _ in range(2):
        response = request("PUT", "/notifications/preferences", json={"items": items})
        assert response.status_code == 200
    rows = db.scalars(select(NotificationPreference)).all()
    assert len(rows) == 2
    assert {(r.member_id, r.on) for r in rows} == {(None, False), (members[0].id, True)}
    assert next(k for k in response.json()["kinds"] if k["kind"] == "monthly_reminder")["email"]["on"] is False
    items[1]["member_id"] = str(members[1].id)
    assert request("PUT", "/notifications/preferences", json={"items": items}).status_code == 422


def test_snooze_sets_keeps_and_clears_as_wildcard_row(env):
    db, _, _, _, request = env
    until = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    assert request("PUT", "/notifications/preferences", json={"snooze_until": until}).json()["snooze_until"] is not None
    row = db.scalar(select(NotificationPreference))
    assert (row.kind, row.channel, row.member_id) == ("*", "*", None)
    assert request("PUT", "/notifications/preferences", json={}).json()["snooze_until"] is not None
    assert request("PUT", "/notifications/preferences", json={"snooze_until": None}).json()["snooze_until"] is None
    assert request("PUT", "/notifications/preferences", json={"snooze_until": "2026-12-05T00:00:00"}).status_code == 422


def test_monthly_day_is_read_only_and_comes_from_settings(env):
    from app.models.app_settings import AppSetting
    db, _, _, _, request = env
    db.add(AppSetting(key="reminders.day_of_month", value=17, effective_from=datetime.now(timezone.utc).date(), approved_by="Test reviewer", reason="Test"))
    db.commit()
    assert request("GET", "/notifications/preferences").json()["monthly_day"] == 17
    assert request("PUT", "/notifications/preferences", json={"monthly_day": 5}).status_code == 422


def test_get_unsubscribe_does_not_change_anything(env):
    db, users, _, app, request = env
    app.dependency_overrides.pop(get_current_user)
    token = make_unsubscribe_token(users[0].id, "monthly_reminder")
    response = request("GET", f"/notifications/unsubscribe/{token}")
    assert response.status_code == 200
    assert 'method="post"' in response.text.lower()
    assert "<script" not in response.text and "<img" not in response.text
    assert db.scalars(select(NotificationPreference)).all() == []


def test_post_unsubscribe_needs_no_login_and_turns_off_only_that_kinds_email(env):
    db, users, members, app, request = env
    app.dependency_overrides.pop(get_current_user)
    db.add(NotificationPreference(account_id=users[0].id, kind="monthly_reminder", channel="email", on=True, member_id=members[0].id))
    db.commit()
    token = make_unsubscribe_token(users[0].id, "monthly_reminder")
    for _ in range(2):
        response = request("POST", f"/notifications/unsubscribe/{token}", content="List-Unsubscribe=One-Click", headers={"Content-Type": "application/x-www-form-urlencoded"})
        assert response.status_code == 200
    rows = db.scalars(select(NotificationPreference)).all()
    assert len(rows) == 2
    assert all(r.kind == "monthly_reminder" and r.channel == "email" and not r.on for r in rows)
    assert "Monthly update reminder" in response.text
    assert "Manage notifications" in response.text


def test_bad_or_deleted_account_token_is_404_and_changes_nothing(env):
    db, _, _, _, request = env
    for token in ("bad", make_unsubscribe_token(uuid.uuid4(), "monthly_reminder")):
        for method in ("GET", "POST"):
            assert request(method, f"/notifications/unsubscribe/{token}").status_code == 404
    assert db.scalars(select(NotificationPreference)).all() == []


@pytest.fixture
def preference_service(db_session):
    """Exercise persistence independently of the route environment's auth imports."""
    clear_settings_cache()
    db_session.add_all(NotificationKind(**asdict(k)) for k in KIND_SEED if k.key != "security_account")
    users = [User(phone_number=f"+91000000002{i}", created_at=datetime.now(timezone.utc)) for i in (1, 2)]
    db_session.add_all(users)
    db_session.flush()
    members = [HouseholdMember(user_id=u.id, name=f"Person {i}", created_at=datetime.now(timezone.utc)) for i, u in enumerate(users)]
    db_session.add_all(members)
    db_session.commit()
    yield db_session, users, members
    clear_settings_cache()


def test_preference_service_upserts_scopes_and_snooze(preference_service):
    from app.services.notifications.preferences import PreferencesIn, read_preferences, write_preferences
    db, users, members = preference_service
    data = PreferencesIn(items=[{"kind": "monthly_reminder", "channel": "email", "on": False},
                               {"kind": "monthly_reminder", "channel": "email", "on": True, "member_id": members[0].id}],
                         snooze_until=datetime.now(timezone.utc) + timedelta(days=3))
    for _ in range(2):
        write_preferences(db, users[0].id, data)
        db.commit()
    rows = db.scalars(select(NotificationPreference)).all()
    assert len(rows) == 3
    view = read_preferences(db, users[0].id)
    assert view.snooze_until is not None and view.monthly_day == 10
    assert next(k for k in view.kinds if k.kind == "monthly_reminder").email.on is False
    write_preferences(db, users[0].id, PreferencesIn())
    assert read_preferences(db, users[0].id).snooze_until is not None
    write_preferences(db, users[0].id, PreferencesIn(snooze_until=None))
    assert read_preferences(db, users[0].id).snooze_until is None
    wildcard = db.scalar(select(NotificationPreference).where(NotificationPreference.kind == "*"))
    assert wildcard.channel == "*" and wildcard.member_id is None
    assert read_preferences(db, users[1].id).snooze_until is None


@pytest.mark.parametrize("bad", [
    {"kind": "security_account", "channel": "email", "on": False},
    {"kind": "unknown", "channel": "email", "on": True},
    {"kind": "product_notice", "channel": "email", "on": True},
    {"kind": "monthly_reminder", "channel": "email", "on": True, "member_id": "other"},
])
def test_preference_service_rejects_invalid_batch_without_writing(preference_service, bad):
    from app.services.notifications.preferences import PreferencesIn, write_preferences
    db, users, members = preference_service
    if bad.get("member_id") == "other":
        bad = {**bad, "member_id": members[1].id}
    data = PreferencesIn(items=[{"kind": "monthly_reminder", "channel": "email", "on": False}, bad])
    with pytest.raises(ValueError):
        write_preferences(db, users[0].id, data)
    assert db.scalars(select(NotificationPreference)).all() == []


def test_preference_service_unsubscribe_keeps_inapp_and_other_kinds_and_accounts(preference_service):
    from app.services.notifications.preferences import PreferencesIn, unsubscribe, write_preferences
    from app.services.notifications.rules import plan_delivery
    db, users, members = preference_service
    write_preferences(db, users[0].id, PreferencesIn(items=[
        {"kind": "monthly_reminder", "channel": "email", "on": True, "member_id": members[0].id},
        {"kind": "monthly_reminder", "channel": "in_app", "on": True},
        {"kind": "report_ready", "channel": "email", "on": True},
    ]))
    write_preferences(db, users[1].id, PreferencesIn(items=[{"kind": "monthly_reminder", "channel": "email", "on": True}]))
    for _ in range(2):
        unsubscribe(db, users[0].id, "monthly_reminder")
        db.commit()
    rows = db.scalars(select(NotificationPreference)).all()
    assert len(rows) == 5
    for row in rows:
        target = row.account_id == users[0].id and row.kind == "monthly_reminder" and row.channel == "email"
        assert row.on is not target
    kind = next(k for k in KIND_SEED if k.key == "monthly_reminder")
    plan = plan_delivery(db, account_id=users[0].id, kind=kind, facts={"member_id": str(members[0].id)}, now=datetime.now(timezone.utc))
    assert plan.show_in_app and plan.email == "off"


def test_preference_service_required_channels_are_locked_and_monthly_day_is_a_setting(preference_service):
    from app.models.app_settings import AppSetting
    from app.services.notifications.preferences import read_preferences
    db, users, _ = preference_service
    db.add(AppSetting(key="reminders.day_of_month", value=17, effective_from=datetime.now(timezone.utc).date(), approved_by="Test reviewer"))
    # A stale off row cannot unlock a required kind.
    db.add(NotificationPreference(account_id=users[0].id, kind="security_account", channel="email", on=False))
    db.commit()
    result = read_preferences(db, users[0].id)
    assert result.monthly_day == 17
    security = next(k for k in result.kinds if k.kind == "security_account")
    assert security.required and security.email.on and security.email.locked and security.in_app is None
