import importlib
import importlib.util
import json
from datetime import date

from sqlalchemy import select

from app.models.admin import AdminAuditLog, AdminAuditVerification, AdminUser
from app.models.reference import FundScoreV2, Scheme
from app.services.admin.audit import verify_chain

import pytest


def setup_reminders(db, monkeypatch, *, second_month=False):
    assert importlib.util.find_spec("app.services.admin.reminders") is not None, "Reminder service is missing"
    service = importlib.import_module("app.services.admin.reminders")
    from app.models.admin_reminders import AdminReminder

    db.add_all([
        AdminUser(email="invented.owner@example.test", name="Owner", role="owner", status="active"),
        AdminUser(email="invented.ops@example.test", name="Ops", role="ops", status="active"),
        AdminUser(email="invented.inactive@example.test", name="Inactive", role="owner", status="deactivated"),
        AdminReminder(key="scorer-insight-line", message="Approved test steps", earliest_date=date(2027, 1, 16),
                      condition_key="published_score_months>=2", recipient="owner"),
        AdminReminder(key="scorer-insight-line-late", message="the second month is not published; ask the manager.",
                      earliest_date=date(2027, 1, 25), condition_key="published_score_months<2", recipient="owner"),
    ])
    scheme = Scheme(name="Invented Flexi Cap", amc_name="Invented", sebi_category="Flexi Cap")
    db.add(scheme)
    db.flush()
    rows = [(date(2026, 11, 29), "PUBLISHED"), (date(2026, 11, 30), "PUBLISHED"),
            (date(2026, 12, 30), "DRAFT"), (date(2026, 12, 29), "HELD"),
            (date(2027, 2, 28), "PUBLISHED")]
    if second_month:
        rows.append((date(2026, 12, 31), "PUBLISHED"))
    for as_of, status in rows:
        db.add(FundScoreV2(scheme_id=scheme.id, as_of=as_of, status=status, amfi_code="999001",
                           plan_type="DIRECT", sebi_category="Flexi Cap", tier="FULL", methodology_version="2"))
    db.commit()
    sent = []

    class Mailbox:
        def send_email(self, *, to, subject, body):
            sent.append((to, subject, body))

    monkeypatch.setattr(service, "get_email_provider", Mailbox)
    return service.run_due_reminders, AdminReminder, sent


def test_not_sent_before_date(db_session, monkeypatch):
    run, model, sent = setup_reminders(db_session, monkeypatch, second_month=True)
    assert run(db_session, date(2027, 1, 15)) == []
    assert not sent
    assert all(row.sent_at is None for row in db_session.scalars(select(model)))


def test_not_sent_when_condition_false_before_second_month(db_session, monkeypatch):
    run, _, sent = setup_reminders(db_session, monkeypatch)
    assert run(db_session, date(2027, 1, 16)) == []
    assert run(db_session, date(2027, 1, 24)) == []
    assert not sent


def test_sent_once_when_due_and_condition_true(db_session, monkeypatch):
    run, model, sent = setup_reminders(db_session, monkeypatch, second_month=True)
    assert run(db_session, date(2027, 1, 16)) == ["scorer-insight-line"]
    assert sent == [("invented.owner@example.test", "Test the Scorer insight line: two months of scores now exist",
                     "Approved test steps")]
    db_session.expire_all()
    assert db_session.scalar(select(model).where(model.key == "scorer-insight-line")).sent_at is not None
    assert run(db_session, date(2027, 1, 25)) == []
    assert len(sent) == 1


def test_second_run_sends_nothing(db_session, monkeypatch):
    run, _, sent = setup_reminders(db_session, monkeypatch, second_month=True)
    assert run(db_session, date(2027, 1, 22)) == ["scorer-insight-line"]
    assert run(db_session, date(2027, 1, 22)) == []
    assert len(sent) == 1


def test_late_email_sent_on_25_jan_when_still_one_month(db_session, monkeypatch):
    run, model, sent = setup_reminders(db_session, monkeypatch)
    assert run(db_session, date(2027, 1, 25)) == ["scorer-insight-line-late"]
    assert sent == [("invented.owner@example.test", "the second month is not published; ask the manager.",
                     "the second month is not published; ask the manager.")]
    assert run(db_session, date(2027, 1, 26)) == []
    assert db_session.scalar(select(model).where(model.key == "scorer-insight-line")).sent_at is None


def test_audit_entry_written(db_session, monkeypatch):
    run, _, _ = setup_reminders(db_session, monkeypatch, second_month=True)
    assert run(db_session, date(2027, 1, 22)) == ["scorer-insight-line"]
    row = db_session.scalar(select(AdminAuditLog))
    assert row.action == "admin_reminder.sent"
    assert row.target == "scorer-insight-line"
    assert row.actor_label == "system"
    assert row.after == {"key": "scorer-insight-line"}
    assert verify_chain(db_session).ok


def test_audit_job_still_succeeds_when_reminder_step_raises(db_session, monkeypatch, capsys):
    from contextlib import nullcontext
    from scripts.jobs import verify_admin_audit

    def failed(db, today):
        raise RuntimeError("invented-private-delivery-detail")

    monkeypatch.setattr(verify_admin_audit, "SessionLocal", lambda: nullcontext(db_session))
    monkeypatch.setattr(verify_admin_audit, "run_due_reminders", failed, raising=False)
    assert verify_admin_audit.main() == 0
    output = capsys.readouterr()
    assert "Reminder delivery failed." in output.err
    assert "invented-private" not in output.err
    assert json.loads(output.out.removeprefix("JOB_SUMMARY "))["chain_ok"] == 1
    assert db_session.scalar(select(AdminAuditVerification)).ok


def setup_amc_reminder(db, monkeypatch, key="amc-2027-01-11"):
    from app.models.admin_reminders import AdminReminder
    from app.services.admin import reminders

    row = AdminReminder(key=key, earliest_date=date.fromisoformat(key[4:]),
                        message="Have the December holdings arrived?\n1. Check each house.\n2. Check the email.",
                        condition_key="always", recipient="team")
    db.add(row)
    db.commit()
    sent = []

    class Mailbox:
        def send_email(self, **message):
            sent.append(message)

    monkeypatch.setenv("OPS_ALERT_EMAIL", "a@x.in,b@x.in,c@x.in")
    monkeypatch.setattr(reminders, "get_email_provider", Mailbox)
    return reminders, row, sent


def test_reminder_always_condition_goes_to_the_team(db_session, monkeypatch):
    service, row, sent = setup_amc_reminder(db_session, monkeypatch)
    assert service.run_due_reminders(db_session, today=date(2027, 1, 10)) == []
    assert service.run_due_reminders(db_session, today=date(2027, 1, 11)) == [row.key]
    assert sent[0]["to"] == "a@x.in,b@x.in,c@x.in"
    assert row.sent_at is not None
    assert service.run_due_reminders(db_session, today=date(2027, 1, 11)) == []
    assert len(sent) == 1


def test_reminder_subject_is_the_first_line(db_session, monkeypatch):
    service, _, sent = setup_amc_reminder(db_session, monkeypatch)
    service.run_due_reminders(db_session, today=date(2027, 1, 11))
    assert sent and sent[0]["subject"] == "Unifolio data check: Have the December holdings arrived?"
    assert sent[0]["body"] == "1. Check each house.\n2. Check the email."


def test_reminder_uses_the_india_date(db_session, monkeypatch):
    from contextlib import nullcontext
    from datetime import datetime, timezone
    from scripts.jobs import verify_admin_audit as job

    service, row, sent = setup_amc_reminder(db_session, monkeypatch, "amc-2026-12-31")
    received_dates = []

    def run(db, today):
        received_dates.append(today)
        return service.run_due_reminders(db, today)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 12, 30, 20, 50, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(job, "datetime", Clock, raising=False)
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    monkeypatch.setattr(job, "run_due_reminders", run)
    assert job.main() == 0
    assert received_dates == [date(2026, 12, 31)]
    assert sent and row.sent_at is not None


def test_amc_failed_send_is_not_marked_sent(db_session, monkeypatch):
    service, row, sent = setup_amc_reminder(db_session, monkeypatch)

    class FailedMailbox:
        def send_email(self, **message):
            raise RuntimeError("Delivery failed")

    with monkeypatch.context() as patch:
        patch.setattr(service, "get_email_provider", FailedMailbox)
        with pytest.raises(RuntimeError, match="Delivery failed"):
            service.run_due_reminders(db_session, today=date(2027, 1, 11))
    assert row.sent_at is None
    assert db_session.scalar(select(AdminAuditLog)) is None
    assert service.run_due_reminders(db_session, today=date(2027, 1, 11)) == [row.key]
    assert len(sent) == 1


def test_radar_reminder_uses_its_first_line_as_subject(db_session, monkeypatch):
    service, row, sent = setup_amc_reminder(db_session, monkeypatch)
    row.key = "radar-date-2027-02-01"
    row.message = "Budget day: compare with our tax rules\n1. Compare the speech."
    db_session.commit()
    service.run_due_reminders(db_session, date(2027, 2, 1))
    assert sent[0]["subject"] == "Rule radar: Budget day: compare with our tax rules"
    assert sent[0]["body"] == "1. Compare the speech."


def test_amc_and_scorer_subjects_are_unchanged(db_session, monkeypatch):
    run, _, sent = setup_reminders(db_session, monkeypatch, second_month=True)
    from app.models.admin_reminders import AdminReminder
    db_session.add(AdminReminder(key="amc-test", message="Check holdings\nSteps", earliest_date=date(2027, 1, 16),
                                 condition_key="always", recipient="owner"))
    db_session.commit()
    run(db_session, date(2027, 1, 16))
    assert [mail[1:] for mail in sent] == [
        ("Unifolio data check: Check holdings", "Steps"),
        ("Test the Scorer insight line: two months of scores now exist", "Approved test steps"),
    ]
