"""Mira watches: user-defined alerts evaluated via existing skills."""
import asyncio
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import Relationship
from app.models.mira import MiraWatch, UserReminder
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.home.context import load_home_inputs
from app.services.home.wealth import build_wealth_series
from app.services.mira.dates import day_ist, today_ist
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day, show
from app.services.mira.run import run_plan
from app.services.mira.schemas import Lang
from app.services.mira.skills.base import MemberIn, SkillContext
from app.services.mira.skills.portfolio import pack_scope
from app.services.mira.skills.shared import stored_holdings
from app.services.mira.status import load_status
from app.services.mira.templates import say, sentences
from app.services.notifications.service import notify
from app.services.reminders_personal import advance as advance_reminder
from app.services.tax.whatif_exit_load import exit_load_for

WATCH_KINDS: dict[str, dict] = {
    'family_value': {
        'skill_key': 'portfolio.total_value',
        'figure_key': 'total',
        'unit': 'inr',
        'ops': frozenset({'gt', 'gte', 'lt', 'lte'}),
        'needs_member': False,
        'needs_fund': False,
        'needs_sector': False,
    },
    'fund_value': {
        'skill_key': 'portfolio.holdings',
        'figure_key': 'holding_value',
        'unit': 'inr',
        'ops': frozenset({'gt', 'gte', 'lt', 'lte'}),
        'needs_member': False,
        'needs_fund': True,
        'needs_sector': False,
    },
    'day_change': {
        'skill_key': 'portfolio.benchmark_gap',
        'figure_key': 'portfolio_period_pct',
        'unit': 'pct',
        'ops': frozenset({'move'}),
        'needs_member': False,
        'needs_fund': False,
        'needs_sector': False,
    },
    'sector_share': {
        'skill_key': 'overlap.sector',
        'figure_key': 'sector_share',
        'unit': 'pct',
        'ops': frozenset({'gt', 'gte', 'lt', 'lte'}),
        'needs_member': False,
        'needs_fund': False,
        'needs_sector': True,
    },
    'exit_load': {
        'skill_key': 'costs.exit_load_today',
        'figure_key': 'exit_load',
        'unit': 'inr',
        'ops': frozenset({'load_ends'}),
        'needs_member': True,
        'needs_fund': True,
        'needs_sector': False,
    },
}

_SKILL_TO_KIND: dict[str, str] = {spec['skill_key']: kind for kind, spec in WATCH_KINDS.items()}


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


def _begin_nested(db: Session):
    connection = db.connection()
    if connection.dialect.name == 'sqlite':
        driver = connection.connection.driver_connection
        if isinstance(driver, sqlite3.Connection) and not driver.in_transaction:
            connection.exec_driver_sql('BEGIN')
    return db.begin_nested()


def _parse_value(value, unit: str, language: Lang = 'en') -> str:
    if isinstance(value, (bool, float)) or value is None:
        raise MiraError('failed', language)
    if isinstance(value, str):
        cleaned = value.strip().replace(',', '').replace(' ', '')
        if cleaned.startswith('₹'):
            cleaned = cleaned[1:]
        if unit == 'pct' and cleaned.endswith('%'):
            cleaned = cleaned[:-1]
    else:
        cleaned = str(value)
    if not cleaned:
        raise MiraError('failed', language)
    try:
        parsed = Decimal(cleaned)
    except (InvalidOperation, ValueError):
        raise MiraError('failed', language) from None
    if not parsed.is_finite() or parsed <= 0:
        raise MiraError('failed', language)
    if unit == 'pct' and parsed > Decimal('100'):
        raise MiraError('failed', language)
    return str(parsed)


def _validate_condition_for_kind(kind: str, condition: dict, language: Lang = 'en') -> dict:
    if not isinstance(condition, dict) or kind not in WATCH_KINDS:
        raise MiraError('failed', language)
    spec = WATCH_KINDS[kind]
    op = condition.get('op')
    if op not in spec['ops']:
        raise MiraError('failed', language)
    val_str = '0' if op == 'load_ends' else _parse_value(condition.get('value'), spec['unit'], language)
    return {'key': spec['figure_key'], 'op': op, 'value': val_str}


def create(db: Session, *, user_id: UUID, member_id: UUID | None, kind: str,
           inputs: dict | None, value, op: str = 'gt', now: datetime) -> MiraWatch:
    """Create a watch without committing."""
    if kind not in WATCH_KINDS:
        raise MiraError('failed')
    spec = WATCH_KINDS[kind]
    if op not in spec['ops']:
        raise MiraError('failed')
    user = db.get(User, user_id)
    if user is None:
        raise MiraError('not_found')
    if member_id is not None:
        try:
            member = require_member(db, user_id, member_id)
        except (HTTPException, ValueError):
            raise MiraError('not_found') from None
        if member.relationship == Relationship.CHILD:
            raise MiraError('not_found')
    elif spec['needs_member']:
        raise MiraError('failed')

    raw_inputs = dict(inputs or {})
    clean_inputs: dict = {}
    if spec['needs_fund']:
        try:
            fund_uuid = UUID(str(raw_inputs.get('fund', '')))
        except (ValueError, TypeError):
            raise MiraError('failed') from None
        scheme = db.get(Scheme, fund_uuid)
        if scheme is None:
            raise MiraError('not_found')
        ctx = _skill_context(db, user, member_id, now)
        scope = pack_scope(ctx, MemberIn(member_id=member_id))
        holdings = stored_holdings(ctx, scope)
        if not any(h.scheme_id == str(scheme.id) for h in holdings):
            raise MiraError('not_found')
        if kind == 'exit_load' and exit_load_for(db, scheme.id, day_ist(now)) is None:
            raise MiraError('failed')
        clean_inputs = {'fund': str(scheme.id)}
    elif spec['needs_sector']:
        sector = raw_inputs.get('sector')
        if not isinstance(sector, str) or not sector.strip():
            raise MiraError('failed')
        clean_inputs = {'sector': sector.strip()}

    val_str = '0' if op == 'load_ends' else _parse_value(value, spec['unit'])
    row = MiraWatch(
        user_id=user_id,
        member_id=member_id,
        skill_key=spec['skill_key'],
        inputs=clean_inputs,
        condition={'key': spec['figure_key'], 'op': op, 'value': val_str},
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


def _scheme_name(db: Session, fund_id: str | None) -> str:
    if not fund_id:
        return ''
    try:
        scheme = db.get(Scheme, UUID(str(fund_id)))
        return scheme.name if scheme is not None else ''
    except (ValueError, TypeError):
        return ''


def _format_watch(db: Session, row: MiraWatch, language: Lang) -> WatchItem:
    kind = _SKILL_TO_KIND.get(row.skill_key, row.skill_key)
    spec = WATCH_KINDS.get(kind, {})
    fund_name = _scheme_name(db, (row.inputs or {}).get('fund')) if spec.get('needs_fund') else ''
    sector_name = str((row.inputs or {}).get('sector', ''))
    label = _template(f'watch.label.{kind}', language, fund=fund_name, sector=sector_name)

    op = row.condition.get('op', 'gt')
    if op == 'load_ends':
        cond_text = _template('watch.condition.load_ends', language)
    else:
        unit = spec.get('unit', 'inr')
        raw_val = str(row.condition.get('value', '0'))
        try:
            shown_val = show(Decimal(raw_val), unit, language)
        except (InvalidOperation, ValueError):
            shown_val = raw_val
        cond_text = _template(f'watch.condition.{op}', language, value=shown_val)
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
        cond_text = _template('reminder.repeat.none', language, date=when)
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
    return [*(_format_watch(db, w, language) for w in watches), *(_format_reminder(r, language) for r in reminders)]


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
            watch_kind = _SKILL_TO_KIND.get(row.skill_key, '')
            row.condition = _validate_condition_for_kind(watch_kind, condition, language)
            row.last_fired_at = None
            row.inputs = {k: v for k, v in row.inputs.items() if k != '_last_fired_price_day'}
        db.flush()
        return _format_watch(db, row, language)
    row = db.scalar(select(UserReminder).where(UserReminder.id == key, UserReminder.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    if active is True:
        today = today_ist()
        if row.repeat is None and row.next_on < today:
            row.active = False
            db.flush()
            raise MiraError('failed', language)
        # Only one that was off and is behind: one due today must still go out tonight.
        if not row.active and row.repeat is not None and row.next_on < today:
            advance_reminder(row, today)
        row.active = True
    elif active is False:
        row.active = False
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
    if op in ('gt', 'move'):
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
            .where(HouseholdMember.user_id == user.id, HouseholdMember.relationship.is_distinct_from(Relationship.CHILD))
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
    """Check one watch, fire at most once until condition clears. Returns True if notified."""
    user = db.get(User, watch.user_id)
    if user is None:
        return False
    status = load_status(db, user)
    if not status.enabled or status.consent['mira'] is None:
        return False

    ctx = _skill_context(db, user, watch.member_id, now)
    kind = _SKILL_TO_KIND.get(watch.skill_key, '')

    if kind == 'fund_value':
        scope = pack_scope(ctx, MemberIn(member_id=watch.member_id))
        fund_id = str((watch.inputs or {}).get('fund', ''))
        holdings = [h for h in stored_holdings(ctx, scope) if h.scheme_id == fund_id]
        watch.last_checked_at = now
        if not holdings or any(h.current_value is None for h in holdings):
            return False
        actual = sum((Decimal(h.current_value) for h in holdings), Decimal('0'))
        unit = 'inr'
    elif kind == 'exit_load':
        scope = pack_scope(ctx, MemberIn(member_id=watch.member_id))
        fund_id = str((watch.inputs or {}).get('fund', ''))
        holdings = [h for h in stored_holdings(ctx, scope) if h.scheme_id == fund_id]
        watch.last_checked_at = now
        if not holdings or any(h.current_value is None for h in holdings):
            return False
        total_value = sum((Decimal(h.current_value) for h in holdings), Decimal('0'))
        if total_value <= 0:
            return False
        params = {'fund': fund_id, 'amount': str(total_value)}
        if watch.member_id is not None:
            params['member_id'] = str(watch.member_id)
        results = run_plan(ctx, [('costs.exit_load_today', params)])
        fig = _extract_figure(results[0], 'exit_load') if results else None
        if fig is None:
            return False
        actual = Decimal(str(fig.value))
        unit = 'inr'
    elif kind == 'day_change':
        # Home's own change over one day, without its benchmark: a missing index must not silence the watch.
        scope = pack_scope(ctx, MemberIn(member_id=watch.member_id))
        inputs = asyncio.run(load_home_inputs(db, scope, ctx.today, nav_start=ctx.today - timedelta(days=400)))
        page = build_wealth_series(db, scope, inputs, today=ctx.today, period='1D')
        watch.last_checked_at = now
        if page.change_pct is None or inputs.not_counted:
            return False
        actual, unit = abs(Decimal(page.change_pct)), 'pct'
    else:
        params = dict(watch.inputs or {})
        if watch.member_id is not None:
            params.setdefault('member_id', str(watch.member_id))
        results = run_plan(ctx, [(watch.skill_key, params)])
        watch.last_checked_at = now
        if not results:
            return False
        fig = _extract_figure(results[0], watch.condition.get('key', ''))
        # A total without every fund in it is too low: a "below" watch would go off for nothing.
        if fig is None or kind == 'family_value' and results[0].missing:
            return False
        try:
            actual = Decimal(str(fig.value))
        except (InvalidOperation, ValueError):
            return False
        unit = fig.unit

    op = watch.condition.get('op', 'gt')
    if op == 'load_ends':
        matched = actual == Decimal('0')
    else:
        try:
            target = Decimal(str(watch.condition.get('value', '')))
        except (InvalidOperation, ValueError):
            return False
        matched = _compare(actual, op, target)

    price_day = inputs.nav_as_of.isoformat() if kind == 'day_change' and inputs.nav_as_of else None
    if not matched:
        if op != 'move':
            watch.last_fired_at = None
        return False
    if op == 'move':
        if price_day is None or (watch.inputs or {}).get('_last_fired_price_day') == price_day:
            return False
    elif watch.last_fired_at is not None:
        return False

    formatted_item = _format_watch(db, watch, ctx.language)
    text = say('watch.fired', ctx.language, condition=formatted_item.condition,
               value=show(actual, unit, ctx.language))
    today = day_ist(now)
    created = notify(
        db,
        account_id=watch.user_id,
        kind='mira_watch',
        facts={'text': text, 'link': '/mira'},
        dedupe_key=f'mira_watch:{watch.id}:{price_day if op == "move" else today.isoformat()}',
        now=now,
    )
    if created is not None:
        watch.last_fired_at = now
        if op == 'move':
            watch.inputs = {**(watch.inputs or {}), '_last_fired_price_day': price_day}
        return True
    return False


def run_due_watches(db: Session, now: datetime, *, stop_check=None) -> int:
    """Evaluate all active watches and return the count of notifications sent."""
    ids = list(db.scalars(select(MiraWatch.id).where(MiraWatch.active.is_(True)).order_by(MiraWatch.id.asc())))
    fired = 0
    for key in ids:
        if stop_check is not None and stop_check():
            break
        kind = 'watch'
        try:
            row = db.scalar(select(MiraWatch).where(MiraWatch.id == key, MiraWatch.active.is_(True))
                            .with_for_update(skip_locked=True).execution_options(populate_existing=True))
            if row is None:
                db.commit()
                continue
            kind = _SKILL_TO_KIND.get(row.skill_key, row.skill_key)
            with _begin_nested(db):
                notified = evaluate_watch(db, row, now)
            db.commit()
            fired += int(notified)
        except Exception as exc:  # noqa: BLE001 - one broken watch must not stop the rest
            try:
                if db.is_active:
                    db.commit()
                else:
                    db.rollback()
            except Exception:
                db.rollback()
            record_degraded('mira', 'watch_failed', kind, type(exc).__name__)
    db.flush()
    return fired
