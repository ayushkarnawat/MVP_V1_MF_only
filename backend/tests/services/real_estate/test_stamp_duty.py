from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.real_estate_ref import StampDutyRule
from app.services.real_estate.stamp_duty import estimate, load_seed, resolve_amount

ON = date(2026, 12, 10)


@pytest.fixture
def seeded(db_session):
    load_seed(db_session)
    return db_session


def prefill(db, **kwargs):
    # Pune is disabled pending sign-off; exercise calculations with supported Mumbai rules.
    args = dict(state_code="MH", property_kind="residential", area_kind="metro_cess", buyer_kind="male", price=Decimal("7500000"), rr_value=None, on=ON)
    return estimate(db, **(args | kwargs))


def test_stamp_duty_only_maharashtra_and_delhi_seeded(seeded):
    assert set(seeded.scalars(select(StampDutyRule.state_code))) == {"MH"}
    assert prefill(seeded, state_code="KA") is None


def test_delhi_returns_none_until_seeded(seeded):
    assert prefill(seeded, state_code="DL") is None


def test_mumbai_is_6_percent_no_local_body_tax(seeded):
    result = prefill(seeded, area_kind="metro_cess")
    assert result.duty_pct == Decimal("5")
    assert result.cess_pct == Decimal("1")
    assert result.stamp_duty == Decimal("450000")
    assert result.total == Decimal("480000")


def test_womens_concession_residential_only_and_lost_with_male_co_owner(seeded):
    # Supported metro rules include only the confirmed-for-this-seed 1% cess.
    assert prefill(seeded, buyer_kind="female").stamp_duty == Decimal("375000")
    assert prefill(seeded, buyer_kind="joint").stamp_duty == Decimal("450000")
    for kind in ("commercial", "land"):
        assert prefill(seeded, buyer_kind="female", property_kind=kind).stamp_duty == prefill(seeded, property_kind=kind).stamp_duty


def test_duty_base_is_max_of_price_and_rr_value(seeded):
    result = prefill(seeded, rr_value=Decimal("9000000"))
    assert result.base_value == Decimal("9000000")
    # Mumbai total is 6% plus capped registration.
    assert result.total == Decimal("570000")
    assert prefill(seeded, rr_value=Decimal("1")).base_value == Decimal("7500000")


def test_registration_capped(seeded):
    assert prefill(seeded).registration == Decimal("30000")
    assert prefill(seeded, price=Decimal("2000000")).registration == Decimal("20000")


def test_fixture_override_beats_prefill(seeded):
    result = prefill(seeded)
    # Mumbai total is 6% plus capped registration.
    assert result.total == Decimal("480000")
    assert resolve_amount(result, override=Decimal("500000")) == Decimal("500000")
    assert resolve_amount(result, override=Decimal("0")) == Decimal("0")
    assert resolve_amount(result) == result.total


def test_rules_keyed_by_kind_buyer_effective_from_and_have_source_url(seeded):
    before = list(seeded.scalars(select(StampDutyRule)))
    load_seed(seeded)
    assert len(list(seeded.scalars(select(StampDutyRule)))) == len(before) == 18
    # Dated seed now carries Act/order sources and disables urban rows.
    assert all(row.source_notification_url for row in before)
    assert all("Article 25(b)" in row.note for row in before)
    assert all(row.effective_from == date(2022, 4, 1) for row in before)
    assert all(row.needs_signoff == (row.area_kind == "urban") for row in before)
    seeded.add(StampDutyRule(state_code="MH", property_kind="residential", area_kind="metro_cess", buyer_kind="male", effective_from=date(2027, 1, 1), duty_pct=Decimal("8"), cess_pct=Decimal("0"), registration_pct=Decimal("1"), registration_cap=Decimal("30000"), source_notification_url="https://example.invalid/synthetic-notification", note="synthetic test"))
    seeded.flush()
    assert prefill(seeded, on=date(2027, 1, 1)).stamp_duty == Decimal("600000")
    assert prefill(seeded).stamp_duty == Decimal("450000")
    assert prefill(seeded, on=date(2022, 3, 31)) is None


def test_money_not_rounded_in_service_and_negative_values_rejected(seeded):
    # 6% metro rate preserves Decimal precision without rounding.
    assert prefill(seeded, price=Decimal("1.2345")).stamp_duty == Decimal("0.074070")
    with pytest.raises(ValueError):
        prefill(seeded, price=Decimal("-1"))
