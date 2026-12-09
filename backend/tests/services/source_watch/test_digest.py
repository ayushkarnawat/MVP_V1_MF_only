"""Digest rules for the daily source check (fix2-alerts, 9 Dec 2026).

The reasons below are the real ones the VM's check-sources-daily job reported on 5 to 7 Dec 2026
(joblogs/state captured 9 Dec). The owner got 21 "Changed" lines, then 20, then a 41-line Monday
reminder. These tests pin the new rules: only new or changed problems are e-mailed, one line each in
plain words; the Monday reminder lists unresolved real problems only; known blocks stay quiet but
are re-tested, and a block that turns into a different failure still e-mails.
"""
from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.source_checks import SourceCheck
from app.services.source_watch.check import ProbeResult
from app.services.source_watch.mail import build_email, describe
from app.services.source_watch.registry import SourceEntry, SourceKind
from app.services.source_watch.state import apply_results

# 03:00 IST runs (the crontab's time), written in UTC as the job passes them.
SAT_5_DEC = datetime(2026, 12, 4, 21, 30, tzinfo=timezone.utc)
SUN_6_DEC = datetime(2026, 12, 5, 21, 30, tzinfo=timezone.utc)
MON_7_DEC = datetime(2026, 12, 6, 21, 30, tzinfo=timezone.utc)
TUE_8_DEC = datetime(2026, 12, 7, 21, 30, tzinfo=timezone.utc)
MON_14_DEC = datetime(2026, 12, 13, 21, 30, tzinfo=timezone.utc)

FEED = SourceEntry("feed", "https://feed.example/data", "feed.example", SourceKind.JSON, "Test feed")
GROWW = SourceEntry(
    "fund_house_www_growwmf_in", "https://www.growwmf.in/downloads/fact-sheet", "www.growwmf.in",
    SourceKind.HTML, "factsheets and disclosures", cadence="daily",
    known_block="Firewall blocks the server's address; works from a laptop.", block_reasons=("status_403",),
)
KOTAK = SourceEntry(
    "fund_house_www_kotakmf_com", "https://www.kotakmf.com/Information/forms-and-downloads/Information",
    "www.kotakmf.com", SourceKind.HTML, "factsheets", cadence="daily",
    known_block="Bot check page for the server's address.", block_reasons=("moved_to:validate.perfdrive.com",),
)

OK = ProbeResult(200, "feed.example", SourceKind.JSON, (), None)

# The real reasons from the 5 to 7 Dec e-mails, as probe results that produce them.
REAL_REASONS = {
    "kind_changed:json": ProbeResult(200, "feed.example", SourceKind.JSON, (), None),
    "kind_changed:csv": ProbeResult(200, "feed.example", SourceKind.CSV, (), None),
    "kind_changed:text": ProbeResult(200, "feed.example", SourceKind.TEXT, (), None),
    "kind_changed:pdf": ProbeResult(200, "feed.example", SourceKind.PDF, (), None),
    "moved_to:www.nseindia.in": ProbeResult(301, "www.nseindia.in", None, (), None),
    "moved_to:validate.perfdrive.com": ProbeResult(302, "validate.perfdrive.com", None, (), None),
    "moved_to:www.zerodhacasefunds.com": ProbeResult(308, "www.zerodhacasefunds.com", None, (), None),
    "status_302": ProbeResult(302, "feed.example", SourceKind.HTML, (), None),
    "status_400": ProbeResult(400, "feed.example", SourceKind.JSON, (), None),
    "status_404": ProbeResult(404, "feed.example", SourceKind.HTML, (), None),
    "status_403": ProbeResult(403, "feed.example", SourceKind.HTML, (), None),
    "status_406": ProbeResult(406, "feed.example", SourceKind.HTML, (), None),
    "status_500": ProbeResult(500, "feed.example", SourceKind.HTML, (), None),
    "status_307": ProbeResult(307, "feed.example", None, (), None),
}


def _kind_fixture(reason):
    # kind_changed:json needs an entry that expects something else than JSON.
    return replace(FEED, kind=SourceKind.HTML) if reason == "kind_changed:json" else FEED


def run(db, results, now, entries):
    return apply_results(db, results, now=now, entries=entries)


def row(db, name):
    return db.scalar(select(SourceCheck).where(SourceCheck.source_name == name))


# --- Rule 3: real detection is not weakened -------------------------------------------------

@pytest.mark.parametrize("reason", sorted(REAL_REASONS))
def test_a_fine_source_that_starts_failing_is_emailed_once(db_session, reason):
    entry = _kind_fixture(reason)
    ok = ProbeResult(200, "feed.example", entry.kind, (), None)
    assert run(db_session, {entry.name: ok}, SAT_5_DEC, (entry,)).new_changes == []
    first = run(db_session, {entry.name: REAL_REASONS[reason]}, SUN_6_DEC, (entry,))
    assert [line.reason for line in first.new_changes] == [reason]
    assert build_email(first, now=SUN_6_DEC) is not None
    second = run(db_session, {entry.name: REAL_REASONS[reason]}, TUE_8_DEC, (entry,))
    assert second.new_changes == [] and build_email(second, now=TUE_8_DEC) is None


def test_a_known_block_that_fails_in_a_new_way_is_emailed(db_session):
    run(db_session, {GROWW.name: replace(REAL_REASONS["status_403"], host="www.growwmf.in")}, SAT_5_DEC, (GROWW,))
    outcome = run(db_session, {GROWW.name: replace(REAL_REASONS["status_404"], host="www.growwmf.in")}, SUN_6_DEC, (GROWW,))
    assert [line.reason for line in outcome.new_changes] == ["status_404"]
    assert row(db_session, GROWW.name).state == "changed"


def test_a_known_block_that_moves_elsewhere_is_emailed(db_session):
    run(db_session, {KOTAK.name: REAL_REASONS["moved_to:validate.perfdrive.com"]}, SAT_5_DEC, (KOTAK,))
    moved = ProbeResult(301, "www.kotakmf.in", None, (), None)
    outcome = run(db_session, {KOTAK.name: moved}, SUN_6_DEC, (KOTAK,))
    assert [line.reason for line in outcome.new_changes] == ["moved_to:www.kotakmf.in"]


# --- Rule 1c: known blocks are recorded, quiet, and re-tested --------------------------------

def test_known_block_with_its_usual_answer_is_quiet_and_recorded(db_session):
    outcome = run(db_session, {GROWW.name: replace(REAL_REASONS["status_403"], host="www.growwmf.in")}, SAT_5_DEC, (GROWW,))
    assert outcome.new_changes == [] and outcome.known_blocked == [GROWW.name]
    assert build_email(outcome, now=SAT_5_DEC) is None
    stored = row(db_session, GROWW.name)
    assert stored.state == "blocked" and stored.reason == "status_403" and stored.last_status == 403


def test_kotak_bot_check_is_a_known_block(db_session):
    outcome = run(db_session, {KOTAK.name: REAL_REASONS["moved_to:validate.perfdrive.com"]}, SAT_5_DEC, (KOTAK,))
    assert outcome.new_changes == [] and row(db_session, KOTAK.name).state == "blocked"


def test_known_blocks_are_never_in_the_monday_reminder(db_session):
    blocked = replace(REAL_REASONS["status_403"], host="www.growwmf.in")
    run(db_session, {GROWW.name: blocked}, SAT_5_DEC, (GROWW,))
    outcome = run(db_session, {GROWW.name: blocked}, MON_7_DEC, (GROWW,))
    assert outcome.reminders == [] and build_email(outcome, now=MON_7_DEC) is None


def test_a_lifted_block_is_emailed_once_as_good_news(db_session):
    run(db_session, {GROWW.name: replace(REAL_REASONS["status_403"], host="www.growwmf.in")}, SAT_5_DEC, (GROWW,))
    fine = ProbeResult(200, "www.growwmf.in", SourceKind.HTML, (), None)
    first = run(db_session, {GROWW.name: fine}, SUN_6_DEC, (GROWW,))
    assert [line.source_name for line in first.unblocked] == [GROWW.name]
    subject, body = build_email(first, now=SUN_6_DEC)
    assert "block" in body.lower() and GROWW.name in body
    assert run(db_session, {GROWW.name: fine}, TUE_8_DEC, (GROWW,)).unblocked == []


def test_one_network_blip_on_a_known_block_keeps_it_blocked(db_session):
    run(db_session, {GROWW.name: replace(REAL_REASONS["status_403"], host="www.growwmf.in")}, SAT_5_DEC, (GROWW,))
    outcome = run(db_session, {GROWW.name: ProbeResult(None, None, None, (), "unreachable")}, SUN_6_DEC, (GROWW,))
    assert outcome.new_changes == [] and outcome.unblocked == [] and row(db_session, GROWW.name).state == "blocked"


# --- Rule 2: weekly reminder for real problems only, no daily repeat ---------------------------

def test_open_problem_is_not_repeated_on_ordinary_days(db_session):
    bad = REAL_REASONS["status_400"]
    run(db_session, {FEED.name: bad}, SAT_5_DEC, (FEED,))
    for day in (SUN_6_DEC, TUE_8_DEC, TUE_8_DEC + timedelta(days=1)):
        assert build_email(run(db_session, {FEED.name: bad}, day, (FEED,)), now=day) is None


def test_monday_reminder_lists_real_open_problems_once(db_session):
    bad = REAL_REASONS["status_400"]
    run(db_session, {FEED.name: bad, GROWW.name: replace(REAL_REASONS["status_403"], host="www.growwmf.in")}, SAT_5_DEC, (FEED, GROWW))
    outcome = run(db_session, {FEED.name: bad}, MON_7_DEC, (FEED, GROWW))
    assert [line.source_name for line in outcome.reminders] == [FEED.name]
    subject, body = build_email(outcome, now=MON_7_DEC)
    assert "reminder" in subject.lower() and "1 open problem" in subject
    assert GROWW.name not in body.split("known block")[0]  # only counted in the footer
    assert run(db_session, {FEED.name: bad}, MON_7_DEC + timedelta(minutes=5), (FEED, GROWW)).reminders == []
    assert len(run(db_session, {FEED.name: bad}, MON_14_DEC, (FEED, GROWW)).reminders) == 1


def test_acknowledged_problem_leaves_the_monday_reminder(db_session):
    from app.models.admin import AdminAuditLog
    from app.services.admin.sources_admin import _incident

    bad = REAL_REASONS["status_400"]
    run(db_session, {FEED.name: bad}, SAT_5_DEC, (FEED,))
    stored = row(db_session, FEED.name)
    db_session.add(AdminAuditLog(action="sources.acknowledge", target=FEED.name, after=_incident(stored),
                                 actor_label="owner", reason="known", prev_hash="0" * 64, hash="1" * 64))
    db_session.flush()
    assert run(db_session, {FEED.name: bad}, MON_7_DEC, (FEED,)).reminders == []


# --- Rule 2: the e-mail itself ---------------------------------------------------------------

def test_each_source_is_one_plain_line_with_what_to_do(db_session):
    entries = (replace(FEED, name="a"), replace(FEED, name="b", users_sent_here=True))
    run(db_session, {e.name: OK for e in entries}, SAT_5_DEC, entries)
    outcome = run(db_session, {"a": REAL_REASONS["status_404"], "b": REAL_REASONS["moved_to:www.zerodhacasefunds.com"]}, SUN_6_DEC, entries)
    subject, body = build_email(outcome, now=SUN_6_DEC)
    assert subject == "Source check: 2 new problems (6 Dec 2026)"
    source_lines = [line for line in body.splitlines() if line.startswith("- ")]
    assert len(source_lines) == 2
    assert all("What to do:" in line for line in source_lines)
    assert "status_404" not in body and "moved_to" not in body  # plain words, not codes
    assert "not found" in source_lines[0].lower()
    assert "www.zerodhacasefunds.com" in source_lines[1] and "users are sent here" in source_lines[1].lower()
    assert "Next check: tomorrow 03:00 IST." in body


def test_last_open_problem_fixed_says_all_clear(db_session):
    run(db_session, {FEED.name: REAL_REASONS["status_400"]}, SAT_5_DEC, (FEED,))
    outcome = run(db_session, {FEED.name: OK}, SUN_6_DEC, (FEED,))
    subject, body = build_email(outcome, now=SUN_6_DEC)
    assert subject == "Source check: all clear, 1 fixed (6 Dec 2026)"
    assert "All clear" in body


def test_fixed_while_others_stay_open_is_not_all_clear(db_session):
    other = replace(FEED, name="other")
    bad = REAL_REASONS["status_400"]
    run(db_session, {FEED.name: bad, other.name: bad}, SAT_5_DEC, (FEED, other))
    outcome = run(db_session, {FEED.name: OK, other.name: bad}, SUN_6_DEC, (FEED, other))
    subject, body = build_email(outcome, now=SUN_6_DEC)
    assert subject == "Source check: 1 fixed, 1 still open (6 Dec 2026)"
    assert "All clear" not in body


def test_registry_update_that_clears_problems_is_one_summary_line(db_session):
    entries = tuple(replace(FEED, name=f"s{i}") for i in range(5))
    bad = REAL_REASONS["kind_changed:pdf"]
    run(db_session, {e.name: bad for e in entries}, SAT_5_DEC, entries)
    updated = tuple(replace(e, kind=SourceKind.PDF) for e in entries)
    outcome = run(db_session, {e.name: bad for e in updated}, SUN_6_DEC, updated)
    assert outcome.resolved == [] and len(outcome.registry_resolved) == 5
    subject, body = build_email(outcome, now=SUN_6_DEC)
    assert "all clear" in subject
    assert len([line for line in body.splitlines() if line.startswith("- ")]) == 1


def test_quiet_day_sends_nothing(db_session):
    run(db_session, {FEED.name: OK}, SAT_5_DEC, (FEED,))
    assert build_email(run(db_session, {FEED.name: OK}, SUN_6_DEC, (FEED,)), now=SUN_6_DEC) is None


@pytest.mark.parametrize("reason, words", [
    ("unreachable", "did not answer"),
    ("status_400", "bad request"),
    ("status_403", "refused"),
    ("status_404", "not found"),
    ("status_500", "server error"),
    ("status_302", "redirect"),
    ("kind_changed:pdf", "PDF"),
    ("keys_missing:data,meta", "data, meta"),
    ("moved_to:gdeltproject.org", "gdeltproject.org"),
])
def test_reasons_read_as_plain_words(reason, words):
    what, todo = describe(reason)
    assert words.lower() in what.lower() and todo


def test_problem_judged_by_an_old_registry_entry_waits_for_its_next_probe(db_session):
    # Deploy on a weekday: weekly fund-house rows still carry the old registry's verdict until
    # Sunday's probe. Monday must not remind about them.
    weekly = replace(FEED, cadence="weekly")
    run(db_session, {weekly.name: REAL_REASONS["kind_changed:pdf"]}, SUN_6_DEC, (weekly,))
    corrected = replace(weekly, kind=SourceKind.PDF)
    outcome = apply_results(db_session, {}, now=MON_7_DEC, entries=(corrected,))
    assert outcome.reminders == [] and outcome.open_problems == 0
