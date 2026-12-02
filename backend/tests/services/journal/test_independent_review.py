import asyncio
import subprocess
import sys
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.enums import TransactionType
from app.models.journal import PortfolioEvent
from app.services.events import generators as g
from app.services.events.registry import run_after_import_detail
from app.services.events.worth_noting import dismiss_event, worth_noting
from app.services.journal.doc import UnsafeDoc, validate_doc
from app.services.journal.notes import NoteChanges, NoteLinkIn, update_note
from tests.services.events.test_generators import portfolio, fund, txn, nav, disclosure, events
from tests.services.events.test_worth_noting import account, event, NOW
from tests.services.journal.test_notes import rahul, make_note, link_pairs, doc


def test_tiptap_nullable_defaults():
    body = {"type": "doc", "content": [
        {"type": "codeBlock", "attrs": {"language": None}},
        {"type": "text", "text": "Link", "marks": [{"type": "link", "attrs": {
            "href": "https://example.com", "title": None}}]},
        {"type": "tableCell", "attrs": {"colspan": 1, "rowspan": 1, "colwidth": None}},
    ]}
    assert validate_doc(body)["content"][0]["type"] == "codeBlock"


@pytest.mark.parametrize("href", ["/portfolio/../api", "/portfolio/%2e%2e/api", "/portfolio/%252e%252e/api"])
def test_rejects_path_traversal(href):
    with pytest.raises(UnsafeDoc):
        validate_doc({"type": "doc", "content": [{"type": "text", "text": "x", "marks": [
            {"type": "link", "attrs": {"href": href}}]}]})


def test_rejects_nul():
    with pytest.raises(UnsafeDoc):
        validate_doc({"type": "doc", "content": [{"type": "text", "text": "a\x00b"}]})


def test_literal_unicode_escape_is_plain_text():
    body = {"type": "doc", "content": [{"type": "text", "text": r"Example: \u0000"}]}
    assert validate_doc(body) == body


def test_one_missed_month_does_not_restart_sip(db_session, portfolio):
    _, f = fund(db_session, portfolio)
    for month in (7, 8, 10, 11):
        txn(db_session, portfolio, f, date(2026, month, 5), kind=TransactionType.PURCHASE_SIP)
    started = events(db_session, portfolio, "sip_started")
    assert len(started) == 1
    assert started[0].occurred_on == date(2026, 7, 5)


@pytest.mark.parametrize("missing_nav", [False, True])
def test_stock_alerts_survive_partial_coverage(db_session, portfolio, missing_nav):
    s, f = fund(db_session, portfolio)
    other, other_f = fund(db_session, portfolio, "Uncovered Fund")
    for folio in (f, other_f):
        txn(db_session, portfolio, folio, date(2026, 1, 1))
    for on, weight in ((date(2026, 10, 31), "2"), (date(2026, 11, 30), "12")):
        nav(db_session, s, on)
        if not missing_nav:
            nav(db_session, other, on)
        disclosure(db_session, s, on, [("INE000000001", "Invented Stock", weight)])
    out = events(db_session, portfolio, "stock_exposure", nightly=True)
    assert len(out) == 1
    assert out[0].facts["pct"] == ("12.0" if missing_nav else "6.0")
    assert out[0].facts["coverage_pct"] == ("100.0" if missing_nav else "50.0")
    assert out[0].facts["missing_value_count"] == ("1" if missing_nav else "0")


def test_backfill_does_not_duplicate_sip_start(db_session, portfolio, monkeypatch):
    from app.services.events import registry
    monkeypatch.setattr(registry, "GENERATORS", {"sip_started": g.sip_started})
    p = portfolio
    _, f = fund(db_session, p)
    txn(db_session, p, f, date(2026, 10, 5), kind=TransactionType.PURCHASE_SIP)
    asyncio.run(run_after_import_detail(db_session, p.imp.id))
    txn(db_session, p, f, date(2026, 9, 5), kind=TransactionType.PURCHASE_SIP)
    asyncio.run(run_after_import_detail(db_session, p.imp.id))
    starts = list(db_session.scalars(select(PortfolioEvent).where(PortfolioEvent.kind == "sip_started")))
    assert len(starts) == 1


@pytest.mark.parametrize("days,expected", [(19, 0), (20, 1)])
def test_big_market_day_needs_twenty_trading_days(db_session, portfolio, days, expected):
    portfolio.imp.confirmed_at = datetime(2025, 1, 1, tzinfo=timezone.utc)
    db_session.flush()
    s, f = fund(db_session, portfolio)
    txn(db_session, portfolio, f, date(2025, 1, 1))
    trading_days = [date(2026, 1, 1)+timedelta(days=i) for i in range(60)
                    if (date(2026, 1, 1)+timedelta(days=i)).weekday() < 5][:days+1]
    for i, on in enumerate(trading_days):
        nav(db_session, s, on, "110" if i == days else "100")
    ctx = replace(portfolio.ctx, now=datetime.combine(trading_days[-1], datetime.min.time(), timezone.utc), import_id=None)
    assert len(g.big_market_day(db_session, ctx)) == expected


@pytest.mark.parametrize("explicit", [False, True])
def test_removing_mention_preserves_only_explicit_link(db_session, rahul, explicit):
    body = {"type": "doc", "content": [{"type": "mention", "attrs": {"kind": "member", "id": str(rahul.member_id)}}]}
    saved = make_note(db_session, rahul, member_id=None, body_doc=body,
                      links=[NoteLinkIn("member", str(rahul.member_id))] if explicit else [])
    note_id = saved.id
    db_session.commit()
    db_session.expunge_all()
    saved = update_note(db_session, user_id=rahul.user_id, note_id=note_id, expected_version=1,
                changes=NoteChanges(body_doc=doc("Mention removed")))
    assert (("member", str(rahul.member_id)) in link_pairs(db_session, saved)) is explicit


def test_models_registered_in_fresh_process():
    result = subprocess.run([sys.executable, "-c",
        "import app.models; from app.db.base import Base; assert 'journal_notes' in Base.metadata.tables; assert 'portfolio_events' in Base.metadata.tables"],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("kind", ["stock_exposure", "fund_under_small", "overlap_rising"])
def test_threshold_dismissal_quiet_for_calendar_quarter(db_session, account, kind):
    facts = {"stock": "Invented", "fund": "Invented", "pct": "6.0", "previous_pct": "2.0",
             "fund_a": "Alpha", "fund_b": "Beacon", "previous_month": "July"}
    row = event(db_session, account, 0, kind=kind, subject="subject", facts=facts, occurred_on=date(2026, 10, 1))
    dismiss_event(db_session, user_id=account.user_id, event_id=row.id, now=datetime(2026, 10, 1, tzinfo=timezone.utc))
    event(db_session, account, 1, kind=kind, subject="subject", facts=facts)
    assert worth_noting(db_session, user_id=account.user_id, now=NOW).total == 0
    event(db_session, account, 2, kind=kind, subject="subject", facts=facts, occurred_on=date(2027, 1, 1))
    assert worth_noting(db_session, user_id=account.user_id, now=datetime(2027, 1, 1, tzinfo=timezone.utc)).total == 1
