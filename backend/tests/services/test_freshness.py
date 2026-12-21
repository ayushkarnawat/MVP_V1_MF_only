from datetime import date, datetime, timedelta, timezone

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import ImportStatus, SourceCasType
from app.models.imports import Import
from app.models.member_coverage import MemberCoverage
from app.models.user import HouseholdMember, User
from app.services.dashboard.household_members import statement_member_ids
from app.services.freshness import member_freshness, members_added_without_statements
from app.services.settings import clear_settings_cache

NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)


def _member(db, name="Rahul", created=None):
    user = db.query(User).first()
    if user is None:
        user = User(phone_number="9000000001", created_at=NOW)
        db.add(user)
        db.flush()
    member = HouseholdMember(user_id=user.id, name=name, created_at=created or NOW)
    db.add(member)
    db.flush()
    return member


def _coverage(db, member, end, source="cas"):
    db.add(MemberCoverage(member_id=member.id, source=source, covered_to=end, folios_seen=1))
    db.flush()


@pytest.mark.parametrize(("days", "status"), [(30, "up_to_date"), (31, "due_soon"), (35, "due_soon"), (36, "outdated")])
def test_boundaries_30_is_up_to_date_31_and_35_due_soon_36_outdated(db_session, days, status):
    member = _member(db_session)
    end = NOW.date() - timedelta(days=days)
    _coverage(db_session, member, end)
    result = member_freshness(db_session, member.id, NOW)
    assert (result.status, result.days, result.last_date, result.source, result.next_due) == (status, days, end, "cas", end + timedelta(days=31))


def test_no_coverage_is_no_statements_with_none_fields(db_session):
    result = member_freshness(db_session, _member(db_session).id, NOW)
    assert result.status == "no_statements"
    assert result.days is result.last_date is result.source is result.next_due is None


def test_newest_source_wins_cas_31_oct_vs_mfcentral_28_nov_names_mfcentral(db_session):
    member = _member(db_session)
    _coverage(db_session, member, date(2026, 10, 31))
    _coverage(db_session, member, date(2026, 11, 28), "mfcentral")
    assert member_freshness(db_session, member.id, NOW).source == "mfcentral"


def test_same_date_tie_names_cas(db_session):
    member = _member(db_session)
    for source in ("cas", "mfcentral"):
        _coverage(db_session, member, date(2026, 11, 28), source)
    assert member_freshness(db_session, member.id, NOW).source == "cas"


def test_cas_only_mfcentral_only_and_mixed_members(db_session):
    members = [_member(db_session, name) for name in ("Rahul", "Priya", "Asha")]
    for member, sources in zip(members, (("cas",), ("mfcentral",), ("cas", "mfcentral")), strict=True):
        for source in sources:
            _coverage(db_session, member, date(2026, 11, 28), source)
    assert [member_freshness(db_session, member.id, NOW).source for member in members] == ["cas", "mfcentral", "cas"]


def test_thresholds_come_from_settings_not_code(db_session):
    member = _member(db_session)
    _coverage(db_session, member, NOW.date() - timedelta(days=10))
    assert member_freshness(db_session, member.id, NOW).status == "up_to_date"
    for key, value in (("freshness.amber_days", 5), ("freshness.red_days", 8)):
        db_session.add(AppSetting(key=key, value=value, effective_from=date(2026, 1, 1), approved_by="test-reviewer"))
    db_session.flush()
    clear_settings_cache()
    result = member_freshness(db_session, member.id, NOW)
    assert result.status == "outdated" and result.next_due == NOW.date() - timedelta(days=4)


def test_ist_day_boundary(db_session):
    member = _member(db_session)
    _coverage(db_session, member, date(2026, 11, 1))
    assert member_freshness(db_session, member.id, datetime(2026, 11, 30, 19, tzinfo=timezone.utc)).days == 30


def test_no_statements_agrees_with_has_statements(db_session):
    empty, covered = _member(db_session, "Empty"), _member(db_session, "Covered")
    db_session.add(Import(household_member_id=covered.id, status=ImportStatus.CONFIRMED, source_cas_type=SourceCasType.CAMS, uploaded_at=NOW, confirmed_at=NOW, statement_to_date=NOW.date()))
    _coverage(db_session, covered, NOW.date())
    members = statement_member_ids(db_session, covered.user_id)
    for member in (empty, covered):
        assert (member_freshness(db_session, member.id, NOW).status == "no_statements") == (member.id not in members)


def test_members_added_without_statements_lists_only_those_older_than_n_days_with_no_import(db_session):
    old = _member(db_session, "Old", NOW - timedelta(days=8))
    _member(db_session, "Boundary", NOW - timedelta(days=7))
    _member(db_session, "New", NOW - timedelta(days=1))
    rows = members_added_without_statements(db_session, user_id=old.user_id, older_than_days=7, now=NOW)
    assert [(row.member_id, row.name, row.added_on, row.days) for row in rows] == [(old.id, "Old", (NOW - timedelta(days=8)).date(), 8)]


def test_a_member_who_gets_a_statement_leaves_the_list(db_session):
    member = _member(db_session, created=NOW - timedelta(days=8))
    assert len(members_added_without_statements(db_session, user_id=member.user_id, older_than_days=7, now=NOW)) == 1
    db_session.add(Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, source_cas_type=SourceCasType.CAMS, uploaded_at=NOW, confirmed_at=NOW))
    db_session.flush()
    assert members_added_without_statements(db_session, user_id=member.user_id, older_than_days=7, now=NOW) == []
