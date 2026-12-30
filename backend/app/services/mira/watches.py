"""Mira watches: user-defined alerts evaluated via existing skills."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import Relationship
from app.models.mira import MiraWatch, UserReminder
from app.models.user import HouseholdMember, User
from app.services.dashboard.member_details import require_member
from app.services.mira.dates import day_ist
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day, show
from app.services.mira.run import run_plan
from app.services.mira.schemas import Lang
from app.services.mira.skills.base import SkillContext
from app.services.mira.status import load_status
from app.services.mira.templates import say, sentences
from app.services.notifications.service import notify

WATCHABLE_SKILLS = frozenset({
    'portfolio.total_value',
    'portfolio.change_explained',
    'overlap.sector',
    'costs.exit_load_today',
})
ALLOWED_OPS = frozenset({'gt', 'gte', 'lt', 'lte', 'eq'})


@dataclass(frozen=True)
class WatchItem:
    id: str
    label: str
    condition: str
    active: bool
    last_fired_at: str | None


def _template(key: str, language: Lang, **slots) -> str:
    entry = sentences().get(key)
    if entry and language in entry:
        return entry[language][0].format(**slots)
    return key


def _validate_condition(condition: dict, language: Lang = 'en') -> dict:
    if not isinstance(condition, dict):
        raise MiraError('failed', language)
    key = condition.get('key')
    op = condition.get('op')
    value = condition.get('value')
    if not isinstance(key, str) or not key or op not in ALLOWED_OPS or value is None:
        raise MiraError('failed', language)
    return {'key': key, 'op': op, 'value': str(value)}


def create(db: Session, *, user_id: UUID, member_id: UUID | None, skill_key: str,
           inputs: dict, condition: dict, now: datetime) -> MiraWatch:
    """Create a watch without committing."""
    if member_id is not None:
        try:
            require_member(db, user_id, member_id)
        except (HTTPException, ValueError):
            raise MiraError('not_found') from None
    if skill_key not in WATCHABLE_SKILLS:
        raise MiraError('not_found')
    clean_cond = _validate_condition(condition)
    row = MiraWatch(
        user_id=user_id,
        member_id=member_id,
        skill_key=skill_key,
        inputs=dict(inputs or {}),
        condition=clean_cond,
        active=True,
    )
    db.add(row)
    db.flush()
    return row


def remove(db: Session, *, user_id: UUID, watch_id: str | UUID) -> None:
    """Delete an owned watch without committing."""
    try:
        key = UUID(str(watch_id))
    except (ValueError, TypeError):
        raise MiraError('not_found') from None
    row = db.scalar(select(MiraWatch).where(MiraWatch.id == key, MiraWatch.user_id == user_id))
    if row is None:
        raise MiraError('not_found')
    db.delete(row)
    db.flush()


def _format_watch(row: MiraWatch, language: Lang) -> WatchItem:
    label = _template(f'watch.label.{row.skill_key}', language,
                      sector=row.inputs.get('sector', ''), fund=row.inputs.get('fund', ''))
    op = row.condition.get('op', 'eq')
    val = str(row.condition.get('value', ''))
    cond_text = _template(f'watch.condition.{op}', language, value=val)
    return WatchItem(
        id=f'w-{row.id}',
        label=label,
        condition=cond_text,
        active=row.active,
        last_fired_at=row.last_fired_at.isoformat() if row.last_fired_at else None,
    )


def _format_reminder(row: UserReminder, language: Lang) -> WatchItem:
    when = day(row.next_on, language)
    if row.repeat:
        base = row.repeat.split(':', 1)[0]
        cond_text = _template(f'reminder.repeat.{base}', language, date=when)
    else:
        cond_text = when
    return WatchItem(
        id=f'r-{row.id}',
        label=row.title,
        condition=cond_text,
        active=row.active,
        last_fired_at=None,
    )


def list_all(db: Session, user) -> list[WatchItem]:
    """Return both watches (`w-...`) and personal reminders (`r-...`) for `user`."""
    language = load_status(db, user).language
    watches = db.scalars(select(MiraWatch).where(MiraWatch.user_id == user.id).order_by(MiraWatch.id.asc())).all()
    reminders = db.scalars(
        select(UserReminder).where(UserReminder.user_id == user.id).order_by(UserReminder.next_on.asc(), UserReminder.id.asc())
    ).all()
    return [*(_format_watch(w, language) for w in watches), *(_format_reminder(r, language) for r in reminders)]


def _parse_prefixed_id(item_id: str, language: Lang) -> tuple[str, UUID]:
    if not isinstance(item_id, str) or len(item_id) < 3 or item_id[1] != '-' or item_id[0] not in ('w', 'r'):
        raise MiraError('not_found', language)
    try:
        return item_id[0], UUID(item_id[2:])
    except ValueError:
        raise MiraError('not_found', language) from None


def patch_item(db: Session, user, item_id: str, *, active: bool | None = None,
               condition: dict | None = None) -> WatchItem:
    """Update a watch or reminder by prefixed id (`w-...` or `r-...`)."""
    language = load_status(db, user).language
    kind, key = _parse_prefixed_id(item_id, language)
    if kind == 'w':
        row = db.scalar(select(MiraWatch).where(MiraWatch.id == key, MiraWatch.user_id == user.id))
        if row is None:
            raise MiraError('not_found', language)
        if active is not None:
            row.active = active
        if condition is not None:
            row.condition = _validate_condition(condition, language)
        db.flush()
        return _format_watch(row, language)
    row = db.scalar(select(UserReminder).where(UserReminder.id == key, UserReminder.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    if active is not None:
        row.active = active
    db.flush()
    return _format_reminder(row, language)


def delete_item(db: Session, user, item_id: str) -> None:
    """Delete a watch or reminder by prefixed id (`w-...` or `r-...`)."""
    from app.services import reminders_personal
    language = load_status(db, user).language
    kind, key = _parse_prefixed_id(item_id, language)
    if kind == 'w':
        remove(db, user_id=user.id, watch_id=key)
    else:
        reminders_personal.remove(db, user_id=user.id, reminder_id=key)


def _compare(actual: Decimal, op: str, target: Decimal) -> bool:
    if op == 'gt':
        return actual > target
    if op == 'gte':
        return actual >= target
    if op == 'lt':
        return actual < target
    if op == 'lte':
        return actual <= target
    return actual == target


def _skill_context(db: Session, user: User, member_id: UUID | None, now: datetime) -> SkillContext:
    language = load_status(db, user).language
    if member_id is not None:
        member = require_member(db, user.id, member_id)
        member_ids = [member.id]
        label = member.name
    else:
        members = db.scalars(
            select(HouseholdMember)
            .where(HouseholdMember.user_id == user.id, HouseholdMember.relationship != Relationship.CHILD)
            .order_by(HouseholdMember.created_at, HouseholdMember.id)
        ).all()
        member_ids = [m.id for m in members]
        label = 'आपका परिवार' if language == 'hi' else 'your family'
    return SkillContext(db=db, user=user, member_ids=member_ids, member_label=label,
                        today=day_ist(now), language=language)


def _extract_figure(result, key: str):
    for fig in result.figures:
        if fig.key == key:
            return fig
    return None


def evaluate_watch(db: Session, watch: MiraWatch, now: datetime) -> bool:
    """Check one watch via `run_plan`, fire at most once until condition clears. Returns True if notified."""
    user = db.get(User, watch.user_id)
    if user is None:
        return False
    ctx = _skill_context(db, user, watch.member_id, now)
    params = dict(watch.inputs or {})
    if watch.member_id is not None:
        params.setdefault('member_id', str(watch.member_id))
    results = run_plan(ctx, [(watch.skill_key, params)])
    watch.last_checked_at = now
    if not results:
        return False
    fig = _extract_figure(results[0], watch.condition.get('key', ''))
    if fig is None:
        return False
    try:
        actual = Decimal(str(fig.value))
        target = Decimal(str(watch.condition.get('value', '')))
    except (InvalidOperation, ValueError):
        return False
    matched = _compare(actual, watch.condition.get('op', 'eq'), target)
    if not matched:
        watch.last_fired_at = None
        return False
    if watch.last_fired_at is not None:
        return False
    formatted_item = _format_watch(watch, ctx.language)
    text = say('watch.fired', ctx.language, condition=formatted_item.condition,
               value=show(fig.value, fig.unit, ctx.language))
    today = day_ist(now)
    created = notify(
        db,
        account_id=watch.user_id,
        kind='mira_watch',
        facts={'text': text, 'link': '/mira'},
        dedupe_key=f'mira_watch:{watch.id}:{today.isoformat()}',
        now=now,
    )
    if created is not None:
        watch.last_fired_at = now
        return True
    return False


def run_due_watches(db: Session, now: datetime) -> int:
    """Evaluate all active watches and return the count of notifications sent."""
    rows = db.scalars(select(MiraWatch).where(MiraWatch.active.is_(True)).order_by(MiraWatch.id.asc())).all()
    fired = 0
    for row in rows:
        try:
            if evaluate_watch(db, row, now):
                fired += 1
        except MiraError:
            row.last_checked_at = now
    db.flush()
    return fired
