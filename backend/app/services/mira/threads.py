"""Saved chat threads: listing, title redaction, and cascade deletion."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.mira import MiraFeedback, MiraPreference, MiraReceipt, MiraThread, MiraTurn
from app.services.import_.crypto import decrypt_bytes
from app.services.mira.errors import MiraError
from app.services.mira.redact import redact
from app.services.mira.status import _erase_threads, load_status


@dataclass(frozen=True)
class ThreadSummary:
    id: str
    title: str
    last_turn_at: str


def _language(db: Session, user) -> str:
    return load_status(db, user).language


def create_thread(db: Session, user, *, member_scope: str | None = None,
                  page_context: dict | None = None, now: datetime | None = None) -> MiraThread:
    """Create a thread respecting `saved_chats_days`: unsaved threads expire after 24 hours."""
    moment = now or datetime.now(timezone.utc)
    pref = db.get(MiraPreference, user.id)
    saved = pref is not None and pref.saved_chats_days is not None
    thread = MiraThread(
        user_id=user.id,
        member_scope=member_scope,
        page_context=page_context or {},
        saved=saved,
        created_at=moment,
        last_turn_at=moment,
        expires_at=None if saved else moment + timedelta(hours=24),
    )
    db.add(thread)
    db.flush()
    return thread


def _first_title(db: Session, user_id: UUID, thread_id: UUID) -> str:
    turns = db.scalars(
        select(MiraTurn)
        .where(MiraTurn.thread_id == thread_id, MiraTurn.user_id == user_id)
        .order_by(MiraTurn.created_at.asc(), MiraTurn.id.asc())
    ).all()
    for turn in turns:
        if not turn.question_encrypted:
            continue
        question = decrypt_bytes(turn.question_encrypted).decode()
        cleaned = redact(question).strip()
        if cleaned:
            return cleaned[:60]
    return ''


def list_threads(db: Session, user) -> list[ThreadSummary]:
    """Return saved threads for `user`, newest first, with redacted titles."""
    order_col = func.coalesce(MiraThread.last_turn_at, MiraThread.created_at)
    rows = db.scalars(
        select(MiraThread)
        .where(MiraThread.user_id == user.id, MiraThread.saved.is_(True))
        .order_by(order_col.desc(), MiraThread.id.desc())
    ).all()
    return [
        ThreadSummary(
            id=str(row.id),
            title=_first_title(db, user.id, row.id),
            last_turn_at=(row.last_turn_at or row.created_at).isoformat(),
        )
        for row in rows
    ]


def delete_thread(db: Session, user, thread_id: str | UUID) -> None:
    """Delete one thread and its turns, receipts, and feedback."""
    language = _language(db, user)
    try:
        key = UUID(str(thread_id))
    except (ValueError, TypeError):
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraThread).where(MiraThread.id == key, MiraThread.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    turns = select(MiraTurn.id).where(MiraTurn.thread_id == row.id, MiraTurn.user_id == user.id)
    db.execute(delete(MiraFeedback).where(MiraFeedback.turn_id.in_(turns)))
    db.execute(delete(MiraReceipt).where(MiraReceipt.turn_id.in_(turns), MiraReceipt.user_id == user.id))
    db.execute(delete(MiraTurn).where(MiraTurn.thread_id == row.id, MiraTurn.user_id == user.id))
    db.execute(delete(MiraThread).where(MiraThread.id == row.id, MiraThread.user_id == user.id))
    db.flush()


def delete_all_threads(db: Session, user) -> None:
    """Delete all threads, turns, receipts, and feedback for `user`."""
    _erase_threads(db, user)
    db.flush()
