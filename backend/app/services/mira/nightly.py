"""Nightly Mira housekeeping, watches, and personal reminders (01:45–05:30 IST)."""
import logging
from datetime import datetime, time, timedelta, timezone
from typing import Callable

from sqlalchemy import delete, func, select

from app.db.session import SessionLocal
from app.models.mira import (
    MiraFeedback,
    MiraBriefing,
    MiraInvestigation,
    MiraWorldEvent,
    MiraJob,
    MiraJobStep,
    MiraMemory,
    MiraPreference,
    MiraReceipt,
    MiraSuggestion,
    MiraThread,
    MiraTurn,
    MiraUsageDaily,
)
from app.services.admin.degraded import record_degraded
from app.services.mira.dates import IST, day_ist
from app.services.mira.jobs.engine import expire_waiting
from app.services.mira.suggest_record import check_later
from app.services.mira.watches import run_due_watches
from app.services.reminders_personal import run_due_reminders

logger = logging.getLogger(__name__)

_CUTOFF_TIME = time(5, 30)


def _utc(moment: datetime) -> datetime:
    return moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)


def _ist(moment: datetime) -> datetime:
    return _utc(moment).astimezone(IST)


def _delete_threads_by_ids(db, thread_ids: list) -> int:
    if not thread_ids:
        return 0
    turns = select(MiraTurn.id).where(MiraTurn.thread_id.in_(thread_ids))
    db.execute(delete(MiraFeedback).where(MiraFeedback.turn_id.in_(turns)))
    db.execute(delete(MiraReceipt).where(MiraReceipt.turn_id.in_(turns)))
    db.execute(delete(MiraTurn).where(MiraTurn.thread_id.in_(thread_ids)))
    db.execute(delete(MiraThread).where(MiraThread.id.in_(thread_ids)))
    return len(thread_ids)


def _purge_unsaved_threads(db, now_utc: datetime) -> int:
    ids = list(
        db.scalars(
            select(MiraThread.id).where(
                MiraThread.saved.is_(False),
                MiraThread.expires_at.is_not(None),
                MiraThread.expires_at <= now_utc,
            )
        )
    )
    return _delete_threads_by_ids(db, ids)


def _purge_saved_threads(db, now_utc: datetime, *, stop_check=None) -> int:
    prefs = db.scalars(
        select(MiraPreference).where(MiraPreference.saved_chats_days.is_not(None))
    ).all()
    total = 0
    for pref in prefs:
        if stop_check is not None and stop_check():
            break
        cutoff = now_utc - timedelta(days=pref.saved_chats_days)
        ts = func.coalesce(MiraThread.last_turn_at, MiraThread.created_at)
        ids = list(
            db.scalars(
                select(MiraThread.id).where(
                    MiraThread.user_id == pref.user_id,
                    MiraThread.saved.is_(True),
                    ts < cutoff,
                )
            )
        )
        total += _delete_threads_by_ids(db, ids)
    return total


def _purge_memory_offers(db, now_utc: datetime) -> int:
    cutoff = now_utc - timedelta(hours=24)
    stale_turns = select(MiraTurn.id).where(MiraTurn.created_at < cutoff)
    res = db.execute(
        delete(MiraMemory).where(
            MiraMemory.confirmed_at.is_(None),
            (MiraMemory.source_turn_id.is_(None) | MiraMemory.source_turn_id.in_(stale_turns)),
        )
    )
    return res.rowcount or 0


def _purge_feedback(db, now_utc: datetime) -> int:
    cutoff = now_utc - timedelta(days=365)
    res = db.execute(delete(MiraFeedback).where(MiraFeedback.created_at < cutoff))
    return res.rowcount or 0


def _purge_usage(db, now_utc: datetime) -> int:
    cutoff = day_ist(now_utc) - timedelta(days=90)
    res = db.execute(delete(MiraUsageDaily).where(MiraUsageDaily.day < cutoff))
    return res.rowcount or 0


def _purge_old_jobs(db, now_utc: datetime) -> int:
    cutoff = now_utc - timedelta(days=395)
    ts = func.coalesce(MiraJob.confirmed_at, MiraJob.created_at)
    ids = list(
        db.scalars(
            select(MiraJob.id).where(
                MiraJob.status.in_(('done', 'undone', 'expired', 'failed')),
                ts < cutoff,
            )
        )
    )
    if not ids:
        return 0
    db.execute(delete(MiraJobStep).where(MiraJobStep.job_id.in_(ids)))
    db.execute(delete(MiraJob).where(MiraJob.id.in_(ids)))
    return len(ids)


def _purge_waiting_jobs(db, now_utc: datetime) -> int:
    return expire_waiting(db, now=now_utc)


def _purge_suggestions(db, now_utc: datetime) -> int:
    cutoff = now_utc - timedelta(days=365 * 5 + 1)
    res = db.execute(delete(MiraSuggestion).where(MiraSuggestion.created_at < cutoff))
    return res.rowcount or 0


def _purge_briefings(db, now_utc: datetime) -> int:
    cutoff = now_utc - timedelta(days=90)
    rows = list(db.scalars(select(MiraBriefing).order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc())))
    newest_visits = set()
    removed = []
    for row in rows:
        facts = row.facts_json or {}
        newest_visit = bool(facts.get('visit')) and row.user_id not in newest_visits
        if facts.get('visit'):
            newest_visits.add(row.user_id)
        if _utc(row.until) >= cutoff:
            continue
        silenced = (facts.get('clash') and not facts.get('undone')
                    and (row.reaction == 'both_right' or facts.get('value') == 'both_right')
                    and _utc(row.until) >= now_utc - timedelta(days=365))
        if silenced or newest_visit:
            keep = {'clash': {key: facts['clash'].get(key) for key in ('members', 'family_key')}} if silenced else {}
            if newest_visit:
                keep['visit'] = facts['visit']
            row.facts_json = keep
            row.text_encrypted, row.model = None, None
            row.reaction = 'both_right' if silenced else None
            db.execute(delete(MiraInvestigation).where(MiraInvestigation.briefing_id == row.id))
        else:
            removed.append(row.id)
    if removed:
        db.execute(delete(MiraInvestigation).where(MiraInvestigation.briefing_id.in_(removed)))
        db.execute(delete(MiraBriefing).where(MiraBriefing.id.in_(removed)))
    return len(removed)


def _purge_world_events(db, now_utc: datetime) -> int:
    res = db.execute(delete(MiraWorldEvent).where(MiraWorldEvent.starts_at < now_utc - timedelta(days=730)))
    return res.rowcount or 0


_LONG_PARTS = frozenset({'saved_threads', 'watches', 'reminders'})

_PARTS: tuple[tuple[str, Callable], ...] = (
    ('unsaved_threads', _purge_unsaved_threads),
    ('saved_threads', _purge_saved_threads),
    ('memory_offers', _purge_memory_offers),
    ('feedback', _purge_feedback),
    ('usage', _purge_usage),
    ('old_jobs', _purge_old_jobs),
    ('waiting_jobs', _purge_waiting_jobs),
    ('suggestions', _purge_suggestions),
    ('briefings', _purge_briefings),
    ('world_events', _purge_world_events),
    ('watches', run_due_watches),
    ('reminders', run_due_reminders),
    ('suggestions_later', check_later),      # last: nobody waits for it
)


def _past_cutoff(current_ist: datetime, deadline_ist: datetime) -> bool:
    return current_ist >= deadline_ist


def run_nightly(now: datetime | None = None, *, session_factory=SessionLocal,
                clock: Callable[[], datetime] | None = None) -> dict:
    """Run all Mira nightly retention, watch, and reminder tasks up to 05:30 IST."""
    start_ist = _ist(now) if now is not None else datetime.now(IST)
    now_utc = start_ist.astimezone(timezone.utc)
    deadline_ist = datetime.combine(start_ist.date(), _CUTOFF_TIME, tzinfo=IST)
    if start_ist.time() >= time(12, 0):
        deadline_ist += timedelta(days=1)
    now_fn = clock or ((lambda: start_ist) if now is not None else (lambda: datetime.now(IST)))

    counts: dict[str, int] = {}
    failed: list[str] = []
    left: list[str] = []

    for index, (name, fn) in enumerate(_PARTS):
        if _past_cutoff(_ist(now_fn()), deadline_ist):
            left = [part_name for part_name, _ in _PARTS[index:]]
            break
        cut = False

        def _stop_check() -> bool:
            nonlocal cut
            if _past_cutoff(_ist(now_fn()), deadline_ist):
                cut = True
                return True
            return False

        try:
            with session_factory() as db:
                count = fn(db, now_utc, stop_check=_stop_check) if name in _LONG_PARTS else fn(db, now_utc)
                db.commit()
            counts[name] = int(count)
            if cut:
                left = [part_name for part_name, _ in _PARTS[index:]]
                break
        except Exception as exc:  # noqa: BLE001 - one part failing must not stop the rest
            failed.append(name)
            record_degraded('mira', 'nightly_part_failed', name, type(exc).__name__)
            logger.warning('MIRA_NIGHTLY_PART_FAILED part=%s error=%s', name, type(exc).__name__)

    logger.info('MIRA_NIGHTLY counts=%s failed=%d left=%d', counts, len(failed), len(left))
    return {'counts': counts, 'failed': failed, 'left': left}
