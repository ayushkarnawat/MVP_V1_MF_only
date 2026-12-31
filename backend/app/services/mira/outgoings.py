"""The month calendar. SIP dates and amounts are used exactly as the SIP page returns them."""
import calendar
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import Field, field_validator
from sqlalchemy import select

from app.models.assets import Asset, AssetLiability, LiabilityBalance, PropertyRecurringItem
from app.models.enums import Relationship
from app.models.mira import MiraOutgoing
from app.models.user import HouseholdMember
from app.services.admin import degraded
from app.services.assets.owners import selected_share
from app.services.dashboard.member_details import require_member
from app.services.dashboard.sip import compute_sips_for_month
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.mira import dates, sheet
from app.services.mira.errors import MiraError
from app.services.mira.money_text import MONTHS, day, rupees
from app.services.mira.schemas import (
    Ask,
    ChartBlock,
    FigureBlock,
    Focus,
    MissingBlock,
    Next,
    NextBlock,
    Point,
    Row,
    RowsBlock,
    SentenceBlock,
    SheetAction,
    Strict,
    WideSheet,
)
from app.services.mira.status import load_status
from app.services.mira.templates.doing import TEXTS
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.real_estate.ownership import LoanOwnership, load, selected_loan_share


class OutgoingIn(Strict):
    label: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, allow_inf_nan=False)
    frequency: Literal['once', 'monthly', 'annual']
    next_date: date
    member_id: UUID | None = None
    confirmed: Literal[True]

    @field_validator('amount', mode='before')
    @classmethod
    def decimal_only(cls, value):
        if isinstance(value, (float, bool)):
            raise ValueError('Use a decimal string')
        return value


@dataclass(frozen=True)
class Item:
    on: date
    amount: Decimal
    label: str
    member_id: UUID | None
    person: str
    source: str
    note: str | None = None
    outgoing_id: UUID | None = None


@dataclass(frozen=True)
class Day:
    on: date
    total: Decimal
    people: tuple[str, ...]


@dataclass(frozen=True)
class Month:
    total: Decimal
    days: tuple[Day, ...]
    items: tuple[Item, ...]
    heavy_day: Day | None
    not_seen: str


def _members(db, user, member_id, language):
    try:
        if member_id is not None:
            member = require_member(db, user.id, UUID(str(member_id)))
            if member.relationship == Relationship.CHILD:      # a child's money is not shown yet, here as in every answer
                raise ValueError('child')
            return [member]
        members = list(db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id,
                                                                HouseholdMember.relationship.is_distinct_from(Relationship.CHILD))
                                  .order_by(HouseholdMember.created_at, HouseholdMember.id)))
        return [require_member(db, user.id, member.id) for member in members]
    except (HTTPException, ValueError):
        raise MiraError('not_found', language) from None


_RECENT_ADDS: dict[UUID, datetime] = {}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def add(db, user, body: OutgoingIn):
    if body.member_id:
        _members(db, user, body.member_id, load_status(db, user).language)
    now = _now()
    cutoff = now - timedelta(minutes=1)
    for row_id, seen_at in list(_RECENT_ADDS.items()):
        if seen_at < cutoff:
            del _RECENT_ADDS[row_id]
    existing_rows = db.scalars(
        select(MiraOutgoing).where(
            MiraOutgoing.user_id == user.id,
            MiraOutgoing.label == body.label,
            MiraOutgoing.frequency == body.frequency,
            MiraOutgoing.next_date == body.next_date,
            MiraOutgoing.member_id == body.member_id,
            MiraOutgoing.ended_on.is_(None),
        )
    ).all()
    for existing in existing_rows:
        seen_at = _RECENT_ADDS.get(existing.id)
        if seen_at is not None and seen_at >= cutoff:
            if Decimal(decrypt_bytes(existing.amount_encrypted).decode()) == body.amount:
                return existing
    row = MiraOutgoing(user_id=user.id, member_id=body.member_id, label=body.label,
        amount_encrypted=encrypt_bytes(str(body.amount).encode()), frequency=body.frequency,
        next_date=body.next_date, source='manual')
    db.add(row)
    db.flush()
    _RECENT_ADDS[row.id] = now
    return row


def remove(db, user, row_id):
    row = db.scalar(select(MiraOutgoing).where(MiraOutgoing.id == row_id, MiraOutgoing.user_id == user.id))
    if row is None:
        raise MiraError('not_found', load_status(db, user).language)
    # A second tap must not move the end: that would bring back the months in between.
    if row.ended_on is None:
        row.ended_on = dates.today_ist()
    db.flush()


def _due(anchor, target, frequency):
    if target < anchor.replace(day=1):
        return None
    if frequency == 'once':
        return anchor if (anchor.year, anchor.month) == (target.year, target.month) else None
    if frequency == 'annual' and anchor.month != target.month:
        return None
    return target.replace(day=min(anchor.day, calendar.monthrange(target.year, target.month)[1]))


def _asset_items(db, user, members, target, incomplete):
    ids = [m.id for m in members]
    names = {m.id: m.name for m in members}
    for asset in db.scalars(select(Asset).where(Asset.user_id == user.id, Asset.status == 'active')):
        share = selected_share(db, asset.id, ids) / 100
        if not share:
            continue
        owners = load(db, asset)
        person = ', '.join(dict.fromkeys(names[o.household_member_id] for o in owners.owners
                                         if o.household_member_id in names and o.share_pct > 0))
        for loan in db.scalars(select(AssetLiability).where(AssetLiability.asset_id == asset.id)):
            if loan.closed_on is not None and loan.closed_on <= target:
                continue
            due = _due(loan.start_date, target, 'monthly') if loan.start_date is not None else None
            if loan.start_date is not None and (due is None or (loan.closed_on and due >= loan.closed_on)):
                continue
            if due is not None:
                latest_balance = db.scalar(
                    select(LiabilityBalance)
                    .where(LiabilityBalance.liability_id == loan.id, LiabilityBalance.as_on <= due)
                    .order_by(LiabilityBalance.as_on.desc(), LiabilityBalance.id.desc())
                    .limit(1)
                )
                if latest_balance is not None and latest_balance.outstanding <= Decimal('0'):
                    continue
            if loan.start_date is None or loan.emi is None:
                degraded.record_degraded('mira', 'outgoing_incomplete', 'outgoings', 'Loan schedule incomplete')
                incomplete.append(True)
                continue
            elapsed = (due.year - loan.start_date.year) * 12 + due.month - loan.start_date.month
            if loan.tenure_months is not None and elapsed >= loan.tenure_months:
                continue
            fraction = selected_loan_share(owners, LoanOwnership(loan.borrower_share_pct), ids)
            yield Item(due, loan.emi * fraction, asset.name, None, person, 'loan')
        for row in db.scalars(select(PropertyRecurringItem).where(
                PropertyRecurringItem.asset_id == asset.id, PropertyRecurringItem.kind != 'rent')):
            due = _due(row.from_date, target, row.frequency)
            if due is None or (row.to_date is not None and due > row.to_date):
                continue
            amount = row.amount * share
            if amount:
                yield Item(due, amount, asset.name, None, person, row.kind)


def month(db, user, month: str, member_id) -> Month:
    language = load_status(db, user).language
    try:
        target = date.fromisoformat(month + '-01')
    except (TypeError, ValueError):
        raise MiraError('not_found', language) from None
    members = _members(db, user, member_id, language)
    ids, names = [m.id for m in members], {m.id: m.name for m in members}
    items = [Item(r.date, Decimal(r.amount), r.scheme_name, UUID(r.household_member_id),
                  r.household_member_name, 'sip') for r in compute_sips_for_month(
                      db, ids, target.year, target.month, today=dates.today_ist())]
    incomplete = []
    items.extend(_asset_items(db, user, members, target, incomplete))
    for row in db.scalars(select(MiraOutgoing).where(MiraOutgoing.user_id == user.id)
                          .order_by(MiraOutgoing.next_date, MiraOutgoing.id)):
        if member_id is not None and row.member_id != UUID(str(member_id)):
            continue
        if row.member_id is not None and row.member_id not in ids:
            continue
        due = _due(row.next_date, target, row.frequency)
        if due is not None and (row.ended_on is None or due < row.ended_on.replace(day=1)):
            items.append(Item(due, Decimal(decrypt_bytes(row.amount_encrypted).decode()), row.label,
                              row.member_id, names.get(row.member_id, ''), row.source or 'manual',
                              outgoing_id=row.id if row.ended_on is None else None))
    items.sort(key=lambda i: i.on)  # stable: the SIP page's row order survives within a day
    noted = []
    for item in items:
        # Only Sundays, 2nd/4th Saturdays, and the three national holidays are known here.
        holiday = (
            item.on.weekday() == 6
            or (item.on.weekday() == 5 and (item.on.day - 1) // 7 in (1, 3))
            or (item.on.month, item.on.day) in ((1, 26), (8, 15), (10, 2))
        )
        note = TEXTS['month.holiday'][language][0].format(date=day(item.on, language)) if holiday else None
        noted.append(Item(item.on, item.amount, item.label, item.member_id, item.person, item.source, note, item.outgoing_id))
    days = tuple(Day(on, sum((i.amount for i in items if i.on == on), Decimal('0')),
                     tuple(dict.fromkeys(i.person for i in items if i.on == on and i.person)))
                 for on in sorted({i.on for i in items}))
    not_seen = TEXTS['month.not_seen'][language][0]
    if incomplete:
        not_seen += ' ' + COMMON['error.figure_check'][language][0]
    return Month(sum((i.amount for i in items), Decimal('0')), days, tuple(noted),
                 max(days, key=lambda d: d.total) if days else None, not_seen)


_load_month = month


@sheet('month')
def month_sheet(db, user, *, month=None, member_id=None, **params):
    period = month or dates.today_ist().strftime('%Y-%m')
    result = _load_month(db, user, period, member_id)
    language = load_status(db, user).language
    target = date.fromisoformat(period + '-01')
    label = f'{MONTHS[language][target.month - 1]} {target.year}'
    title = TEXTS['month.total'][language][0].format(month=label)
    if member_id is not None:
        member = _members(db, user, member_id, language)[0]
        subtitle = member.name
    else:
        subtitle = TEXTS['month.family'][language][0]

    total_val = rupees(result.total)
    count_caption = TEXTS['month.count'][language][0].format(count=len(result.items))
    num_days = calendar.monthrange(target.year, target.month)[1]
    leading_blanks = str(target.weekday())
    day_totals = {d.on.day: d.total for d in result.days}
    heavy_day_num = result.heavy_day.on.day if result.heavy_day else None
    points = []
    for d_num in range(1, num_days + 1):
        amt = day_totals.get(d_num, Decimal('0'))
        tone = 'warn' if amt > 0 and d_num == heavy_day_num else ('up' if amt > 0 else None)
        points.append(Point(
            x=str(d_num),
            y=str(amt),
            y2=leading_blanks,
            tone=tone,
            amount=rupees(amt).lstrip('₹') if amt > 0 else None,
        ))
    left = [
        FigureBlock(type='figure', value=total_val, tone='plain', caption=count_caption,
                    plain=f'{total_val} {count_caption}'),
        ChartBlock(type='chart', chart='month', points=points, plain=label),
    ]

    right = []
    if result.heavy_day:
        heavy = result.heavy_day
        heavy_title = TEXTS['month.heavy_day'][language][0].format(date=day(heavy.on, language, year=False))
        heavy_people = ', '.join(heavy.people)
        heavy_text = (TEXTS['month.heavy_text'][language][0].format(amount=rupees(heavy.total), people=heavy_people)
                      if heavy_people else rupees(heavy.total))
        right.append(MissingBlock(type='missing', title=heavy_title, text=heavy_text,
                                  plain=f'{heavy_title} {heavy_text}'))

    if not result.items:
        none_text = TEXTS['month.none'][language][0].format(month=label)
        right.append(SentenceBlock(type='sentence', plain=none_text, text=none_text))
        right.append(RowsBlock(type='rows', plain=result.not_seen, style='checks',
                               rows=[Row(label=result.not_seen, mark='nn', mark_text='–')]))
    else:
        day_rows = []
        for d in result.days:
            day_items = [i for i in result.items if i.on == d.on]
            row_label = f'{day(d.on, language, year=False)}: {rupees(d.total)}'
            sub_parts = [
                f'{i.person} · {i.label} {rupees(i.amount)}' if i.person else f'{i.label} {rupees(i.amount)}'
                for i in day_items
            ]
            holiday_note = next((i.note for i in day_items if i.note), None)
            if holiday_note:
                sub_parts.append(holiday_note)
            actions = [
                Next(
                    label=TEXTS['month.delete_item'][language][0].format(item=i.label),
                    do=SheetAction(kind='sheet', sheet='month', id=str(i.outgoing_id)),
                )
                for i in day_items
                if i.outgoing_id is not None
            ]
            day_rows.append(Row(
                label=row_label,
                sub='; '.join(sub_parts),
                mark='ok',
                mark_text=str(len(day_items)),
                warn=bool(holiday_note),
                actions=actions or None,
            ))
        day_rows.append(Row(label=result.not_seen, mark='nn', mark_text='–'))
        right.append(RowsBlock(type='rows', plain=title, style='checks', rows=day_rows))

    next_year = target.year + (1 if target.month == 12 else 0)
    next_m = 1 if target.month == 12 else target.month + 1
    next_ym = f'{next_year}-{next_m:02d}'
    add_label = TEXTS['month.add'][language][0]
    next_label = TEXTS['month.see_next'][language][0].format(month=MONTHS[language][next_m - 1])
    remind = []
    if result.heavy_day and (before := result.heavy_day.on - timedelta(days=2)) > dates.today_ist():
        remind = [Next(label=TEXTS['month.remind'][language][0], primary=True, do=Ask(
            kind='ask', text=TEXTS['month.remind_text'][language][0].format(
                date=day(before, language), day=day(result.heavy_day.on, language), amount=rupees(result.heavy_day.total))))]
    right.append(NextBlock(
        type='next',
        style='foot',
        plain=' '.join([*(item.label for item in remind), add_label, next_label]),
        items=[
            *remind,
            Next(label=add_label, do=Focus(kind='focus')),
            Next(label=next_label, do=SheetAction(kind='sheet', sheet='month', id=next_ym)),
        ],
    ))

    return WideSheet(sheet='month', id=period, title=title, subtitle=subtitle, left=left, right=right)
