from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.app_settings import AppSetting
from app.models.notifications import NotificationDelivery
from app.models.user import HouseholdMember
from app.services.notifications.kinds import KIND_SEED
from app.services.notifications.rules import is_quiet, next_quiet_end, plan_delivery
from tests.services.notifications.test_notifications_service import NOW, accounts, preference, send


def local(hhmm):
    hour, minute = map(int, hhmm.split(":"))
    return datetime(2026, 12, 1, hour, minute, tzinfo=timezone(timedelta(hours=5, minutes=30)))


@pytest.mark.parametrize("hhmm,expected", [("20:59", False), ("21:00", True), ("07:59", True), ("08:00", False)])
def test_is_quiet_boundaries_ist(hhmm, expected):
    assert is_quiet(local(hhmm).astimezone(timezone.utc), quiet_from="21:00", quiet_until="08:00") is expected


@pytest.mark.parametrize("hhmm,expected", [("21:00", datetime(2026, 12, 2, 2, 30, tzinfo=timezone.utc)), ("07:59", datetime(2026, 12, 1, 2, 30, tzinfo=timezone.utc))])
def test_next_quiet_end_is_stored_in_utc(hhmm, expected):
    assert next_quiet_end(local(hhmm), quiet_until="08:00") == expected


def test_required_kind_ignores_preferences_and_snooze(db_session, accounts):
    for channel in ("in_app", "email"):
        preference(db_session, accounts[0], "security_account", channel, False)
    preference(db_session, accounts[0], "*", "*", False, snooze_until=NOW + timedelta(days=1))
    row = send(db_session, accounts[0], kind="security_account", facts={}, now=local("22:00"))
    assert row.show_in_app is False
    delivery = db_session.scalar(select(NotificationDelivery))
    assert delivery.status == "pending" and delivery.send_after is None


def test_snoozed_account_gets_none_for_optional_kinds(db_session, accounts):
    preference(db_session, accounts[0], "*", "*", True, snooze_until=NOW + timedelta(days=1))
    assert send(db_session, accounts[0]) is None
    assert send(db_session, accounts[1]) is not None


def test_expired_snooze_does_not_block(db_session, accounts):
    preference(db_session, accounts[0], "*", "*", True, snooze_until=NOW)
    assert send(db_session, accounts[0]) is not None


def test_member_scoped_preference_overrides_account_row(db_session, accounts):
    members = [HouseholdMember(user_id=accounts[0].id, name=name, created_at=NOW) for name in ("Test Alpha", "Test Beta")]
    db_session.add_all(members)
    db_session.flush()
    preference(db_session, accounts[0], "monthly_reminder", "email", True)
    preference(db_session, accounts[0], "monthly_reminder", "email", False, member_id=members[0].id)
    first = send(db_session, accounts[0], kind="monthly_reminder", facts={"member_id": members[0].id}, key="first")
    second = send(db_session, accounts[0], kind="monthly_reminder", facts={"member_id": str(members[1].id)}, key="second")
    deliveries = db_session.scalars(select(NotificationDelivery)).all()
    assert [row.notification_id for row in deliveries] == [second.id]
    assert first.facts["member_id"] == str(members[0].id)


def prior(db, account, *, status="sent", days=1, kind="journal_review_due"):
    row = NotificationDelivery(account_id=account.id, kind=kind, channel="email", status=status, dedupe_key="prior", created_at=NOW - timedelta(days=days))
    if status in ("sent", "delivered"):
        row.sent_at = NOW - timedelta(days=days)
    db.add(row)
    db.flush()
    return row


@pytest.mark.parametrize("status", ["pending", "sending", "sent", "delivered"])
def test_weekly_cap_holds_the_second_optional_email(db_session, accounts, status):
    prior(db_session, accounts[0], status=status)
    row = send(db_session, accounts[0], kind="journal_review_due")
    delivery = db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == row.id))
    assert delivery.status == "held_for_digest"


@pytest.mark.parametrize("status", ["held_for_digest", "skipped", "failed", "bounced", "complaint", "suppressed"])
def test_non_counting_delivery_states_do_not_consume_the_cap(db_session, accounts, status):
    prior(db_session, accounts[0], status=status)
    kind = next(item for item in KIND_SEED if item.key == "journal_review_due")
    assert plan_delivery(db_session, account_id=accounts[0].id, kind=kind, facts={}, now=NOW).email == "immediate"


@pytest.mark.parametrize("kind", ["security_account", "monthly_reminder"])
def test_weekly_cap_does_not_apply_to_required_or_monthly_reminder(db_session, accounts, kind):
    prior(db_session, accounts[0])
    row = send(db_session, accounts[0], kind=kind, facts={})
    assert db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == row.id)).status == "pending"


def test_cap_window_is_seven_days_and_per_account(db_session, accounts):
    prior(db_session, accounts[0], days=8)
    prior(db_session, accounts[1])
    row = send(db_session, accounts[0], kind="journal_review_due")
    assert db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == row.id)).status == "pending"


def test_required_email_does_not_consume_optional_cap(db_session, accounts):
    prior(db_session, accounts[0], kind="security_account")
    kind = next(item for item in KIND_SEED if item.key == "journal_review_due")
    assert plan_delivery(db_session, account_id=accounts[0].id, kind=kind, facts={}, now=NOW).email == "immediate"


def test_recent_send_counts_even_if_the_delivery_was_created_long_ago(db_session, accounts):
    row = prior(db_session, accounts[0], days=8)
    row.sent_at = NOW - timedelta(days=1)
    db_session.flush()
    kind = next(item for item in KIND_SEED if item.key == "journal_review_due")
    assert plan_delivery(db_session, account_id=accounts[0].id, kind=kind, facts={}, now=NOW).email == "held"


@pytest.mark.parametrize("kind", ["folio_health_change", "xray_changes", "no_statement_member"])
def test_digest_modes_are_held_for_the_monthly_email(db_session, accounts, kind):
    row = send(db_session, accounts[0], kind=kind, facts={})
    assert db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == row.id)).status == "held_for_digest"


def test_no_statement_member_is_visible_in_app_and_can_be_turned_off(db_session, accounts):
    from app.services.notifications.preferences import PreferencesIn, read_preferences, write_preferences

    row = send(db_session, accounts[0], kind="no_statement_member", facts={})
    assert row.show_in_app is True
    item = next(item for item in read_preferences(db_session, accounts[0].id).kinds
                if item.kind == "no_statement_member")
    assert item.required is False
    assert item.in_app.on and not item.in_app.locked
    assert item.email.on and not item.email.locked
    write_preferences(db_session, accounts[0].id, PreferencesIn(items=[
        {"kind": "no_statement_member", "channel": channel, "on": False}
        for channel in ("in_app", "email")
    ]))
    assert send(db_session, accounts[0], kind="no_statement_member", facts={}, key="off") is None


def test_quiet_hours_queue_to_next_0800_ist(db_session, accounts):
    row = send(db_session, accounts[0], now=local("22:00"))
    delivery = db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == row.id))
    assert delivery.status == "pending"
    assert delivery.send_after.replace(tzinfo=timezone.utc) == datetime(2026, 12, 2, 2, 30, tzinfo=timezone.utc)


def test_quiet_window_and_weekly_cap_read_approved_settings(db_session, accounts):
    db_session.add_all([
        AppSetting(key="notify.quiet_from", value="23:00", effective_from=date(2026, 1, 1), approved_by="test-approver"),
        AppSetting(key="notify.quiet_until", value="09:00", effective_from=date(2026, 1, 1), approved_by="test-approver"),
        AppSetting(key="reminders.weekly_cap", value=2, effective_from=date(2026, 1, 1), approved_by="test-approver"),
    ])
    db_session.flush()
    prior(db_session, accounts[0])
    row = send(db_session, accounts[0], kind="journal_review_due", now=local("22:00"))
    assert db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == row.id)).send_after is None
    later = send(db_session, accounts[1], now=local("23:30"))
    assert db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == later.id)).send_after.replace(tzinfo=timezone.utc) == datetime(2026, 12, 2, 3, 30, tzinfo=timezone.utc)
