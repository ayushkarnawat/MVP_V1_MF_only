import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Literal
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.enums import ImportStatus, SourceCasType
from app.models.imports import Import
from app.models.user import HouseholdMember
from app.services import mfc_quota
from app.services.dashboard.household_members import statement_member_ids
from app.services.import_.coverage import coverage_for_member
from app.services.settings import flag_enabled, get_setting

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


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _ist_date(value: datetime) -> date:
    return _utc(value).astimezone(IST).date()


def member_freshness(db: Session, member_id: uuid.UUID, now: datetime) -> MemberFreshness:
    rows = [row for row in coverage_for_member(db, member_id) if row.covered_to is not None]
    if not rows:
        return MemberFreshness("no_statements", None, None, None, None)
    latest = max(rows, key=lambda row: (row.covered_to, not row.source.startswith("mfcentral")))
    today = _ist_date(now)
    amber = get_setting(db, "freshness.amber_days", 30, on=today)
    red = get_setting(db, "freshness.red_days", 35, on=today)
    days = max(0, (today - latest.covered_to).days)
    status = "up_to_date" if days <= amber else "due_soon" if days <= red else "outdated"
    return MemberFreshness(status, days, latest.covered_to, latest.source, latest.covered_to + timedelta(days=amber + 1))


Route = Literal["upload_cas", "fetch_mfcentral"]


@dataclass(frozen=True)
class SourceCoverage:
    source: Literal["cas", "mfcentral"]
    covered_to: date
    detail: Literal["detailed", "summary"] | None


@dataclass(frozen=True)
class RouteOffer:
    routes: tuple[Route, ...]
    note: Literal["wait_until", "paused", "not_responding"] | None
    wait_until: date | None


@dataclass(frozen=True)
class FamilyFreshnessRow:
    member_id: uuid.UUID
    name: str
    relation: str
    freshness: MemberFreshness
    sources: tuple[SourceCoverage, ...]
    last_route: Route | None
    offer: RouteOffer
    reminders_on: bool
    fetched_at: datetime | None


def route_offer(answer: mfc_quota.QuotaAnswer, *, last_source: str | None,
                flag_on: bool, responding: bool) -> RouteOffer:
    if not flag_on or answer.kind == "off":
        return RouteOffer(("upload_cas",), None, None)
    if answer.kind == "budget_spent":
        return RouteOffer(("upload_cas",), "paused", None)
    if not responding:
        return RouteOffer(("upload_cas",), "not_responding", None)
    if answer.kind == "wait_until":
        return RouteOffer(("upload_cas",), "wait_until", answer.wait_until)
    routes = ("fetch_mfcentral", "upload_cas") if last_source and last_source.startswith("mfcentral") else ("upload_cas", "fetch_mfcentral")
    return RouteOffer(routes, None, None)


def mfc_is_responding(db: Session, now: datetime) -> bool:
    return True


def family_freshness(db: Session, user_id: uuid.UUID, now: datetime) -> list[FamilyFreshnessRow]:
    members = db.query(HouseholdMember).filter_by(user_id=user_id).order_by(HouseholdMember.created_at, HouseholdMember.id).all()
    fetched = dict(db.query(Import.household_member_id, func.max(Import.confirmed_at)).join(
        HouseholdMember, HouseholdMember.id == Import.household_member_id).filter(
        HouseholdMember.user_id == user_id, Import.status == ImportStatus.CONFIRMED,
        Import.source_cas_type == SourceCasType.MFCENTRAL).group_by(Import.household_member_id).all())
    result = []
    for member in members:
        fresh = member_freshness(db, member.id, now)
        coverage = sorted((r for r in coverage_for_member(db, member.id) if r.covered_to is not None),
                          key=lambda r: (r.covered_to, not r.source.startswith("mfcentral")), reverse=True)
        sources = tuple(SourceCoverage(
            "mfcentral" if r.source.startswith("mfcentral") else "cas", r.covered_to,
            "detailed" if r.source.endswith("_detailed") else "summary" if r.source.endswith("_summary") else None,
        ) for r in coverage)
        last = "fetch_mfcentral" if fresh.source and fresh.source.startswith("mfcentral") else "upload_cas" if fresh.source else None
        offer = route_offer(mfc_quota.check(db, member.id, now), last_source=fresh.source,
                            flag_on=flag_enabled(db, "mfcentral", account_id=user_id),
                            responding=mfc_is_responding(db, now))
        result.append(FamilyFreshnessRow(member.id, member.name,
            member.relationship.value if member.relationship else "", fresh, sources, last,
            offer, member.reminders_off_at is None,
            _utc(fetched[member.id]) if fetched.get(member.id) is not None else None))
    return result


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
