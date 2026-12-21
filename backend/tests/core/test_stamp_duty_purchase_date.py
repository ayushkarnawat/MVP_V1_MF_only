from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.real_estate_ref import StampDutyRule
from app.services.real_estate.stamp_duty import estimate, load_seed


@pytest.fixture
def seeded(db_session):
    load_seed(db_session)
    return db_session


def quote(db, **kwargs):
    args = dict(state_code="MH", property_kind="residential", area_kind="metro_cess",
                buyer_kind="male", price=Decimal("8000000"), rr_value=None, on=date(2022, 4, 1))
    return estimate(db, **(args | kwargs))


@pytest.mark.parametrize("on", [date(2022, 4, 1), date(2026, 6, 1), date(2026, 12, 16)])
def test_metro_cess_residential_male_80_lakh_on_or_after_apr_2022(seeded, on):
    result = quote(seeded, on=on)
    assert result is not None
    assert (result.duty_pct, result.cess_pct) == (Decimal("5"), Decimal("1"))
    assert result.stamp_duty == Decimal("480000")
    assert result.registration == Decimal("30000")
    assert result.total == Decimal("510000")


def test_metro_cess_female_sole_residential_is_one_point_lower(seeded):
    result = quote(seeded, buyer_kind="female")
    assert result is not None
    assert result.duty_pct == Decimal("4")
    assert result.stamp_duty == Decimal("400000")


def test_commercial_female_gets_no_concession(seeded):
    result = quote(seeded, property_kind="commercial", buyer_kind="female")
    assert result is not None
    assert result.stamp_duty == Decimal("480000")


def test_joint_buyer_uses_male_rate(seeded):
    result = quote(seeded, buyer_kind="joint")
    assert result is not None
    assert result.stamp_duty == Decimal("480000")


def test_purchase_before_2022_04_01_returns_none(seeded):
    assert quote(seeded, on=date(2022, 3, 31)) is None


def test_urban_pune_rules_are_disabled_until_signoff(seeded):
    # Reloading must also disable previously loaded availability-date rows.
    seeded.add(StampDutyRule(
        state_code="MH", property_kind="residential", area_kind="urban", buyer_kind="male",
        effective_from=date(2026, 12, 10), duty_pct=Decimal("5"), cess_pct=Decimal("2"),
        registration_pct=Decimal("1"), registration_cap=Decimal("30000"),
        note="third-party guide; verify against the state notification"))
    seeded.flush()
    load_seed(seeded)
    assert quote(seeded, area_kind="urban", on=date(2026, 6, 1)) is None
    assert quote(seeded, area_kind="urban", on=date(2026, 12, 16)) is None


def test_enabling_signoff_row_makes_it_visible(seeded):
    rule = seeded.scalar(select(StampDutyRule).filter_by(
        state_code="MH", property_kind="residential", area_kind="urban", buyer_kind="male"))
    assert rule.needs_signoff is True
    rule.needs_signoff = False
    seeded.flush()
    result = quote(seeded, area_kind="urban", on=date(2026, 6, 1))
    assert result is not None
    assert result.stamp_duty == Decimal("480000")
    load_seed(seeded)
    assert quote(seeded, area_kind="urban", on=date(2026, 6, 1)) is None


def test_delhi_returns_none(seeded):
    assert quote(seeded, state_code="DL") is None


def test_response_has_source_and_kind(seeded):
    result = quote(seeded)
    assert result is not None
    payload = result.model_dump(mode="json")
    assert payload["source_kind"] == "notification"
    assert payload["source_notification_url"] == "https://cdnbbsr.s3waas.gov.in/s36a4cbdaedcbda0fa8ddc7ea32073c475/uploads/2025/11/20251113533056908.pdf"
    female = quote(seeded, buyer_kind="female")
    assert female.source_kind == "order"
    assert female.source_notification_url == "https://cdn.taxguru.in/wp-content/uploads/2021/04/Stamp-Duty-Concession-for-Womens-31-03-2021.pdf"
