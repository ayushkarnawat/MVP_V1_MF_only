"""Asset reminder generation only. Notification delivery and commits belong to callers."""
import json
import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.models.assets import (Asset, AssetCashFlow, AssetLiability, AssetOwner,
                              AssetReminderState, GoldDetail, PropertyRecurringItem)
from app.models.metals import SgbSeries
from app.models.notifications import Notification
from app.models.user import HouseholdMember, User
from app.services.assets.liabilities import latest_balance
from app.services.gold import redemption
from app.services.gold.redemption import RedemptionProposal
from app.services.gold.sgb_schedule import add_months, interest_dates
from app.services.notifications.rules import _utc
from app.services.notifications.service import notify
from app.services.real_estate.value_feed import latest_on
from app.services.settings import get_setting

IST = ZoneInfo('Asia/Kolkata')
KINDS = ('sgb_maturity', 'asset_value_stale', 'rent_renewal', 'loan_balance_stale')
logger = logging.getLogger(__name__)


@dataclass
class Counts:
    accounts_checked: int = 0
    prompts_created: int = 0
    digests_created: int = 0
    accounts_failed: int = 0


@dataclass(frozen=True)
class _Reminder:
    asset_id: UUID
    member_id: UUID | None
    kind: str
    key: str
    due: date
    dates: tuple[str, ...]
    gold: bool = False
    ask: bool = False

    @property
    def link(self) -> str:
        return '/portfolio/gold' if self.gold else '/portfolio/real-estate'


def _owned(db: Session, user_id: UUID, asset_id: UUID) -> Asset:
    # The account lock serializes preference changes with the daily generator.
    db.execute(update(User).where(User.id == user_id).values(id=User.id))
    asset = db.scalar(select(Asset).where(Asset.id == asset_id, Asset.user_id == user_id))
    if asset is None:
        raise ValueError('Asset not found')
    return asset


def _state(db: Session, asset_id: UUID, kind: str) -> AssetReminderState | None:
    return db.scalar(select(AssetReminderState).where(
        AssetReminderState.asset_id == asset_id, AssetReminderState.kind == kind))


def _put(db: Session, asset: Asset, kind: str, value: date | None) -> None:
    row = _state(db, asset.id, kind)
    if row is None:
        row = AssetReminderState(user_id=asset.user_id, asset_id=asset.id, kind=kind)
        db.add(row)
    row.value_date = value
    db.flush()


def snooze(db: Session, user_id: UUID, asset_id: UUID, until: date) -> None:
    _put(db, _owned(db, user_id, asset_id), 'snooze', until)


def set_early_exit_opt_in(db: Session, user_id: UUID, asset_id: UUID, on: bool) -> None:
    asset = _owned(db, user_id, asset_id)
    detail = db.get(GoldDetail, asset_id)
    if detail is None or detail.gold_type != 'sgb':
        raise ValueError('An SGB holding is required')
    if on:
        _put(db, asset, 'sgb_early_exit_opt_in', None)
    else:
        row = _state(db, asset_id, 'sgb_early_exit_opt_in')
        if row is not None:
            db.delete(row)
            db.flush()


def mark_redemption_answered(db: Session, user_id: UUID, asset_id: UUID) -> None:
    _owned(db, user_id, asset_id)
    row = _state(db, asset_id, 'redemption_asked')
    if row is None:
        raise ValueError('Redemption has not been asked')
    row.value_date = None
    db.flush()


def pending_default_confirmations(db: Session, on: date) -> list[RedemptionProposal]:
    result = []
    for state in db.scalars(select(AssetReminderState).join(Asset, Asset.id == AssetReminderState.asset_id).where(
            AssetReminderState.kind == 'redemption_asked', AssetReminderState.value_date <= on - timedelta(days=30),
            Asset.status == 'active').order_by(AssetReminderState.asset_id)):
        answered = db.scalar(select(AssetCashFlow.id).where(AssetCashFlow.asset_id == state.asset_id,
                             AssetCashFlow.kind == 'redemption').limit(1))
        if answered is None:
            proposal = redemption.propose(db, state.asset_id, proposed_on=state.value_date)
            if proposal is not None and proposal.default_confirmed_on(on):
                result.append(proposal)
    return result


def _cycle(anchor: date, initial: int, repeat: int, on: date) -> date | None:
    due = add_months(anchor, max(1, initial))
    if due > on:
        return None
    months = (on.year - due.year) * 12 + on.month - due.month
    cycle = max(0, months // max(1, repeat))
    current = add_months(anchor, max(1, initial) + cycle * max(1, repeat))
    if current > on:
        cycle -= 1
    return add_months(anchor, max(1, initial) + cycle * max(1, repeat))


def _candidates(db: Session, user_id: UUID, on: date, *, digest: bool) -> list[_Reminder]:
    result = []
    previous_month = add_months(on.replace(day=1), -1)
    from app.services.assets.flag_gate import enabled_classes
    switched_on = enabled_classes(db, user_id)  # flag-off class: no reminders
    lead = max(0, get_setting(db, 'reminders.sgb_maturity_days', 60, on=on))
    nudge = get_setting(db, 're.value_nudge_months', 12, on=on)
    repeat = get_setting(db, 're.reminder_repeat_months', 6, on=on)
    loan_months = get_setting(db, 'reminders.loan_balance_months', 6, on=on)
    for asset in db.scalars(select(Asset).where(Asset.user_id == user_id, Asset.status == 'active',
                                          Asset.asset_class.in_(switched_on)).order_by(Asset.id)):
        snoozed = _state(db, asset.id, 'snooze')
        if snoozed is not None and snoozed.value_date is not None and snoozed.value_date > on:
            continue
        member_id = db.scalar(select(AssetOwner.household_member_id).join(
            HouseholdMember, HouseholdMember.id == AssetOwner.household_member_id).where(
                AssetOwner.asset_id == asset.id, HouseholdMember.user_id == user_id)
            .order_by(AssetOwner.household_member_id).limit(1))

        def add(kind: str, key: str, due: date, dates: tuple[str, ...], *, ask: bool = False) -> None:
            result.append(_Reminder(asset.id, member_id, kind, key, due, dates, asset.asset_class == 'gold', ask))

        def in_window(due: date) -> bool:
            return due <= on and (on < due + timedelta(days=14) or (digest and due >= previous_month))

        if asset.asset_class == 'gold':
            detail = db.get(GoldDetail, asset.id)
            # Physical gold, including its loan, produces no reminder at all.
            if detail is None or detail.gold_type == 'physical' or detail.held_in in ('locker_home', 'bank_locker'):
                continue
            series = (db.get(SgbSeries, detail.sgb_series_id)
                      if detail.gold_type == 'sgb' and detail.sgb_series_id else None)
            if series is not None:
                due = series.maturity_date - timedelta(days=lead)
                if due <= on < series.maturity_date:
                    add('sgb_maturity', f'sgb_maturity:{asset.id}:{series.maturity_date}', due,
                        (series.maturity_date.isoformat(),))
                if _state(db, asset.id, 'sgb_early_exit_opt_in') is not None:
                    windows = [day for day in interest_dates(series.issue_date, series.maturity_date)
                               if series.first_premature_date <= day < series.maturity_date]
                    windows.append(series.first_premature_date)
                    for window in sorted(set(windows)):
                        if window - timedelta(days=lead) <= on <= window:
                            add('sgb_maturity', f'sgb_early_exit:{asset.id}:{window}', window - timedelta(days=lead),
                                (f'Early redemption window opens {window.day} {window:%b}',))
                            break
                if on >= series.maturity_date and _state(db, asset.id, 'redemption_asked') is None:
                    proposal = redemption.propose(db, asset.id, proposed_on=on)
                    if proposal is not None:
                        add('sgb_maturity', f'sgb_redemption_ask:{asset.id}', proposal.redemption_date,
                            (f'Did you still hold this bond on {proposal.redemption_date.isoformat()}?',), ask=True)
        else:
            valuation = latest_on(db, asset, on)
            if valuation is not None:
                due = _cycle(valuation.as_of, nudge, repeat, on)
                if due is not None and in_window(due):
                    add('asset_value_stale', f'asset_value_stale:{asset.id}:{due}', due, (due.isoformat(),))
            for item in db.scalars(select(PropertyRecurringItem).where(
                    PropertyRecurringItem.asset_id == asset.id, PropertyRecurringItem.kind == 'rent',
                    PropertyRecurringItem.from_date <= on)):
                due = _cycle(item.from_date, item.renewal_months, item.renewal_months, on)
                if due is not None and (item.to_date is None or on <= item.to_date):
                    add('rent_renewal', f'rent_renewal:{item.id}:{due}', due, (due.isoformat(),))
        for loan in db.scalars(select(AssetLiability).where(AssetLiability.asset_id == asset.id,
                                                          or_(AssetLiability.closed_on.is_(None), AssetLiability.closed_on > on))):
            balance = latest_balance(db, loan.id, on)
            if balance is not None and balance.outstanding > 0:
                due = _cycle(balance.as_on, loan_months, loan_months, on)
                if due is not None:
                    add('loan_balance_stale', f'loan_balance_stale:{loan.id}:{due}', due, (due.isoformat(),))
    return sorted(result, key=lambda item: (KINDS.index(item.kind), not item.ask, item.due, item.key))


def _send_account(db: Session, user_id: UUID, now: datetime) -> tuple[int, int]:
    db.execute(update(User).where(User.id == user_id).values(id=User.id))
    on = now.astimezone(IST).date()
    rows = list(db.scalars(select(Notification).where(Notification.account_id == user_id,
                                                      Notification.kind.in_(KINDS))))
    sent = {row.dedupe_key for row in rows}
    for row in rows:
        if row.dedupe_key.startswith('asset_digest:'):
            sent.update(json.loads(row.dedupe_key.split('|', 1)[1]))
    digest_prefix = f'asset_digest:{on:%Y-%m}|'
    is_digest = on.day == 1
    candidates = [item for item in _candidates(db, user_id, on, digest=is_digest) if item.key not in sent]
    if not candidates:
        return 0, 0
    if is_digest:
        if any(row.dedupe_key.startswith(digest_prefix) for row in rows):
            return 0, 0
        chosen = candidates
        key = digest_prefix + json.dumps([item.key for item in chosen], separators=(',', ':'))
    else:
        count = sum(not row.facts.get('digest', False) and now - timedelta(days=7) < _utc(row.created_at) <= now
                    for row in rows)
        if count >= max(0, get_setting(db, 'reminders.family_weekly_cap', 1, on=on)):
            return 0, 0
        chosen = candidates[:1]
        key = chosen[0].key
    first = chosen[0]
    facts = {'member_id': str(first.member_id) if first.member_id else None,
             'link': first.link, 'dates': [text for item in chosen for text in item.dates], 'count': len(chosen)}
    if is_digest:
        facts['digest'] = True
    notice = notify(db, account_id=user_id, kind=first.kind, facts=facts, dedupe_key=key, now=now)
    if notice is None:
        return 0, 0
    for item in chosen:
        if item.ask:
            _put(db, db.get(Asset, item.asset_id), 'redemption_asked', on)
    return (0, 1) if is_digest else (1, 0)


def run_daily(db: Session, now: datetime) -> Counts:
    now = _utc(now)
    counts = Counts()
    accounts = list(db.scalars(select(User.id).join(Asset, Asset.user_id == User.id).where(
        Asset.status == 'active', User.pending_deletion.is_(False)).distinct().order_by(User.id)))
    # SQLite needs a real outer transaction before a SAVEPOINT, like notify().
    connection = db.connection()
    if connection.dialect.name == 'sqlite' and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql('BEGIN')
    for account_id in accounts:
        counts.accounts_checked += 1
        try:
            with db.begin_nested():
                prompts, digests = _send_account(db, account_id, now)
            counts.prompts_created += prompts
            counts.digests_created += digests
        except Exception as exc:
            counts.accounts_failed += 1
            logger.warning('ASSET_REMINDER_ALERT error=%s', type(exc).__name__)
    return counts
