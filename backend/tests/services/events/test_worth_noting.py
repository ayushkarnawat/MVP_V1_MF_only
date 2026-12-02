import asyncio
import uuid
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.models.enums import ImportStatus, SourceCasType
from app.models.imports import Import
from app.models.journal import JournalNote, PortfolioEvent
from app.models.notifications import Notification, NotificationKind
from app.models.user import HouseholdMember, User
from app.services.events import registry
from app.services.events.registry import EventDraft, RunResult
from app.services.events.worth_noting import (
    dismiss_event, draft_for_event, import_journal_summary, send_review_due,
    welcome_history_card, worth_noting, worth_noting_facts,
)
from app.services.journal.doc import validate_doc
from app.services.journal.notes import NoteLinkIn, NoteNotFound, create_note, purge_trash, soft_delete
from app.services.notifications.kinds import KIND_SEED

NOW = datetime(2026, 12, 2, 6, tzinfo=timezone.utc)
A, B = str(uuid.UUID(int=101)), str(uuid.UUID(int=102))


@pytest.fixture
def account(db_session):
    user = User(phone_number="+919000009107", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Rahul", created_at=NOW)
    db_session.add(member)
    db_session.flush()
    return SimpleNamespace(user_id=user.id, member_id=member.id)


def event(db, account, index=0, **changes):
    values = dict(user_id=account.user_id, member_id=account.member_id, kind="overlap_rising",
        subject=f"{A}/{B}", occurred_on=NOW.date()-timedelta(days=index),
        facts={"fund_a": "Alpha Flexi Cap", "fund_b": "Beacon Large Cap", "pct": "52.0",
               "previous_pct": "38.0", "previous_month": "July"},
        dedupe_key=f"event-{index}", created_at=NOW)
    values.update(changes)
    row = PortfolioEvent(**values)
    db.add(row)
    db.flush()
    return row


def note(db, account, **changes):
    values = dict(user_id=account.user_id, member_id=account.member_id, type_key="fund_note",
                  title="Review Alpha", body_doc={"type": "doc", "content": [{"type": "paragraph"}]},
                  links=[], now=NOW)
    values.update(changes)
    return create_note(db, **values)


def test_cards_hide_history_dismissed_noted(db_session, account):
    rows = [event(db_session, account, i) for i in range(6)]
    event(db_session, account, 7, from_history=True)
    event(db_session, account, 8, dismissed_at=NOW, subject="other-dismissed-subject")
    saved = note(db_session, account)
    event(db_session, account, 9, noted_by_note_id=saved.id)
    event(db_session, account, 32)
    event(db_session, account, -1)
    result = worth_noting(db_session, user_id=account.user_id, now=NOW)
    assert result.total == 6
    assert [r.event_id for r in result.items] == [r.id for r in rows[:4]]
    assert (result.items[0].label, result.items[0].source_label) == ("OVERLAP RISING", "From: Overlap tab")
    assert worth_noting(db_session, user_id=uuid.uuid4(), now=NOW).total == 0


def test_dismissed_never_returns(db_session, account):
    row = event(db_session, account)
    dismiss_event(db_session, user_id=account.user_id, event_id=row.id, now=NOW)
    assert worth_noting(db_session, user_id=account.user_id, now=NOW).total == 0
    with pytest.raises(NoteNotFound):
        dismiss_event(db_session, user_id=uuid.uuid4(), event_id=row.id, now=NOW)


def test_noted_stays_hidden_after_note_purge(db_session, account):
    row = event(db_session, account)
    saved = note(db_session, account, from_event_id=row.id)
    soft_delete(db_session, user_id=account.user_id, note_id=saved.id, now=NOW)
    purge_trash(db_session, NOW+timedelta(days=31))
    assert worth_noting(db_session, user_id=account.user_id, now=NOW).total == 0


def imported(db, account, index=0, source=SourceCasType.CAMS):
    when = NOW+timedelta(minutes=index)
    row = Import(household_member_id=account.member_id, status=ImportStatus.CONFIRMED,
        source_cas_type=source, statement_from_date=date(2022, 1, 1), statement_to_date=NOW.date(),
        uploaded_at=when, confirmed_at=when)
    db.add(row)
    db.flush()
    return row


def test_import_summary_counts_real_kinds_only(db_session, account, monkeypatch):
    imported(db_session, account)
    record = imported(db_session, account, 1)
    monkeypatch.setattr(registry, "GENERATORS", {})
    def generator(db, ctx):
        return [EventDraft(ctx.member_id, kind, str(i), NOW.date()+timedelta(days=1), {}, f"summary-{i}")
                for i, kind in enumerate(("new_fund", "new_fund", "sip_stopped", "sip_started", "statement_imported"))]
    registry.register_generator("summary", generator)
    result = asyncio.run(registry.run_after_import_detail(db_session, record.id))
    out = import_journal_summary(db_session, record.id, result)
    assert (out.member_id, out.first_import, out.count, out.kinds) == (
        account.member_id, False, 3, ("new_fund", "sip_stopped"))
    repeat = asyncio.run(registry.run_after_import_detail(db_session, record.id))
    assert import_journal_summary(db_session, record.id, repeat).count == 0


@pytest.mark.parametrize("source", [SourceCasType.CAMS, SourceCasType.MFCENTRAL], ids=["cas_member", "mfc_member"])
def test_first_import_summary_is_silent(db_session, account, source):
    record = imported(db_session, account, source=source)
    out = import_journal_summary(db_session, record.id, RunResult(3, 0, 3, ()))
    assert out.first_import is True and out.count == 0 and out.kinds == ()


def test_review_due_notifies_once(db_session, account):
    db_session.add_all(NotificationKind(**asdict(k)) for k in KIND_SEED if k.key != "security_account")
    due = note(db_session, account, review_on=date(2026, 12, 2))
    note(db_session, account, review_on=date(2026, 12, 3))
    trashed = note(db_session, account, review_on=date(2026, 12, 1))
    soft_delete(db_session, user_id=account.user_id, note_id=trashed.id, now=NOW)
    # 2 Dec in IST, still 1 Dec UTC.
    when = datetime(2026, 12, 1, 20, tzinfo=timezone.utc)
    assert send_review_due(db_session, when) == 1
    assert send_review_due(db_session, when) == 0
    row = db_session.scalar(select(Notification))
    assert row.dedupe_key == f"journal_review_due:{due.id}:2026-12-02"
    assert row.facts["note_id"] == str(due.id)
    assert row.link == f"/portfolio/mutual-funds/journal?note={due.id}"


def test_worth_noting_facts_top_three(db_session, account):
    for i in range(4):
        event(db_session, account, i, kind="scheme_changed", facts={"text": f"Fact {i}"})
    assert worth_noting_facts(db_session, account.user_id, NOW) == ["Fact 0", "Fact 1", "Fact 2"]


def test_draft_for_overlap_event(db_session, account):
    row = event(db_session, account)
    draft = draft_for_event(db_session, user_id=account.user_id, event_id=row.id)
    assert draft.title == "Overlap rising: Alpha Flexi Cap and Beacon Large Cap"
    assert draft.from_event_id == row.id and draft.member_id == account.member_id
    assert {(x.kind, x.target_id) for x in draft.links} == {("scheme", A), ("scheme", B), ("event", str(row.id))}
    assert draft.type_key == "fund_note"
    assert validate_doc(draft.body_doc) == draft.body_doc
    assert draft.body_doc["content"][0]["type"] == "factsBlock"
    assert list(db_session.scalars(select(JournalNote))) == []
    assert row.noted_by_note_id is None
    with pytest.raises(NoteNotFound):
        draft_for_event(db_session, user_id=uuid.uuid4(), event_id=row.id)


def test_welcome_history_card_only_first_import(db_session, account):
    record = imported(db_session, account)
    assert welcome_history_card(db_session, import_id=record.id, now=NOW) == "Your journal now shows 4 years of Rahul's history."
    later = imported(db_session, account, 1)
    assert welcome_history_card(db_session, import_id=later.id, now=NOW) is None


@pytest.mark.parametrize("target,future", [("bad", False), (str(uuid.UUID(int=999)), False), (A, True)])
def test_bad_review_link_cannot_stop_other_reminders(db_session, account, target, future):
    from app.models.reference import Scheme
    db_session.add_all(NotificationKind(**asdict(k)) for k in KIND_SEED if k.key != "security_account")
    db_session.add(Scheme(id=uuid.UUID(A), name="Alpha Flexi Cap", amc_name="Alpha", sebi_category="Flexi Cap"))
    db_session.flush()
    note(db_session, account, review_on=NOW.date(), note_date=date(2027, 1, 1) if future else NOW.date(),
         links=[NoteLinkIn("scheme", target)])
    note(db_session, account, title="Other review", review_on=NOW.date())
    assert send_review_due(db_session, NOW) == 2
    assert len(list(db_session.scalars(select(Notification)))) == 2


def test_timeline_only_event_does_not_offer_a_draft(db_session, account):
    row = event(db_session, account, kind="statement_imported", subject=str(account.member_id),
                facts={"member": "Rahul", "date": "2026-12-02"})
    assert worth_noting(db_session, user_id=account.user_id, now=NOW).items == []
    with pytest.raises(ValueError):
        draft_for_event(db_session, user_id=account.user_id, event_id=row.id)
