import socket
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.models.notifications import Notification, NotificationDelivery, NotificationKind, NotificationPreference
from app.models.user import User
from app.services.notifications import service
from app.services.notifications.kinds import KIND_SEED
from app.services.notifications.service import UnknownKind, notify, register_relevance_check, relevance_ok
from app.services.settings import clear_settings_cache

NOW = datetime(2026, 12, 1, 6, tzinfo=timezone.utc)  # 11:30 IST.


@pytest.fixture
def accounts(db_session, monkeypatch):
    clear_settings_cache()
    monkeypatch.setattr(service, "_relevance_checks", {})
    db_session.add_all(NotificationKind(**asdict(item)) for item in KIND_SEED if item.key != "security_account")
    rows = [User(phone_number=f"+91000000000{i}", created_at=NOW) for i in (1, 2)]
    db_session.add_all(rows)
    db_session.commit()
    yield rows
    clear_settings_cache()


def preference(db, account, kind, channel, on, *, member_id=None, snooze_until=None):
    db.add(NotificationPreference(account_id=account.id, kind=kind, channel=channel, on=on, member_id=member_id, snooze_until=snooze_until))
    db.flush()


def send(db, account, *, kind="report_ready", facts=None, key="test", now=NOW):
    return notify(db, account_id=account.id, kind=kind, facts={"user_left": True} if facts is None else facts, dedupe_key=key, now=now)


def test_notify_writes_one_row_and_never_sends(db_session, accounts, monkeypatch):
    calls = []
    def connect(*args, **kwargs):
        calls.append(True)
        raise AssertionError("notify must never open a network connection")
    monkeypatch.setattr(socket.socket, "connect", connect)
    row = send(db_session, accounts[0], facts={"user_left": True, "link": "/mutual-funds/vault"})
    delivery = db_session.scalar(select(NotificationDelivery))
    assert isinstance(row.id, uuid.UUID) and row.link == "/mutual-funds/vault"
    assert delivery.notification_id == row.id and delivery.account_id == accounts[0].id
    assert delivery.status == "pending" and delivery.attempts == 0
    assert delivery.provider_id is None and delivery.sent_at is None and calls == []


def test_same_dedupe_key_never_sends_twice(db_session, accounts):
    first = send(db_session, accounts[0])
    assert send(db_session, accounts[0], facts={"user_left": True, "link": "/changed"}) is None
    assert first.link == "/" and first.facts == {"user_left": True}
    assert db_session.scalar(select(func.count()).select_from(NotificationDelivery)) == 1


def test_dedupe_is_per_account(db_session, accounts):
    assert send(db_session, accounts[0]) is not None
    assert send(db_session, accounts[1]) is not None
    assert db_session.scalar(select(func.count()).select_from(NotificationDelivery)) == 2


def test_unique_index_handles_a_duplicate_that_races_the_first_select(db_session, accounts, monkeypatch):
    first = send(db_session, accounts[0])
    original = db_session.scalar
    missed = []
    def stale_read(statement, *args, **kwargs):
        if not missed:
            missed.append(True)
            return None
        return original(statement, *args, **kwargs)
    monkeypatch.setattr(db_session, "scalar", stale_read)
    assert send(db_session, accounts[0]) is None
    assert original(select(func.count()).select_from(Notification)) == 1
    assert original(select(func.count()).select_from(NotificationDelivery)) == 1
    assert db_session.get(Notification, first.id) is first
    accounts[0].email = "test@example.test"
    db_session.flush()  # The caller's transaction is still usable.


def test_unknown_kind_raises(db_session, accounts):
    with pytest.raises(UnknownKind):
        send(db_session, accounts[0], kind="unknown")


def test_switched_off_kind_returns_none_and_writes_nothing(db_session, accounts):
    for channel in ("in_app", "email"):
        preference(db_session, accounts[0], "report_ready", channel, False)
    assert send(db_session, accounts[0]) is None
    assert db_session.scalar(select(func.count()).select_from(Notification)) == 0
    assert db_session.scalar(select(func.count()).select_from(NotificationDelivery)) == 0


def test_in_app_off_but_email_on_still_writes_a_hidden_row(db_session, accounts):
    preference(db_session, accounts[0], "report_ready", "in_app", False)
    row = send(db_session, accounts[0])
    assert row.show_in_app is False
    assert db_session.scalar(select(NotificationDelivery)).notification_id == row.id


@pytest.mark.parametrize("kind,facts", [("statement_imported", {"user_left": False}), ("report_ready", {}), ("product_notice", {})])
def test_in_app_only_outcome_creates_no_email_delivery(db_session, accounts, kind, facts):
    assert send(db_session, accounts[0], kind=kind, facts=facts).show_in_app is True
    assert db_session.scalar(select(func.count()).select_from(NotificationDelivery)) == 0


@pytest.mark.parametrize("link", ["https://outside.example/x", "//outside.example/x", "/\\outside.example/x", "/\t/outside.example", "javascript:alert(1)", "", None, 1])
def test_link_must_be_an_in_app_path(db_session, accounts, link):
    assert send(db_session, accounts[0], facts={"user_left": True, "link": link}).link == "/"


def test_title_and_body_hold_no_amounts_or_fund_names(db_session, accounts):
    row = send(db_session, accounts[0], facts={"member_names": ["Test Alpha"], "dates": ["10 Dec 2026"], "amount": Decimal("123456.78"), "fund_name": "Synthetic Fund"})
    text = row.title + row.body
    assert "Test Alpha" in text and "10 Dec 2026" in text
    assert "123456" not in text and "Synthetic Fund" not in text
    assert row.facts["amount"] == "123456.78"


@pytest.mark.parametrize("source", ["cas", "mfcentral", "mixed"])
def test_statement_imported_reads_the_same_for_every_source(db_session, accounts, source):
    baseline = send(db_session, accounts[0], kind="statement_imported", facts={"source": "cas"}, key="baseline")
    row = send(db_session, accounts[0], kind="statement_imported", facts={"source": source}, key="other")
    assert (row.title, row.body, row.show_in_app) == (baseline.title, baseline.body, baseline.show_in_app)


def test_relevance_check_hides_nothing_at_notify_time(db_session, accounts):
    calls = []
    register_relevance_check("monthly_reminder", lambda db, row: calls.append(row.id) or False)
    row = send(db_session, accounts[0], kind="monthly_reminder", facts={})
    assert row is not None and calls == []
    assert relevance_ok(db_session, row) is False and calls == [row.id]
    assert relevance_ok(db_session, send(db_session, accounts[0], key="other")) is True


def test_caller_rollback_removes_notification_and_delivery(db_session, accounts):
    account_id = accounts[0].id
    assert send(db_session, accounts[0]) is not None
    db_session.rollback()
    assert db_session.scalar(select(func.count()).select_from(Notification)) == 0
    assert db_session.scalar(select(func.count()).select_from(NotificationDelivery)) == 0
    assert db_session.get(User, account_id) is not None


def test_notify_does_not_commit_the_callers_other_changes(db_session, accounts):
    account_id = accounts[0].id
    accounts[0].email = "test@example.test"
    send(db_session, accounts[0])
    db_session.rollback()
    assert db_session.get(User, account_id).email is None
