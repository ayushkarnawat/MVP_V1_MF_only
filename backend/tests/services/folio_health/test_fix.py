from datetime import date
from app.services.folio_health.fix import mark_submitted, clear_fix_marks_for_import, dismiss_missing
from app.services.folio_health.view import health_view, notify_folio_health_changes
from tests.services.folio_health.test_view import setup_health
from tests.services.folio_health.test_missing import NOW


def test_mark_submitted_keeps_check_open(db_session):
    member, folio, _ = setup_health(db_session)
    mark_submitted(db_session, user_id=member.user_id, folio_id=folio.id, check='nominee_missing', now=NOW)
    view = health_view(db_session, user_id=member.user_id, member_id=None, now=NOW)
    assert next(r for r in view.rows if r['check'] == 'nominee_missing')['fix']['state'] == 'submitted'
    assert view.counts['nominee_missing'] == 1


def test_newer_statement_reopens_or_clears(db_session):
    member, folio, record = setup_health(db_session)
    mark_submitted(db_session, user_id=member.user_id, folio_id=folio.id, check='nominee_missing', now=NOW)
    assert clear_fix_marks_for_import(db_session, import_id=record.id) == 0
    record.statement_to_date = date(2026, 12, 3)
    folio.last_seen_as_of = record.statement_to_date
    assert clear_fix_marks_for_import(db_session, import_id=record.id) == 1
    assert folio.fix_marked_at is None
    dismiss_missing(db_session, user_id=member.user_id, folio_id=folio.id, now=NOW)
    clear_fix_marks_for_import(db_session, import_id=record.id)
    assert folio.missing_dismissed_at is not None


def test_notification_on_new_issue_and_on_fix(db_session, monkeypatch):
    member, folio, record = setup_health(db_session)
    calls = []
    monkeypatch.setattr('app.services.folio_health.view.notify', lambda *a, **kw: calls.append(kw))
    before = health_view(db_session, user_id=member.user_id, member_id=None, now=NOW)
    notify_folio_health_changes(db_session, user_id=member.user_id, member_ids=[member.id], before=before, now=NOW)
    assert calls == []
    folio.units_check = 'differs'
    db_session.flush()
    notify_folio_health_changes(db_session, user_id=member.user_id, member_ids=[member.id], before=before, now=NOW)
    assert len(calls) == 1
    assert calls[0]['kind'] == 'folio_health_change'
    assert calls[0]['dedupe_key'] == f'folio_health:{member.user_id}:{record.id}'
    assert 'folio' not in str(calls[0]['facts']).lower()
