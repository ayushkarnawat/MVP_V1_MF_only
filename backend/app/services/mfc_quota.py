"""Flag, rolling allowances and annual budget for MF Central requests."""

import calendar
import uuid
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.mfc_hit import MfcHit
from app.models.user import HouseholdMember
from app.services.import_.coverage import last_route
from app.services.settings import flag_enabled, get_setting

Kind = Literal["allowed", "wait_until", "budget_low", "budget_spent", "off"]
Route = Literal["cas", "mfcentral"]
_IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class QuotaAnswer:
    kind: Kind
    wait_until: date | None
    used: int
    limit: int
    can_pull: bool


@dataclass(frozen=True)
class QuotaUsage:
    used: int
    limit: int
    warn_levels_crossed: list[int]
    by_day: dict[date, int]
    by_member: dict[uuid.UUID, int]


class QuotaRefused(Exception):
    def __init__(self, answer: QuotaAnswer):
        self.answer = answer
        super().__init__(answer.kind)


def _utc(now: datetime | None) -> datetime:
    current = now if now is not None else datetime.now(timezone.utc)
    return current.replace(tzinfo=timezone.utc) if current.tzinfo is None else current.astimezone(timezone.utc)


def _midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=_IST).astimezone(timezone.utc)


def _budget_start(db: Session, today: date) -> date:
    month, day = map(int, get_setting(db, "mfc.quota.year_start", "01-01", on=today).split("-"))
    start = date(today.year, month, min(day, calendar.monthrange(today.year, month)[1]))
    if start > today:
        start = date(today.year - 1, month, min(day, calendar.monthrange(today.year - 1, month)[1]))
    return start


def usage(db: Session, now: datetime | None = None) -> QuotaUsage:
    current = _utc(now)
    today = current.astimezone(_IST).date()
    budget = get_setting(db, "mfc.quota.yearly_budget", 12500, on=today)
    reserve = get_setting(db, "mfc.quota.reserve", 500, on=today)
    limit = max(0, budget - reserve)
    hits = db.query(MfcHit).filter(MfcHit.reserved_at >= _midnight(_budget_start(db, today)),
                                  MfcHit.reserved_at <= current).all()
    levels = get_setting(db, "mfc.quota.warn_levels_pct", [70, 90], on=today)
    crossed = sorted(int(level) for level in levels if Decimal(len(hits)) * 100 >= Decimal(limit) * Decimal(str(level)))
    by_day = Counter(_utc(hit.reserved_at).astimezone(_IST).date() for hit in hits)
    by_member = Counter(hit.member_id for hit in hits)
    return QuotaUsage(len(hits), limit, crossed, dict(by_day), dict(by_member))


def check(db: Session, member_id: uuid.UUID, now: datetime | None = None) -> QuotaAnswer:
    current = _utc(now)
    today = current.astimezone(_IST).date()
    member = db.get(HouseholdMember, member_id)
    if member is None:
        raise ValueError("Member not found")
    counts = usage(db, current)

    def answer(kind: Kind, wait: date | None = None) -> QuotaAnswer:
        return QuotaAnswer(kind, wait, counts.used, counts.limit, kind in ("allowed", "budget_low"))

    if not flag_enabled(db, "mfcentral", account_id=member.user_id):
        return answer("off")
    if counts.used >= counts.limit:
        return answer("budget_spent")
    period = get_setting(db, "mfc.quota.member_period_days", 30, on=today)
    member_cap = get_setting(db, "mfc.quota.member_pulls", 2, on=today)
    member_hits = db.query(MfcHit).filter(MfcHit.member_id == member_id,
        MfcHit.reserved_at > current - timedelta(days=period), MfcHit.reserved_at <= current).order_by(MfcHit.reserved_at).all()
    waits = []
    if len(member_hits) >= member_cap:
        waits.append((_utc(member_hits[len(member_hits) - member_cap].reserved_at) + timedelta(days=period)).astimezone(_IST).date())
    family_cap = get_setting(db, "mfc.quota.family_pulls_per_month", 6, on=today)
    family_hits = db.query(MfcHit).filter(MfcHit.user_id == member.user_id,
        MfcHit.reserved_at >= _midnight(today.replace(day=1)), MfcHit.reserved_at <= current).count()
    if family_hits >= family_cap:
        waits.append(date(today.year + today.month // 12, today.month % 12 + 1, 1))
    if waits:
        return answer("wait_until", max(waits))
    levels = get_setting(db, "mfc.quota.warn_levels_pct", [70, 90], on=today)
    high = max((Decimal(str(level)) for level in levels), default=Decimal("90"))
    if Decimal(counts.used) * 100 >= Decimal(counts.limit) * high:
        return answer("budget_low")
    return answer("allowed")


def reserve_hit(db: Session, member_id: uuid.UUID, request_ref: str, now: datetime | None = None) -> MfcHit:
    member = db.query(HouseholdMember).filter_by(id=member_id).with_for_update().one_or_none()
    if member is None:
        raise ValueError("Member not found")
    existing = db.query(MfcHit).filter_by(member_id=member_id, request_ref=request_ref).one_or_none()
    if existing is not None:
        return existing
    if db.get_bind().dialect.name == "postgresql":
        # Distinct members share family and annual caps. Keep their count and
        # reservation atomic until the caller commits, alongside the member lock.
        db.execute(select(func.pg_advisory_xact_lock(1973261712)))
    current = _utc(now)
    answer = check(db, member_id, current)
    if not answer.can_pull:
        raise QuotaRefused(answer)
    hit = MfcHit(id=uuid.uuid4(), member_id=member_id, user_id=member.user_id,
                 request_ref=request_ref, reserved_at=current)
    db.add(hit)
    db.flush()
    return hit


def available_routes(db: Session, member_id: uuid.UUID, now: datetime | None = None,
                     *, mfc_responding: bool = True) -> list[Route]:
    if not mfc_responding or not check(db, member_id, now).can_pull:
        return ["cas"]
    return ["mfcentral", "cas"] if last_route(db, member_id) == "mfcentral" else ["cas", "mfcentral"]
