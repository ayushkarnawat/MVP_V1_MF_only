import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.user import HouseholdMember
from app.services.dashboard.household_members import statement_member_ids
from app.services.import_.coverage import coverage_for_member
from app.services.settings import get_setting

IST = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class MemberFreshness:
    status: Literal["up_to_date", "due_soon", "outdated", "no_statements"]
    days: int | None
    last_date: date | None
    source: str | None
    next_due: date | None


@dataclass(frozen=True)
class NoStatementMember:
    member_id: uuid.UUID
    name: str
    added_on: date
    days: int


def _ist_date(value: datetime) -> date:
    return (value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)).astimezone(IST).date()


def member_freshness(db: Session, member_id: uuid.UUID, now: datetime) -> MemberFreshness:
    rows = [row for row in coverage_for_member(db, member_id) if row.covered_to is not None]
    if not rows:
        return MemberFreshness("no_statements", None, None, None, None)
    latest = max(rows, key=lambda row: (row.covered_to, row.source == "cas"))
    today = _ist_date(now)
    amber = get_setting(db, "freshness.amber_days", 30, on=today)
    red = get_setting(db, "freshness.red_days", 35, on=today)
    days = (today - latest.covered_to).days
    status = "up_to_date" if days <= amber else "due_soon" if days <= red else "outdated"
    return MemberFreshness(status, days, latest.covered_to, latest.source, latest.covered_to + timedelta(days=amber + 1))


def members_added_without_statements(
    db: Session, *, user_id: uuid.UUID, older_than_days: int, now: datetime,
) -> list[NoStatementMember]:
    covered = statement_member_ids(db, user_id)
    today = _ist_date(now)
    result = []
    for member in db.query(HouseholdMember).filter_by(user_id=user_id).order_by(HouseholdMember.created_at, HouseholdMember.id):
        added_on = _ist_date(member.created_at)
        days = (today - added_on).days
        if member.id not in covered and days > older_than_days:
            result.append(NoStatementMember(member.id, member.name, added_on, days))
    return result
