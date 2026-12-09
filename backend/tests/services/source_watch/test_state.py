import importlib.util
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, select

from app.models.source_checks import SourceCheck
from app.services.source_watch.check import ProbeResult
from app.services.source_watch.mail import build_email
from app.services.source_watch.registry import SourceEntry, SourceKind
from app.services.source_watch.state import apply_results

ENTRY = SourceEntry("test", "https://old.example/private?token=hidden", "old.example", SourceKind.JSON, "Test feed")
DAY = datetime(2026, 12, 1, tzinfo=timezone.utc)
OK = ProbeResult(200, "old.example", SourceKind.JSON, (), None)
MOVED = ProbeResult(301, "new.example", SourceKind.HTML, (), None)
TIMEOUT = ProbeResult(None, None, None, (), "unreachable")


def apply(db, result, now=DAY, entry=ENTRY):
    return apply_results(db, {entry.name: result}, now=now, entries=(entry,))


def test_one_timeout_is_not_a_change_two_in_a_row_is(db_session):
    assert apply(db_session, TIMEOUT).new_changes == []
    outcome = apply(db_session, TIMEOUT, DAY + timedelta(days=1))
    assert outcome.new_changes[0].reason == "unreachable"
    row = db_session.scalar(select(SourceCheck))
    assert row.failures_in_a_row == 2 and row.first_seen_at is not None


def test_success_resets_consecutive_timeouts(db_session):
    apply(db_session, TIMEOUT)
    apply(db_session, OK)
    assert apply(db_session, TIMEOUT).new_changes == []
    assert db_session.scalar(select(SourceCheck)).failures_in_a_row == 1


def test_changed_source_emails_once_then_resolved(db_session):
    one = apply(db_session, MOVED)
    two = apply(db_session, MOVED, DAY + timedelta(days=1))
    three = apply(db_session, OK, DAY + timedelta(days=2))
    assert (len(one.new_changes), len(two.new_changes), len(two.reminders), len(three.resolved)) == (1, 0, 0, 1)
    row = db_session.scalar(select(SourceCheck))
    assert row.state == "ok" and row.reason is None and row.last_ok_at is not None


def test_monday_reminder_lists_still_changed_sources_once(db_session):
    apply(db_session, MOVED)
    monday = datetime(2026, 12, 6, 20, tzinfo=timezone.utc)  # Monday in IST.
    first = apply(db_session, MOVED, monday)
    second = apply(db_session, MOVED, monday + timedelta(minutes=5))
    assert len(first.reminders) == 1 and second.reminders == []


def test_weekly_issue_is_reminded_on_monday_without_another_probe(db_session):
    entry = replace(ENTRY, cadence="weekly")
    apply(db_session, MOVED, entry=entry)
    outcome = apply_results(db_session, {}, now=DAY + timedelta(days=6), entries=(entry,))
    assert len(outcome.reminders) == 1


def test_new_monday_change_does_not_also_send_a_reminder(db_session):
    monday = DAY + timedelta(days=6)
    assert len(apply(db_session, MOVED, monday).new_changes) == 1
    assert apply(db_session, MOVED, monday).reminders == []


def test_a_different_reason_is_emailed_again(db_session):
    apply(db_session, MOVED)
    outcome = apply(db_session, replace(OK, status=404))
    assert outcome.new_changes[0].reason == "status_404"


def test_registry_edit_rebaselines_without_an_email(db_session):
    apply(db_session, OK)
    outcome = apply(db_session, MOVED, entry=replace(ENTRY, used_by="Changed description"))
    assert outcome.new_changes == [] and outcome.reminders == []


def test_registry_edit_resolves_a_previously_changed_source(db_session):
    apply(db_session, MOVED)
    entry = replace(ENTRY, expected_host="new.example", expected_status=301, kind=SourceKind.HTML)
    # fix2-alerts: registry-driven fixes are summarised in one line, kept apart from real fixes.
    assert len(apply(db_session, MOVED, entry=entry).registry_resolved) == 1


def test_one_timeout_cannot_resolve_an_existing_problem(db_session):
    apply(db_session, MOVED)
    outcome = apply(db_session, TIMEOUT)
    assert outcome.resolved == [] and outcome.new_changes == []
    assert db_session.scalar(select(SourceCheck)).state == "changed"


def test_email_matches_the_spec_sample_shape_and_excludes_urls(db_session):
    outcome = apply(db_session, MOVED, entry=replace(ENTRY, users_sent_here=True))
    subject, body = build_email(outcome, now=DAY)
    # fix2-alerts: one plain line per source replaced the numbered seven-line blocks.
    assert subject == "Source check: 1 new problem (1 Dec 2026)"
    for expected in ("- test (old.example):", "Used by: Test feed", "Users are sent here", "What to do:", "Next check: tomorrow 03:00 IST."):
        assert expected in body
    assert "hidden" not in body and "token" not in body and "/private" not in body


def test_nothing_changed_builds_no_email(db_session):
    outcome = apply(db_session, OK)
    assert outcome.unchanged == 1 and build_email(outcome, now=DAY) is None


def test_source_checks_migration_round_trip(tmp_path):
    path = Path(__file__).resolve().parents[3] / "alembic/versions/0056_source_checks.py"
    spec = importlib.util.spec_from_file_location("source_checks_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0055"
    engine = create_engine(f"sqlite:///{(tmp_path / 'sources.db').as_posix()}")
    try:
        with engine.begin() as connection, Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            assert inspect(connection).get_table_names() == ["source_checks"]
            assert inspect(connection).get_unique_constraints("source_checks")[0]["column_names"] == ["source_name"]
            migration.downgrade()
            assert inspect(connection).get_table_names() == []
    finally:
        engine.dispose()
