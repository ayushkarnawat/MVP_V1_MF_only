"""Three limits: 500 characters a question, 60 questions a day, one question at a time per person.

The app runs more than one worker, so the "one at a time" mark is a time in the person's row, never a lock in memory.
A question that crashed leaves the mark behind; after LOCK_SECONDS it no longer counts.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.dialects import postgresql, sqlite

from app.models.mira import MiraPreference, MiraUsageDaily
from app.services.mira.dates import day_ist
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Lang
from app.services.settings import get_setting

DAILY_QUESTIONS = 60
MAX_CHARACTERS = 500
LOCK_SECONDS = 60


def _insert(db, table):
    return (postgresql if db.get_bind().dialect.name == 'postgresql' else sqlite).insert(table)


def check_length(text: str, language: Lang, db=None) -> None:
    limit = get_setting(db, 'mira.characters', MAX_CHARACTERS) if db is not None else MAX_CHARACTERS
    if len(text) > limit:
        raise MiraError('too_long', language)


def take_turn(db, user, now: datetime, language: Lang = 'en') -> datetime:
    """Counts the question and marks the person busy. The caller commits at once, then answers, then calls `end_turn`
    with the time returned here. Raises `limit_reached` or `busy`; then nothing is counted."""
    db.execute(_insert(db, MiraPreference).values(user_id=user.id).on_conflict_do_nothing(index_elements=['user_id']))
    # The row lock puts two workers one behind the other (Postgres; SQLite has one writer anyway).
    busy_until = db.scalar(select(MiraPreference.busy_until).where(MiraPreference.user_id == user.id).with_for_update())
    if busy_until is not None and busy_until.tzinfo is None:   # SQLite gives the time back without its zone
        busy_until = busy_until.replace(tzinfo=timezone.utc)
    if busy_until is not None and busy_until > now:
        raise MiraError('busy', language)
    day = day_ist(now)
    daily_limit = get_setting(db, 'mira.questions_a_day', DAILY_QUESTIONS, on=day)
    db.execute(_insert(db, MiraUsageDaily).values(user_id=user.id, day=day).on_conflict_do_nothing(index_elements=['user_id', 'day']))
    counted = db.execute(update(MiraUsageDaily).where(
        MiraUsageDaily.user_id == user.id, MiraUsageDaily.day == day, MiraUsageDaily.questions < daily_limit)
        .values(questions=MiraUsageDaily.questions + 1), execution_options={'synchronize_session': 'fetch'})
    if counted.rowcount != 1:
        raise MiraError('limit_reached', language)
    until = now + timedelta(seconds=LOCK_SECONDS)
    db.execute(update(MiraPreference).where(MiraPreference.user_id == user.id).values(busy_until=until),
               execution_options={'synchronize_session': 'fetch'})
    return until


def end_turn(db, user, until: datetime) -> None:
    """Takes away only its own mark: a slow old question must not free the lock of a newer one."""
    db.execute(update(MiraPreference).where(MiraPreference.user_id == user.id, MiraPreference.busy_until == until)
               .values(busy_until=None), execution_options={'synchronize_session': 'fetch'})
