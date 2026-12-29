"""The month calendar. SIP dates and amounts are used exactly as the SIP page returns them."""
import calendar
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import Field, field_validator
from sqlalchemy import select

from app.models.assets import Asset, AssetLiability, PropertyRecurringItem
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
from app.services.mira.schemas import Row, RowsBlock, SentenceBlock, Strict, WideSheet
from app.services.mira.status import load_status
from app.services.mira.templates.doing import TEXTS
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.real_estate.ownership import LoanOwnership, load, selected_loan_share
from app.services.real_estate.rent import RecurringItem, monthly_amount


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
            return [require_member(db, user.id, UUID(str(member_id)))]
        members = list(db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id)
                                  .order_by(HouseholdMember.created_at, HouseholdMember.id)))
        return [require_member(db, user.id, member.id) for member in members]
    except (HTTPException, ValueError):
        raise MiraError('not_found', language) from None


def add(db, user, body: OutgoingIn):
    if body.member_id:
        _members(db, user, body.member_id, load_status(db, user).language)
    row = MiraOutgoing(user_id=user.id, member_id=body.member_id, label=body.label,
        amount_encrypted=encrypt_bytes(str(body.amount).encode()), frequency=body.frequency,
        next_date=body.next_date, source='manual')
    db.add(row)
    db.flush()
    return row


def remove(db, user, row_id):
    row = db.scalar(select(MiraOutgoing).where(MiraOutgoing.id == row_id, MiraOutgoing.user_id == user.id))
    if row is None:
        raise MiraError('not_found', load_status(db, user).language)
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
            if loan.start_date is None or loan.emi is None:
                degraded.record_degraded('mira', 'outgoing_incomplete', 'outgoings', 'Loan schedule incomplete')
                incomplete.append(True)
                continue
            due = _due(loan.start_date, target, 'monthly')
            if due is None or (loan.closed_on and due >= loan.closed_on):
                continue
            elapsed = (due.year - loan.start_date.year) * 12 + due.month - loan.start_date.month
            if loan.tenure_months is not None and elapsed >= loan.tenure_months:
                continue
            fraction = selected_loan_share(owners, LoanOwnership(loan.borrower_share_pct), ids)
            yield Item(due, loan.emi * fraction, asset.name, None, person, 'loan')
        for row in db.scalars(select(PropertyRecurringItem).where(
                PropertyRecurringItem.asset_id == asset.id, PropertyRecurringItem.kind != 'rent')):
            due = _due(row.from_date, target, row.frequency)
            if due is None:
                continue
            recurring = RecurringItem(**{key: getattr(row, key) for key in (
                'kind', 'amount', 'from_date', 'to_date', 'frequency', 'renewal_months', 'vacancy_months_per_year')},
                deposit=row.deposit or Decimal('0'), escalation_pct=row.escalation_pct or Decimal('0'))
            amount = monthly_amount(recurring, target) * (12 if row.frequency == 'annual' else 1) * share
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
        if due is not None and (row.ended_on is None or due < row.ended_on):
            items.append(Item(due, Decimal(decrypt_bytes(row.amount_encrypted).decode()), row.label,
                              row.member_id, names.get(row.member_id, ''), row.source or 'manual'))
    items.sort(key=lambda i: i.on)  # stable: the SIP page's row order survives within a day
    noted = []
    for item in items:
        # Only fixed weekly bank closures are known here; no weekday holiday calendar is available.
        holiday = item.on.weekday() == 6 or (item.on.weekday() == 5 and (item.on.day - 1) // 7 in (1, 3))
        note = TEXTS['month.holiday'][language][0].format(date=day(item.on, language)) if holiday else None
        noted.append(Item(item.on, item.amount, item.label, item.member_id, item.person, item.source, note))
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
    label = f'{MONTHS[language][int(period[5:]) - 1]} {period[:4]}'
    title = TEXTS['month.total'][language][0].format(month=label)
    rows = [Row(label=i.label, value=rupees(i.amount), sub=f'{day(i.on, language)} · {i.person}', warn=bool(i.note)) for i in result.items]
    left = [RowsBlock(type='rows', plain=title, style='lines', rows=rows)] if rows else [
        SentenceBlock(type='sentence', plain=TEXTS['month.none'][language][0].format(month=label),
                      text=TEXTS['month.none'][language][0].format(month=label))]
    right = [SentenceBlock(type='sentence', plain=result.not_seen, text=result.not_seen)]
    if result.heavy_day:
        heavy = result.heavy_day
        text = TEXTS['month.heavy_day'][language][0].format(date=day(heavy.on, language))
        right.append(RowsBlock(type='rows', plain=text, style='facts', rows=[
            Row(label=text, value=rupees(heavy.total), sub=', '.join(heavy.people))]))
    for note in dict.fromkeys(i.note for i in result.items if i.note):
        right.append(SentenceBlock(type='sentence', plain=note, text=note))
    return WideSheet(sheet='month', id=period, title=title,
        subtitle=f'{rupees(result.total)} · ' + TEXTS['month.count'][language][0].format(count=len(result.items)), left=left, right=right)
