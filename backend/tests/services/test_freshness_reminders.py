import json
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone

import pytest

from app.models.app_settings import AppSetting
from app.models.notifications import Notification, NotificationKind, NotificationPreference
from app.models.user import User
from app.services import freshness_reminders as reminders
from app.services.notifications.kinds import KIND_SEED
from app.services.notifications.service import relevance_ok
from app.services.settings import clear_settings_cache
from tests.services.test_freshness_family import member, cover, enable_mfc
from app.services.mfc_quota import QuotaAnswer

NOW = datetime(2026, 12, 10, 6, tzinfo=timezone.utc)


@pytest.fixture
def family(db_session):
    clear_settings_cache()
    head = member(db_session, 'Rahul Sharma')
    head.is_head = True
    priya = member(db_session, 'Priya Sharma')
    cover(db_session, head, date(2026, 12, 9), 'mfcentral')
    cover(db_session, priya, date(2026, 10, 31))
    # conftest already seeds security_account, so add only the kinds still missing. no_statement_member is
    # left out on purpose: the no-statement tests below cover it both unseeded and seeded by hand.
    db_session.add_all(NotificationKind(**asdict(item)) for item in KIND_SEED
                       if item.key != 'no_statement_member' and db_session.get(NotificationKind, item.key) is None)
    db_session.flush()
    return head, priya


def test_nobody_due_sends_nothing(db_session, family):
    head, priya = family
    cover(db_session, priya, date(2026, 12, 9), 'mfcentral')
    assert reminders.build_reminder(db_session, head.user_id, NOW) is None
    assert reminders.send_monthly_reminders(db_session, NOW).monthly_created == 0
    assert db_session.query(Notification).count() == 0


def test_member_switch_off_is_skipped(db_session, family):
    head, priya = family
    priya.reminders_off_at = NOW
    db_session.flush()
    assert reminders.send_monthly_reminders(db_session, NOW).monthly_created == 0


def test_second_run_same_month_is_deduped(db_session, family):
    assert reminders.send_monthly_reminders(db_session, NOW).monthly_created == 1
    assert reminders.send_monthly_reminders(db_session, NOW).monthly_created == 0
    notification, = db_session.query(Notification).all()
    assert notification.dedupe_key == f'monthly_reminder:{family[0].user_id}:2026-12'


def test_runs_from_the_configured_day_on(db_session, family):
    # Before the configured day: nothing. A day after it now catches up (see test_missed_day_...).
    assert reminders.send_monthly_reminders(db_session, NOW.replace(day=9)).monthly_created == 0
    db_session.add(AppSetting(key='reminders.day_of_month', value=12, approved_by='test', effective_from=date(2026, 1, 1)))
    db_session.flush()
    clear_settings_cache()
    assert reminders.send_monthly_reminders(db_session, NOW).monthly_created == 0
    assert reminders.send_monthly_reminders(db_session, NOW.replace(day=12)).monthly_created == 1
    assert reminders.send_monthly_reminders(db_session, NOW.replace(year=2027, month=1, day=11), force=True).monthly_created == 1


def test_calendar_is_ist(db_session, family):
    assert reminders.send_monthly_reminders(db_session, NOW.replace(day=9, hour=20)).monthly_created == 1


def test_facts_hold_no_amounts_or_fund_names(db_session, family):
    reminders.send_monthly_reminders(db_session, NOW)
    facts = db_session.query(Notification).one().facts
    # member_names and dates are the email template's required facts (names and dates only).
    assert set(facts) == {'head_first_name', 'month', 'due', 'no_statement', 'up_to_date', 'worth_noting', 'mfc_live',
                          'member_names', 'dates'}
    assert not any(value in json.dumps(facts) for value in ['₹', 'Alpha', '5678', 'amount', 'units', 'folio', 'nav'])


def test_due_member_names_route_and_offer(db_session, family):
    facts = reminders.build_reminder(db_session, family[0].user_id, NOW)
    assert facts.due == [dict(member_name='Priya Sharma', status='outdated', last_date='2026-10-31',
                              days=40, last_route='upload_cas', offer_fetch=False)]
    assert facts.mfc_live is False


@pytest.mark.parametrize('kind', ['budget_spent', 'wait_until', 'allowed'])
def test_offer_fetch_false_when_quota_refuses(db_session, family, monkeypatch, kind):
    enable_mfc(db_session)
    monkeypatch.setattr('app.services.freshness.mfc_quota.check', lambda *args: QuotaAnswer(kind, date(2026, 12, 12), 0, 10, kind == 'allowed'))
    facts = reminders.build_reminder(db_session, family[0].user_id, NOW)
    assert facts.due[0]['offer_fetch'] is (kind == 'allowed')
    assert facts.mfc_live is True


def test_mfcentral_only_and_mixed_members(db_session, family):
    facts = reminders.build_reminder(db_session, family[0].user_id, NOW)
    assert facts.up_to_date == [dict(member_name='Rahul Sharma', source='mfcentral', date='2026-12-09')]
    cover(db_session, family[1], date(2026, 12, 8), 'mfcentral')
    assert reminders.build_reminder(db_session, family[0].user_id, NOW) is None


def test_still_due_false_after_upload(db_session, family, monkeypatch):
    monkeypatch.setattr(reminders, '_now', lambda: NOW)
    reminders.send_monthly_reminders(db_session, NOW)
    notification = db_session.query(Notification).one()
    assert reminders.still_due(db_session, notification)
    assert relevance_ok(db_session, notification)
    cover(db_session, family[1], date(2026, 12, 9), 'mfcentral')
    assert not reminders.still_due(db_session, notification)
    assert not relevance_ok(db_session, notification)


def test_worth_noting_capped_at_three(db_session, family, monkeypatch):
    monkeypatch.setattr(reminders, 'worth_noting_facts', lambda *args: ['a', 'b', 'c', 'd', 'e'])
    assert reminders.build_reminder(db_session, family[0].user_id, NOW).worth_noting == ['a', 'b', 'c']


def test_no_statement_member_in_facts(db_session, family, caplog):
    asha = member(db_session, 'Asha Sharma')
    asha.created_at = NOW - timedelta(days=10)
    db_session.flush()
    facts = reminders.build_reminder(db_session, family[0].user_id, NOW)
    assert facts.no_statement == [dict(member_name='Asha Sharma', added_on='2026-11-30')]
    reminders.send_monthly_reminders(db_session, NOW)
    assert db_session.query(Notification).count() == 1
    assert caplog.text.count('no_statement_member') == 1
    assert 'Asha Sharma' not in caplog.text


def test_no_statement_kind_when_seeded(db_session, family):
    asha = member(db_session, 'Asha Sharma')
    db_session.add(NotificationKind(key='no_statement_member', label='No statement', channels=['in_app'],
        default_on={'in_app': True}, can_turn_off=True, email_mode='none', template_key='no_statement_member', sort_order=14))
    db_session.flush()
    result = reminders.send_monthly_reminders(db_session, NOW)
    assert result.no_statement_created == 1
    notification = db_session.query(Notification).filter_by(kind='no_statement_member').one()
    assert notification.dedupe_key == f'no_statement:{asha.id}:2026-12'
    assert reminders.notify_no_statement(db_session, family[0].user_id, family[1].id, NOW) is None
    other = User(phone_number='9000000009', created_at=NOW)
    db_session.add(other)
    db_session.flush()
    assert reminders.notify_no_statement(db_session, other.id, asha.id, NOW) is None


def test_head_of_family_is_the_recipient(db_session, family):
    facts = reminders.build_reminder(db_session, family[0].user_id, NOW)
    assert facts.head_first_name == 'Rahul'
    reminders.send_monthly_reminders(db_session, NOW)
    assert db_session.query(Notification).one().account_id == family[0].user_id


def test_snooze_delegated_to_notify(db_session, family):
    db_session.add(NotificationPreference(account_id=family[0].user_id, kind='*', channel='*', on=True, snooze_until=NOW+timedelta(days=31)))
    db_session.flush()
    assert reminders.send_monthly_reminders(db_session, NOW).monthly_created == 0


def test_job_force_day_and_count_only_output(db_session, family, monkeypatch, capsys):
    from scripts.jobs import send_monthly_reminders as job

    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr('sys.argv', ['send_monthly_reminders', '--day', '2026-12-09', '--force'])
    assert job.main() == 0
    output = capsys.readouterr().out
    assert output.count("\n") == 1 and output.startswith("JOB_SUMMARY ")
    assert json.loads(output.removeprefix("JOB_SUMMARY ")) == dict(accounts_checked=1, monthly_created=1, no_statement_created=0, accounts_failed=0)


class _Provider:
    def __init__(self):
        self.sent = []

    def send_with_headers(self, to, subject, body, html_body=None, *, headers=None):
        self.sent.append({'to': to, 'subject': subject, 'text': body})
        return f'message-{len(self.sent)}'


def test_real_monthly_reminder_email_renders_and_sends(db_session, family, monkeypatch):
    """End to end with the facts the real sender builds: send_monthly_reminders -> notify -> run_outbox
    -> render_email. Before the fix the template's required facts were missing and every send failed."""
    from app.config import settings
    from app.services.notifications.outbox import run_outbox
    from app.services.notifications.templates import render_email

    monkeypatch.setattr(settings, 'frontend_base_url', 'https://app.example.test')
    monkeypatch.setattr(settings, 'export_api_origin', None)
    monkeypatch.setattr(reminders, '_now', lambda: NOW)
    asha = member(db_session, 'Asha Sharma')
    asha.created_at = NOW - timedelta(days=10)
    db_session.get(User, family[0].user_id).email = 'head@example.test'
    db_session.flush()
    assert reminders.send_monthly_reminders(db_session, NOW).monthly_created == 1
    db_session.commit()
    notification = db_session.query(Notification).filter_by(kind='monthly_reminder').one()
    assert notification.facts['member_names'] == ['Priya Sharma', 'Asha Sharma']
    assert notification.facts['dates'] == ['2026-10-31', '2026-11-30']
    email = render_email('monthly_reminder', notification.facts, unsubscribe_url='https://app.example.test/u/x',
                         manage_url='https://app.example.test/profile/settings/notifications', db=db_session)
    assert 'Members: Priya Sharma, Asha Sharma.' in email.text and 'Dates: 2026-10-31, 2026-11-30.' in email.text
    provider = _Provider()
    result = run_outbox(db_session, now=NOW, provider=provider)
    assert (result.sent, result.failed, result.retried) == (1, 0, 0)
    assert provider.sent[0]['to'] == 'head@example.test'


def test_due_member_without_last_date_is_named_without_a_date():
    facts = reminders.ReminderFacts('Rahul', '2026-12', [dict(member_name='Priya', status='outdated', last_date=None,
        days=None, last_route=None, offer_fetch=False)], [], [], [], False)
    payload = reminders.reminder_payload(facts)
    assert payload['member_names'] == ['Priya'] and payload['dates'] == []


def _set_day(db_session, day):
    db_session.add(AppSetting(key='reminders.day_of_month', value=day, approved_by='test', effective_from=date(2026, 1, 1)))
    db_session.flush()
    clear_settings_cache()


def test_day_31_setting_runs_on_last_day_of_a_30_day_month(db_session, family):
    _set_day(db_session, 31)
    april = datetime(2027, 4, 29, 6, tzinfo=timezone.utc)  # April has 30 days
    assert reminders.send_monthly_reminders(db_session, april).monthly_created == 0
    assert reminders.send_monthly_reminders(db_session, april.replace(day=30)).monthly_created == 1


def test_missed_day_is_caught_up_later_in_the_month_once(db_session, family):
    # Default day is 10: a run on the 11th (the 10th's run did not happen) still sends, once.
    assert reminders.send_monthly_reminders(db_session, NOW.replace(day=11)).monthly_created == 1
    assert reminders.send_monthly_reminders(db_session, NOW.replace(day=12)).monthly_created == 0
    assert db_session.query(Notification).filter_by(kind='monthly_reminder').count() == 1


def test_one_failing_account_does_not_stop_the_others(db_session, family, monkeypatch, caplog):
    other_user = User(phone_number='9000000002', created_at=NOW)
    db_session.add(other_user)
    db_session.flush()
    other_head = member(db_session, 'Kiran Rao', user=other_user)
    other_head.is_head = True
    other_spouse = member(db_session, 'Meera Rao', user=other_user)
    cover(db_session, other_head, date(2026, 10, 1))
    cover(db_session, other_spouse, date(2026, 10, 1))
    db_session.commit()
    first_id = min(family[0].user_id, other_user.id)
    real_build = reminders.build_reminder

    def build(db, user_id, now):
        facts = real_build(db, user_id, now)
        if user_id == first_id:
            # Write something first so the savepoint must roll it back.
            db.add(Notification(account_id=user_id, kind='monthly_reminder', title='x', body='x', facts={},
                                dedupe_key='partial', created_at=NOW))
            db.flush()
            raise RuntimeError('boom Priya Sharma')
        return facts
    monkeypatch.setattr(reminders, 'build_reminder', build)
    result = reminders.send_monthly_reminders(db_session, NOW)
    db_session.commit()
    assert result.accounts_checked == 2 and result.monthly_created == 1 and result.accounts_failed == 1
    rows = db_session.query(Notification).all()
    assert [row.account_id for row in rows] == [max(family[0].user_id, other_user.id)]
    assert 'RuntimeError' in caplog.text
    assert 'Priya' not in caplog.text and 'boom' not in caplog.text and str(first_id) not in caplog.text


def test_job_prints_an_alert_when_an_account_failed(db_session, family, monkeypatch, capsys):
    from scripts.jobs import send_monthly_reminders as job

    def fail(*args):
        raise RuntimeError('boom')
    monkeypatch.setattr(reminders, 'build_reminder', fail)
    monkeypatch.setattr(job, 'SessionLocal', lambda: db_session)
    monkeypatch.setattr('sys.argv', ['send_monthly_reminders', '--day', '2026-12-10'])
    assert job.main() == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == 'MONTHLY_REMINDER_ALERT failed=1' and lines[1].startswith('JOB_SUMMARY ')
