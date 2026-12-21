import json
import base64
import hashlib
import hmac
from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.notifications import EmailSuppression, NotificationDelivery
from app.services.notifications import outbox
from app.services.notifications.outbox import run_outbox
from app.services.notifications.service import register_relevance_check
from tests.services.notifications.test_notifications_service import NOW, accounts, send


class Provider:
    def __init__(self, *, fail=False, during_send=None):
        self.sent = []
        self.fail = fail
        self.during_send = during_send

    def send_with_headers(self, to, subject, body, html_body=None, *, headers=None):
        if self.during_send:
            self.during_send()
        if self.fail:
            raise RuntimeError("private head@example.test")
        self.sent.append({"to": to, "subject": subject, "text": body, "html": html_body, "headers": headers or {}})
        return f"message-{len(self.sent)}"


@pytest.fixture
def queue(db_session, accounts, monkeypatch):
    monkeypatch.setattr(settings, "frontend_base_url", "https://app.example.test")
    monkeypatch.setattr(outbox, "unsubscribe_url", lambda account_id, kind: "https://app.example.test/notifications/unsubscribe/test")
    accounts[0].email = "head@example.test"
    db_session.commit()
    def add(*, kind="report_ready", key="test"):
        row = send(db_session, accounts[0], kind=kind, key=key)
        db_session.commit()
        return db_session.scalar(select(NotificationDelivery).where(NotificationDelivery.notification_id == row.id))
    return add


def test_outbox_sends_pending_records_provider_id_and_commits_status(db_session, queue):
    row = queue()
    provider = Provider()
    result = run_outbox(db_session, now=NOW, provider=provider)
    db_session.refresh(row)
    assert result.sent == 1 and row.status == "sent" and row.provider_id == "message-1" and row.attempts == 1
    assert row.sent_at is not None and len(provider.sent) == 1
    assert provider.sent[0]["headers"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"


def test_outbox_retries_with_backoff_then_fails_after_three(db_session, queue):
    row = queue()
    for minute, attempts, status, retry_minute in ((0, 1, "pending", 5), (5, 2, "pending", 35), (35, 3, "failed", None)):
        result = run_outbox(db_session, now=NOW + timedelta(minutes=minute), provider=Provider(fail=True))
        db_session.refresh(row)
        assert row.attempts == attempts and row.status == status
        assert row.error == "RuntimeError" and "head@" not in row.error
        if retry_minute is not None:
            assert row.next_attempt_at.replace(tzinfo=NOW.tzinfo) == NOW + timedelta(minutes=retry_minute)
            assert result.retried == 1
        else:
            assert result.failed == 1
    assert run_outbox(db_session, now=NOW + timedelta(days=1), provider=Provider()).sent == 0


def test_outbox_never_sends_a_sent_delivery_again(db_session, queue):
    queue()
    provider = Provider()
    assert run_outbox(db_session, now=NOW, provider=provider).sent == 1
    assert run_outbox(db_session, now=NOW, provider=provider).sent == 0
    assert len(provider.sent) == 1


def test_two_workers_cannot_claim_one_delivery(db_session, queue):
    queue()
    other = Provider()
    def second_worker():
        with Session(db_session.get_bind()) as db:
            assert run_outbox(db, now=NOW, provider=other).sent == 0
    provider = Provider(during_send=second_worker)
    assert run_outbox(db_session, now=NOW, provider=provider).sent == 1
    assert len(provider.sent) == 1 and other.sent == []


def test_stale_sending_rows_are_released(db_session, queue):
    row = queue()
    row.status, row.created_at = "sending", NOW - timedelta(minutes=16)
    db_session.commit()
    assert run_outbox(db_session, now=NOW, provider=Provider()).sent == 1


def test_new_claim_of_an_old_delivery_is_not_reclaimed(db_session, queue):
    row = queue()
    row.created_at = NOW - timedelta(days=1)
    row.status, row.next_attempt_at = "sending", NOW + timedelta(minutes=15)
    db_session.commit()
    assert run_outbox(db_session, now=NOW, provider=Provider()).sent == 0


def test_outbox_respects_send_after_and_next_attempt_at(db_session, queue):
    first, second = queue(key="first"), queue(key="second")
    first.send_after = NOW + timedelta(hours=1)
    second.next_attempt_at = NOW + timedelta(hours=1)
    db_session.commit()
    result = run_outbox(db_session, now=NOW, provider=Provider())
    assert result.sent == 0 and result.deferred == 2


def test_outbox_skips_when_the_relevance_check_says_no(db_session, queue):
    row = queue()
    register_relevance_check("report_ready", lambda db, notification: False)
    provider = Provider()
    assert run_outbox(db_session, now=NOW, provider=provider).skipped == 1
    db_session.refresh(row)
    assert row.status == "skipped" and row.error == "no_longer_relevant" and provider.sent == []


def test_outbox_skips_account_without_email(db_session, queue, accounts):
    row = queue()
    accounts[0].email = None
    db_session.commit()
    assert run_outbox(db_session, now=NOW, provider=Provider()).skipped == 1
    db_session.refresh(row)
    assert row.error == "no_address"


@pytest.mark.parametrize("kind,expected", [("report_ready", "suppressed"), ("security_account", "sent"),
    # Required but not security mail also honours a bounce or complaint.
    ("import_needs_you", "suppressed"), ("cas_forwarded", "suppressed"), ("vault_storage_full", "suppressed")])
def test_outbox_suppressed_address_gets_nothing_except_security_mail(db_session, queue, kind, expected):
    row = queue(kind=kind)
    hashed = hmac.new(base64.b64decode(settings.pan_lookup_pepper), b"head@example.test", hashlib.sha256).hexdigest()
    db_session.add(EmailSuppression(address_hash=hashed, address_masked="h***@e***.test", reason="hard_bounce"))
    db_session.commit()
    provider = Provider()
    result = run_outbox(db_session, now=NOW, provider=provider)
    db_session.refresh(row)
    assert row.status == expected
    assert result.suppressed == (1 if expected == "suppressed" else 0)
    if kind == "security_account":
        assert provider.sent[0]["headers"] == {}


def test_held_for_digest_is_never_picked_up(db_session, queue):
    queue(kind="folio_health_change")
    provider = Provider()
    assert run_outbox(db_session, now=NOW, provider=provider).sent == 0 and provider.sent == []


@pytest.mark.parametrize("retry", [False, True])
@pytest.mark.parametrize("choice,expected", [("account_off", "preference_off"),
    ("member_off", "preference_off"), ("snoozed", "snoozed"),
    ("member_on", None), ("other_member_off", None), ("snooze_expired", None),
    ("required", None)])
def test_outbox_rechecks_current_preferences(db_session, queue, accounts, retry, choice, expected):
    from app.models.notifications import Notification
    from app.models.user import HouseholdMember
    from tests.services.notifications.test_notifications_service import preference

    kind = "security_account" if choice == "required" else "report_ready"
    row = queue(kind=kind)
    member = HouseholdMember(user_id=accounts[0].id, name="Member", created_at=NOW)
    other = HouseholdMember(user_id=accounts[0].id, name="Other", created_at=NOW)
    db_session.add_all([member, other])
    db_session.flush()
    notification = db_session.get(Notification, row.notification_id)
    notification.facts = {**notification.facts, "member_id": str(member.id)}
    db_session.commit()
    now = NOW
    if retry:
        assert run_outbox(db_session, now=now, provider=Provider(fail=True)).retried == 1
        now += timedelta(minutes=5)
    if choice in ("account_off", "member_on", "required"):
        preference(db_session, accounts[0], kind, "email", False)
    if choice in ("member_off", "member_on", "other_member_off"):
        preference(db_session, accounts[0], kind, "email", choice == "member_on",
                   member_id=other.id if choice == "other_member_off" else member.id)
    if choice in ("snoozed", "snooze_expired", "required"):
        preference(db_session, accounts[0], "*", "*", True,
                   snooze_until=now if choice == "snooze_expired" else now + timedelta(days=1))
    db_session.commit()
    provider = Provider()
    result = run_outbox(db_session, now=now, provider=provider)
    db_session.refresh(row)
    assert row.status == ("skipped" if expected else "sent")
    assert row.error == expected and row.next_attempt_at is None
    assert row.attempts == int(retry) + int(expected is None)
    assert result.skipped == int(expected is not None)
    assert len(provider.sent) == int(expected is None)
    if expected:
        assert run_outbox(db_session, now=now + timedelta(days=2), provider=provider).sent == 0


def test_job_script_exits_zero_and_prints_one_summary_line(db_session, monkeypatch, capsys):
    from scripts.jobs import send_notifications as job
    monkeypatch.setattr(job, "run_outbox", lambda db: outbox.OutboxResult(1, 2, 1, 0, 0, 0))
    assert job.main(db_session) == 0
    text = capsys.readouterr().out
    assert text.count("NOTIFICATION_OUTBOX sent=1 retried=2 failed=1") == 1
    assert "NOTIFICATION_ALERT" in text
    summary = [line for line in text.splitlines() if line.startswith("JOB_SUMMARY ")]
    assert [json.loads(line.removeprefix("JOB_SUMMARY ")) for line in summary] == [
        {"sent": 1, "retried": 2, "failed": 1, "skipped": 0, "suppressed": 0, "deferred": 0}]


def test_database_error_during_send_rolls_back_and_counts_the_attempt(db_session, queue):
    """A DB error leaves the session needing a rollback. Before the fix the except block's commit raised
    PendingRollbackError: the job crashed and the row stayed 'sending' with attempts unchanged, forever."""
    row = queue()
    row_id = row.id

    def broken_check(db, notification):
        db.add(EmailSuppression(address_hash=None, address_masked="x", reason="x"))
        db.flush()  # NOT NULL violation: IntegrityError, session now needs rollback
        return True
    register_relevance_check("report_ready", broken_check)
    for minute, attempts, status in ((0, 1, "pending"), (5, 2, "pending"), (35, 3, "failed")):
        result = run_outbox(db_session, now=NOW + timedelta(minutes=minute), provider=Provider())
        delivery = db_session.get(NotificationDelivery, row_id, populate_existing=True)
        assert (delivery.attempts, delivery.status, delivery.error) == (attempts, status, "IntegrityError")
        assert result.failed + result.retried == 1
    assert db_session.scalars(select(EmailSuppression)).all() == []


def test_job_module_registers_the_monthly_reminder_relevance_check():
    """In the cron container nothing else imports freshness_reminders, so the job must. A fresh
    interpreter is used because other tests in this process may already have imported it."""
    import subprocess
    import sys
    from pathlib import Path

    code = ("import scripts.jobs.send_notifications\n"
            "from app.services.notifications.service import _relevance_checks\n"
            "assert 'monthly_reminder' in _relevance_checks, sorted(_relevance_checks)\n")
    backend = Path(__file__).resolve().parents[3]
    done = subprocess.run([sys.executable, "-c", code], cwd=backend, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr[-2000:]
