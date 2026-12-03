"""MF Central reservations respect flags, rolling caps and the annual budget."""

import uuid
from dataclasses import asdict
from datetime import date, datetime, timezone

import pytest

from app.config import settings
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.member_coverage import MemberCoverage
from app.models.mfc_hit import MfcHit
from app.models.user import HouseholdMember, User
from app.services.settings import clear_settings_cache
from app.services.mfc_quota import QuotaRefused, available_routes, check, reserve_hit, usage

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)


@pytest.fixture
def members(db_session):
    clear_settings_cache()
    users = [User(id=uuid.uuid4(), phone_number=f"+91900000011{i}", created_at=NOW) for i in (0, 1)]
    db_session.add_all(users)
    db_session.flush()
    members = [HouseholdMember(id=uuid.uuid4(), user_id=users[0 if i < 2 else 1].id, name=name, created_at=NOW)
               for i, name in enumerate(("Rahul", "Priya", "Asha"))]
    db_session.add_all([*members, FeatureFlag(key="mfcentral", environment=settings.environment, on=True, approved_by="ops", at=NOW)])
    db_session.commit()
    yield members
    clear_settings_cache()


def setting(db, key, value, effective=date(2026, 1, 1)):
    db.add(AppSetting(key=f"mfc.quota.{key}", value=value, effective_from=effective, approved_by="ops"))
    db.flush()
    clear_settings_cache()


def hit(db, member, when, reference=None):
    row = MfcHit(member_id=member.id, user_id=member.user_id, request_ref=reference or uuid.uuid4().hex, reserved_at=when)
    db.add(row)
    db.flush()
    return row


def test_flag_off_answers_off_and_allow_list_uses_the_account(db_session, members):
    flag = db_session.query(FeatureFlag).one()
    flag.on = False
    db_session.flush()
    assert check(db_session, members[0].id, NOW).kind == "off"
    flag.allow_list = [str(members[0].user_id)]
    db_session.flush()
    clear_settings_cache()
    assert check(db_session, members[0].id, NOW).kind == "allowed"


def test_allowed_contract_under_every_limit(db_session, members):
    assert asdict(check(db_session, members[0].id, NOW)) == {
        "kind": "allowed", "wait_until": None, "used": 0, "limit": 12000, "can_pull": True,
    }


def test_member_cap_waits_until_oldest_hit_plus_period(db_session, members):
    hit(db_session, members[0], datetime(2026, 12, 1, tzinfo=timezone.utc))
    hit(db_session, members[0], datetime(2026, 12, 3, tzinfo=timezone.utc))
    answer = check(db_session, members[0].id, NOW)
    assert answer.kind == "wait_until" and answer.wait_until == date(2026, 12, 31) and not answer.can_pull


def test_family_cap_waits_until_first_of_next_month(db_session, members):
    setting(db_session, "family_pulls_per_month", 2)
    for day in (1, 3):
        hit(db_session, members[1], datetime(2026, 12, day, tzinfo=timezone.utc))
    answer = check(db_session, members[0].id, NOW)
    assert answer.kind == "wait_until" and answer.wait_until == date(2027, 1, 1)


@pytest.mark.parametrize("count,kind,allowed", [(9, "budget_low", True), (10, "budget_spent", False)])
def test_global_budget_low_or_spent(db_session, members, count, kind, allowed):
    setting(db_session, "yearly_budget", 11)
    setting(db_session, "reserve", 1)
    for _ in range(count):
        hit(db_session, members[2], datetime(2026, 11, 1, tzinfo=timezone.utc))
    answer = check(db_session, members[0].id, NOW)
    assert (answer.kind, answer.can_pull, answer.used, answer.limit) == (kind, allowed, count, 10)


def test_spent_precedes_member_wait_and_flag_off_precedes_spent(db_session, members):
    setting(db_session, "yearly_budget", 2)
    setting(db_session, "reserve", 0)
    for day in (1, 3):
        hit(db_session, members[0], datetime(2026, 12, day, tzinfo=timezone.utc))
    assert check(db_session, members[0].id, NOW).kind == "budget_spent"
    db_session.query(FeatureFlag).one().on = False
    db_session.flush()
    clear_settings_cache()
    assert check(db_session, members[0].id, NOW).kind == "off"


def test_changing_effective_setting_changes_answer_at_once(db_session, members):
    for day in (1, 3):
        hit(db_session, members[0], datetime(2026, 12, day, tzinfo=timezone.utc))
    assert check(db_session, members[0].id, NOW).kind == "wait_until"
    setting(db_session, "member_pulls", 3, date(2026, 12, 4))
    assert check(db_session, members[0].id, NOW).kind == "allowed"


def test_reserving_one_ref_twice_is_one_hit_even_after_cap_is_reached(db_session, members):
    setting(db_session, "member_pulls", 1)
    first = reserve_hit(db_session, members[0].id, "invented-request", NOW)
    again = reserve_hit(db_session, members[0].id, "invented-request", NOW)
    assert first.id == again.id and db_session.query(MfcHit).count() == 1
    with pytest.raises(QuotaRefused) as error:
        reserve_hit(db_session, members[0].id, "another-request", NOW)
    assert error.value.answer.kind == "wait_until"


def test_abandoned_reservation_still_counts_in_annual_usage(db_session, members):
    reserve_hit(db_session, members[0].id, "abandoned-request", datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert usage(db_session, NOW).used == 1
    assert check(db_session, members[0].id, NOW).kind == "allowed"


def test_available_routes_order_and_cas_fallback(db_session, members):
    db_session.add(MemberCoverage(member_id=members[0].id, source="mfcentral", covered_to=date(2026, 12, 1)))
    db_session.flush()
    assert available_routes(db_session, members[0].id, NOW) == ["mfcentral", "cas"]
    assert available_routes(db_session, members[0].id, NOW, mfc_responding=False) == ["cas"]
    assert available_routes(db_session, members[1].id, NOW) == ["cas", "mfcentral"]
    db_session.query(FeatureFlag).one().on = False
    db_session.flush()
    clear_settings_cache()
    assert available_routes(db_session, members[0].id, NOW) == ["cas"]


def test_usage_groups_ist_days_and_member_and_warning_levels(db_session, members):
    setting(db_session, "yearly_budget", 10)
    setting(db_session, "reserve", 0)
    for _ in range(7):
        hit(db_session, members[2], datetime(2026, 12, 1, 20, tzinfo=timezone.utc))
    result = usage(db_session, NOW)
    assert result.used == 7 and result.limit == 10 and result.warn_levels_crossed == [70]
    assert result.by_day == {date(2026, 12, 2): 7} and result.by_member == {members[2].id: 7}


def test_budget_year_start_and_expired_window_are_setting_driven(db_session, members):
    setting(db_session, "year_start", "04-01")
    hit(db_session, members[0], datetime(2026, 3, 31, tzinfo=timezone.utc))
    hit(db_session, members[0], datetime(2026, 4, 1, tzinfo=timezone.utc))
    assert usage(db_session, NOW).used == 1
    assert check(db_session, members[0].id, NOW).kind == "allowed"


def test_lowered_member_cap_waits_until_enough_hits_expire(db_session, members):
    for day in (1, 2, 3):
        hit(db_session, members[0], datetime(2026, 12, day, tzinfo=timezone.utc))
    setting(db_session, "member_pulls", 1)
    answer = check(db_session, members[0].id, NOW)
    assert answer.kind == "wait_until" and answer.wait_until == date(2027, 1, 2)
    assert check(db_session, members[0].id, datetime(2027, 1, 1, tzinfo=timezone.utc)).can_pull is False
    assert check(db_session, members[0].id, datetime(2027, 1, 2, tzinfo=timezone.utc)).can_pull is True
