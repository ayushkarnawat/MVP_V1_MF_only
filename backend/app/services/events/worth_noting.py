"""Account-scoped event cards, unsaved drafts and review reminders."""
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from app.models.journal import JournalNote, JournalNoteLink, PortfolioEvent
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.events.generators import REAL_IMPORT_KINDS, facts_text
from app.services.events.registry import _confirmed, prior_window
from app.services.journal.doc import validate_doc
from app.services.journal.notes import NoteLinkIn, NoteNotFound, _utc
from app.services.notifications.service import notify

_IST = ZoneInfo("Asia/Kolkata")
_LABELS = {
    "overlap_rising": ("OVERLAP RISING", "Overlap tab"),
    "manager_changed": ("FUND MANAGER CHANGED", "Factsheet"),
    "new_fund": ("NEW FUND", "Import"), "fund_sold_out": ("FUND FULLY SOLD", "Import"),
    "sip_stopped": ("SIP STOPPED", "Transactions"), "sip_started": ("SIP STARTED", "Transactions"),
    "sip_changed": ("SIP CHANGED", "Transactions"), "xray_big_change": ("FUND CHANGES", "X-Ray"),
    "stock_exposure": ("STOCK EXPOSURE", "Look-through"), "fund_under_small": ("SMALL HOLDING", "Overview"),
    "scheme_changed": ("SCHEME CHANGED", "Scheme master"), "big_market_day": ("BIG MARKET DAY", "Overview"),
    "long_silence": ("LONG SILENCE", "Journal"),
}


@dataclass(frozen=True)
class WorthNotingItem:
    event_id: uuid.UUID
    kind: str
    label: str
    text: str
    source_label: str
    occurred_on: date


@dataclass(frozen=True)
class WorthNotingOut:
    total: int
    items: list[WorthNotingItem]


@dataclass(frozen=True)
class NoteDraft:
    title: str
    type_key: str
    member_id: uuid.UUID | None
    links: list[NoteLinkIn]
    body_doc: dict
    from_event_id: uuid.UUID


@dataclass(frozen=True)
class ImportJournalSummary:
    member_id: uuid.UUID
    first_import: bool
    count: int
    kinds: tuple[str, ...]


def _event(db, user_id, event_id):
    row = db.scalar(select(PortfolioEvent).where(PortfolioEvent.user_id == user_id, PortfolioEvent.id == event_id))
    if row is None:
        raise NoteNotFound("Event not found")
    return row


def worth_noting(db, *, user_id, member_id=None, now, limit=4) -> WorthNotingOut:
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be 1 to 100")
    if member_id is not None and db.scalar(select(HouseholdMember.id).where(
        HouseholdMember.id == member_id, HouseholdMember.user_id == user_id)) is None:
        raise NoteNotFound("Member not found")
    today = _utc(now).astimezone(_IST).date()
    query = select(PortfolioEvent).where(PortfolioEvent.user_id == user_id,
        PortfolioEvent.from_history.is_(False), PortfolioEvent.dismissed_at.is_(None),
        PortfolioEvent.noted_by_note_id.is_(None), PortfolioEvent.kind.in_(_LABELS),
        PortfolioEvent.occurred_on > today-timedelta(days=31), PortfolioEvent.occurred_on <= today)
    if member_id is not None:
        query = query.where(PortfolioEvent.member_id == member_id)
    rows = list(db.scalars(query.order_by(PortfolioEvent.occurred_on.desc(), PortfolioEvent.created_at.desc(), PortfolioEvent.id.desc())))
    quarter = today.replace(month=((today.month-1)//3)*3+1, day=1)
    dismissed = {(r.member_id, r.kind, r.subject) for r in db.scalars(select(PortfolioEvent).where(
        PortfolioEvent.user_id == user_id, PortfolioEvent.kind.in_(("stock_exposure", "fund_under_small", "overlap_rising")),
        PortfolioEvent.dismissed_at.is_not(None)))
        if quarter <= _utc(r.dismissed_at).astimezone(_IST).date() <= today}
    rows = [r for r in rows if (r.member_id, r.kind, r.subject) not in dismissed]
    return WorthNotingOut(len(rows), [WorthNotingItem(r.id, r.kind, _LABELS[r.kind][0], facts_text(r, {}),
        f"From: {_LABELS[r.kind][1]}", r.occurred_on) for r in rows[:limit]])


def dismiss_event(db, *, user_id, event_id, now=None) -> None:
    row = _event(db, user_id, event_id)
    if row.dismissed_at is None:
        row.dismissed_at = _utc(now)
        db.flush()


def draft_for_event(db, *, user_id, event_id) -> NoteDraft:
    row = _event(db, user_id, event_id)
    if row.kind not in _LABELS:
        raise ValueError("This event is timeline only")
    links = [NoteLinkIn("event", str(row.id))]
    if row.kind == "overlap_rising":
        title = f"Overlap rising: {row.facts['fund_a']} and {row.facts['fund_b']}"
        links.extend(NoteLinkIn("scheme", str(uuid.UUID(s))) for s in row.subject.split("/"))
    else:
        title = f"{_LABELS[row.kind][0].capitalize()}: {row.facts.get('fund', row.subject)}"
        try:
            scheme_id = uuid.UUID(row.subject)
        except ValueError:
            scheme_id = None
        if scheme_id is not None and db.get(Scheme, scheme_id) is not None:
            links.append(NoteLinkIn("scheme", str(scheme_id)))
    text = facts_text(row, {})
    body = validate_doc({"type": "doc", "content": [
        {"type": "factsBlock", "attrs": {"title": _LABELS[row.kind][0], "facts": [text]}},
        {"type": "paragraph"},
    ]})
    return NoteDraft(title[:200], "fund_note", row.member_id, links, body, row.id)


def import_journal_summary(db, import_id, result) -> ImportJournalSummary:
    record = _confirmed(db, import_id)
    first = prior_window(db, record.household_member_id, record.id) is None
    counts = {} if first else result.new_counts
    kinds = tuple(kind for kind in REAL_IMPORT_KINDS if counts.get(kind, 0) > 0)
    return ImportJournalSummary(record.household_member_id, first, sum(counts[k] for k in kinds), kinds)


def worth_noting_facts(db, user_id: uuid.UUID, now: datetime) -> list[str]:
    return [item.text for item in worth_noting(db, user_id=user_id, now=now, limit=3).items]


def send_review_due(db, now) -> int:
    today = _utc(now).astimezone(_IST).date()
    count = 0
    for note in db.scalars(select(JournalNote).where(JournalNote.deleted_at.is_(None), JournalNote.review_on <= today)):
        links = list(db.scalars(select(JournalNoteLink).where(JournalNoteLink.note_id == note.id)))
        moves = []
        for link in links:
            if link.kind == "scheme":
                from app.services.journal.links import fund_move_since

                try:
                    move = fund_move_since(db, uuid.UUID(link.target_id), note.note_date, today)
                except (ValueError, NoteNotFound):
                    continue
                moves.append({"scheme_id": link.target_id, "nav_change_pct": move.nav_change_pct,
                              "category_change_pct": move.category_change_pct})
        member_ids = [uuid.UUID(link.target_id) for link in links if link.kind == "member"]
        events = select(PortfolioEvent).where(PortfolioEvent.user_id == note.user_id,
            PortfolioEvent.occurred_on > note.note_date, PortfolioEvent.occurred_on <= today)
        if member_ids:
            events = events.where(PortfolioEvent.member_id.in_(member_ids))
        facts = {"note_id": str(note.id), "title": note.title, "review_on": note.review_on.isoformat(),
                 "link": f"/portfolio/mutual-funds/journal?note={note.id}", "fund_moves": moves,
                 "events": [facts_text(e, {}) for e in db.scalars(events) if e.kind in _LABELS]}
        if len(member_ids) == 1:
            facts["member_id"] = str(member_ids[0])
        count += notify(db, account_id=note.user_id, kind="journal_review_due", facts=facts,
            dedupe_key=f"journal_review_due:{note.id}:{note.review_on}", now=now) is not None
    return count


def welcome_history_card(db, *, import_id, now) -> str | None:
    record = _confirmed(db, import_id)
    if prior_window(db, record.household_member_id, record.id) is not None or record.statement_from_date is None:
        return None
    end = record.statement_to_date or _utc(now).astimezone(_IST).date()
    start = record.statement_from_date
    months = max(1, (end.year-start.year)*12+end.month-start.month-(end.day < start.day))
    years = months//12
    amount, unit = (years, "year") if years else (months, "month")
    member = db.get(HouseholdMember, record.household_member_id)
    return f"Your journal now shows {amount} {unit}{'s' if amount != 1 else ''} of {member.name}'s history."
