"""Suggestion dataclasses, persistence (add + flush only), Journal note quote, and monthly check_later."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from statistics import median
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.journal import JournalNote, JournalNoteLink
from app.models.mira import MiraSuggestion
from app.models.reference import NavHistory, Scheme
from app.models.user import User
from app.services.analytics.scheme_universe import canonical_category
from app.services.mira.money_text import day
from app.services.mira.schemas import Block, Lang, QuoteBlock
from app.services.mira.status import load_status

RULE_VERSION = 's1'
_ZERO = Decimal('0')


@dataclass(frozen=True)
class Reason:
    key: str
    slots: dict[str, str]


@dataclass(frozen=True)
class Pick:
    kind: Literal['fund', 'repay_loan', 'none']
    scheme_id: UUID | None
    name: str
    reasons: tuple[Reason, ...]
    risks: tuple[Reason, ...]
    tax: Decimal | None
    exit_load: Decimal | None
    score: Decimal | None
    score_as_of: date | None


@dataclass(frozen=True)
class Suggestion:
    kind: Literal['buy', 'stop']
    picks: tuple[Pick, ...]
    chosen: int | None
    amount: Decimal | None
    rule_version: str
    note: QuoteBlock | None
    blocks: tuple[Block, ...]


def _serialize_reasons(items: Iterable[Reason | dict]) -> list[dict]:
    serialized: list[dict] = []
    for item in items:
        if isinstance(item, Reason):
            serialized.append({'key': item.key, 'slots': {str(k): str(v) for k, v in item.slots.items()}})
        else:
            serialized.append({
                'key': str(item['key']),
                'slots': {str(k): str(v) for k, v in (item.get('slots') or {}).items()},
            })
    return serialized


def record_suggestion(
    db: Session,
    user_id: UUID,
    *,
    kind: Literal['buy', 'stop'],
    scheme_id: UUID | None,
    amount: Decimal | None,
    reasons: Iterable[Reason | dict],
    risks: Iterable[Reason | dict],
    rule_version: str = RULE_VERSION,
    score_as_of: date | None = None,
    created_at: datetime | None = None,
) -> MiraSuggestion:
    """Persist a suggestion in the current transaction (add + flush, never commit)."""
    row = MiraSuggestion(
        user_id=user_id,
        kind=kind,
        scheme_id=scheme_id,
        amount=amount,
        reasons_json=_serialize_reasons(reasons),
        risks_json=_serialize_reasons(risks),
        rule_version=rule_version,
        score_as_of=score_as_of,
        **({'created_at': created_at} if created_at is not None else {}),
    )
    db.add(row)
    db.flush()
    return row


def journal_note_for_scheme(
    db: Session,
    user: User,
    scheme_id: UUID,
    language: Lang,
) -> QuoteBlock | None:
    """Return the newest Journal note linked to `scheme_id` as a QuoteBlock, only with `mira_journal` consent."""
    status = load_status(db, user)
    if status.consent.get('mira_journal') is None:
        return None
    note = db.scalar(
        select(JournalNote)
        .join(JournalNoteLink, JournalNoteLink.note_id == JournalNote.id)
        .where(
            JournalNote.user_id == user.id,
            JournalNote.deleted_at.is_(None),
            JournalNoteLink.kind == 'scheme',
            JournalNoteLink.target_id == str(scheme_id),
        )
        .order_by(JournalNote.note_date.desc(), JournalNote.created_at.desc(), JournalNote.id.desc())
        .limit(1)
    )
    if note is None:
        return None
    text = note.body_text.strip() or note.title.strip()
    if not text:
        return None
    when = day(note.note_date, language, year=True)
    return QuoteBlock(
        type='quote',
        kind='note',
        text=text,
        small=when,
        plain=text,
    )


def _nav_on_or_before(db: Session, scheme_id: UUID, on: date) -> Decimal | None:
    return db.scalar(
        select(NavHistory.nav)
        .where(NavHistory.scheme_id == scheme_id, NavHistory.date <= on)
        .order_by(NavHistory.date.desc())
        .limit(1)
    )


def _simple_return_pct(db: Session, scheme_id: UUID, start: date, end: date) -> Decimal | None:
    v0 = _nav_on_or_before(db, scheme_id, start)
    v1 = _nav_on_or_before(db, scheme_id, end)
    if v0 is None or v1 is None or v0 <= _ZERO or v1 <= _ZERO:
        return None
    return ((v1 / v0) - Decimal('1')) * Decimal('100')


def _category_middle_since(db: Session, scheme: Scheme, start: date, end: date) -> Decimal | None:
    category = canonical_category(scheme.sebi_category)
    plan_type = scheme.plan_type
    peer_ids = [
        s.id for s in db.scalars(
            select(Scheme).where(Scheme.is_active.is_(True), Scheme.option_kind == 'growth')
        ).all()
        if canonical_category(s.sebi_category) == category
        and (plan_type is None or s.plan_type == plan_type)
    ]
    returns = [r for pid in peer_ids if (r := _simple_return_pct(db, pid, start, end)) is not None]
    if not returns:
        return None
    return Decimal(str(median(returns)))


def check_later(db: Session, now: datetime) -> int:
    """Update `later_result_json` once a month for every saved suggestion older than 30 days."""
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    cutoff = now - timedelta(days=30)
    today = now.date()
    rows = db.scalars(
        select(MiraSuggestion).where(
            MiraSuggestion.created_at <= cutoff,
            MiraSuggestion.scheme_id.is_not(None),
        )
    ).all()
    updated = 0
    for row in rows:
        existing = row.later_result_json or {}
        checked_raw = existing.get('checked_on')
        if checked_raw:
            try:
                checked_date = date.fromisoformat(checked_raw)
                if (checked_date.year, checked_date.month) == (today.year, today.month):
                    continue
                if (today - checked_date).days < 28:
                    continue
            except ValueError:
                pass
        scheme = db.get(Scheme, row.scheme_id)
        if scheme is None:
            continue
        start = row.created_at.date()
        fund_ret = _simple_return_pct(db, scheme.id, start, today)
        if fund_ret is None:
            continue
        cat_ret = _category_middle_since(db, scheme, start, today)
        row.later_result_json = {
            'checked_on': today.isoformat(),
            'fund_return_pct': str(fund_ret.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
            'category_middle_pct': (
                str(cat_ret.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                if cat_ret is not None else None
            ),
        }
        updated += 1
    if updated:
        db.flush()
    return updated
