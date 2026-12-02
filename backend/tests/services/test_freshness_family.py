from datetime import date, datetime, timedelta, timezone

import pytest

from app.config import settings
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.enums import ImportStatus, SourceCasType
from app.models.imports import Import
from app.models.member_coverage import MemberCoverage
from app.models.user import HouseholdMember, User
from app.services.freshness import family_freshness, mfc_is_responding, route_offer
from app.services.mfc_quota import QuotaAnswer

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


def member(db, name="Rahul", user=None):
    if user is None:
        user = db.query(User).first()
    if user is None:
        user = User(phone_number="9000000001", created_at=NOW)
        db.add(user)
        db.flush()
    row = HouseholdMember(user_id=user.id, name=name, created_at=NOW)
    db.add(row)
    db.flush()
    return row


def cover(db, row, end, source="cas"):
    db.add(MemberCoverage(member_id=row.id, source=source, covered_to=end, folios_seen=1))
    db.flush()


def enable_mfc(db):
    db.add(FeatureFlag(key="mfcentral", environment=settings.environment, on=True,
                       approved_by="test-reviewer", at=NOW))
    db.flush()


@pytest.mark.parametrize("days,status", [(0, "up_to_date"), (29, "up_to_date"),
    (30, "up_to_date"), (31, "due_soon"), (35, "due_soon"), (36, "outdated")])
def test_status_edges(db_session, days, status):
    row = member(db_session)
    end = NOW.date() - timedelta(days=days)
    cover(db_session, row, end)
    fresh = family_freshness(db_session, row.user_id, NOW)[0].freshness
    assert (fresh.status, fresh.days, fresh.next_due) == (status, days, end + timedelta(days=31))


def test_future_date_is_up_to_date(db_session):
    row = member(db_session)
    cover(db_session, row, NOW.date() + timedelta(days=1))
    fresh = family_freshness(db_session, row.user_id, NOW)[0].freshness
    assert (fresh.status, fresh.days) == ("up_to_date", 0)


def test_newest_source_wins(db_session):
    row = member(db_session)
    cover(db_session, row, date(2026, 10, 31))
    cover(db_session, row, date(2026, 11, 28), "mfcentral")
    result = family_freshness(db_session, row.user_id, NOW)[0]
    assert (result.freshness.source, result.freshness.days, result.last_route) == ("mfcentral", 2, "fetch_mfcentral")
    assert [s.source for s in result.sources] == ["mfcentral", "cas"]


@pytest.mark.parametrize("source,route,routes", [
    ("cas", "upload_cas", ("upload_cas", "fetch_mfcentral")),
    ("mfcentral", "fetch_mfcentral", ("fetch_mfcentral", "upload_cas")),
    ("mfcentral_detailed", "fetch_mfcentral", ("fetch_mfcentral", "upload_cas")),
    ("cas_summary", "upload_cas", ("upload_cas", "fetch_mfcentral")),
])
def test_single_source_member_row(db_session, source, route, routes):
    row = member(db_session)
    cover(db_session, row, NOW.date(), source)
    enable_mfc(db_session)
    result = family_freshness(db_session, row.user_id, NOW)[0]
    assert result.last_route == route and result.offer.routes == routes
    assert result.sources[0].source == ("mfcentral" if source.startswith("mfcentral") else "cas")
    assert result.sources[0].detail == (source.rsplit("_", 1)[1] if "_" in source else None)


def test_mixed_family_is_per_member(db_session):
    rahul, asha = member(db_session), member(db_session, "Asha")
    cover(db_session, rahul, NOW.date(), "mfcentral")
    cover(db_session, asha, date(2026, 10, 31))
    asha.reminders_off_at = NOW
    db_session.flush()
    rows = {r.name: r for r in family_freshness(db_session, rahul.user_id, NOW)}
    assert (rows["Rahul"].last_route, rows["Asha"].last_route) == ("fetch_mfcentral", "upload_cas")
    assert rows["Rahul"].reminders_on and not rows["Asha"].reminders_on


def test_no_statements_member(db_session):
    row = member(db_session)
    result = family_freshness(db_session, row.user_id, NOW)[0]
    assert result.freshness.status == "no_statements" and result.freshness.days is None
    assert result.sources == () and result.last_route is None and result.fetched_at is None
    assert result.relation == "" and result.reminders_on


@pytest.mark.parametrize("kind,source,flag,responding,routes,note,wait", [
    ("off", "mfcentral", True, False, ("upload_cas",), None, None),
    ("allowed", "mfcentral", False, True, ("upload_cas",), None, None),
    ("budget_spent", "mfcentral", True, False, ("upload_cas",), "paused", None),
    ("allowed", "mfcentral", True, False, ("upload_cas",), "not_responding", None),
    ("wait_until", "cas", True, False, ("upload_cas",), "not_responding", None),
    ("wait_until", "cas", True, True, ("upload_cas",), "wait_until", date(2026, 12, 3)),
    ("allowed", "cas", True, True, ("upload_cas", "fetch_mfcentral"), None, None),
    ("allowed", None, True, True, ("upload_cas", "fetch_mfcentral"), None, None),
    ("allowed", "mfcentral", True, True, ("fetch_mfcentral", "upload_cas"), None, None),
    ("budget_low", "mfcentral_detailed", True, True, ("fetch_mfcentral", "upload_cas"), None, None),
])
def test_route_offer_table(kind, source, flag, responding, routes, note, wait):
    answer = QuotaAnswer(kind, date(2026, 12, 3) if kind == "wait_until" else None, 0, 10, kind in ("allowed", "budget_low"))
    result = route_offer(answer, last_source=source, flag_on=flag, responding=responding)
    assert (result.routes, result.note, result.wait_until) == (routes, note, wait)


def test_mfc_is_responding_seam_default_true(db_session):
    assert mfc_is_responding(db_session, NOW) is True


@pytest.mark.parametrize("days,status", [(20, "up_to_date"), (21, "due_soon"), (26, "outdated")])
def test_threshold_settings_are_read(db_session, days, status):
    row = member(db_session)
    for key, value in (("freshness.amber_days", 20), ("freshness.red_days", 25)):
        db_session.add(AppSetting(key=key, value=value, approved_by="test-reviewer", effective_from=date(2026, 1, 1)))
    cover(db_session, row, NOW.date() - timedelta(days=days))
    result = family_freshness(db_session, row.user_id, NOW)[0]
    assert result.freshness.status == status
    assert result.freshness.next_due == NOW.date() + timedelta(days=21-days)


def test_fetched_at_is_latest_confirmed_mfc_import(db_session):
    row = member(db_session)
    for offset, source, status in [(3, SourceCasType.MFCENTRAL, ImportStatus.CONFIRMED),
        (2, SourceCasType.MFCENTRAL, ImportStatus.CONFIRMED),
        (1, SourceCasType.CAMS, ImportStatus.CONFIRMED),
        (0, SourceCasType.MFCENTRAL, ImportStatus.PENDING)]:
        db_session.add(Import(household_member_id=row.id, source_cas_type=source, status=status,
            uploaded_at=NOW, confirmed_at=NOW-timedelta(days=offset)))
    db_session.flush()
    result = family_freshness(db_session, row.user_id, NOW)[0]
    assert result.fetched_at == NOW-timedelta(days=2)
    assert result.fetched_at.tzinfo == timezone.utc
