import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.services.admin.settings_admin import (
    SettingSpec,
    SettingsError,
    propose_setting,
    register_setting_family,
)
from app.services.settings import get_setting

# P1's RatingBucket is not available in this lane.
RATING_BUCKETS = ("sovereign", "aaa_a1plus", "aa", "a_and_below", "unrated")

try:
    register_setting_family("scenario.", SettingSpec("decimal", Decimal("-100"), Decimal("100")))
except SettingsError as exc:
    if exc.detail != "setting_spec_exists":
        raise


def _read_decimal(db: Session, key: str, on: date | None) -> Decimal | None:
    # get_setting converts using the default's type; None cannot read a Decimal.
    value = get_setting(db, key, Decimal("NaN"), on=on)
    return value if value.is_finite() else None


def get_rate_change_pp(db: Session, scenario_id: uuid.UUID, on: date | None = None) -> Decimal | None:
    return _read_decimal(db, f"scenario.{scenario_id}.rate_change_pp", on)


def get_spread_pp(db: Session, scenario_id: uuid.UUID, on: date | None = None) -> dict[str, Decimal]:
    spreads = {}
    for bucket in RATING_BUCKETS:
        value = _read_decimal(db, f"scenario.{scenario_id}.spread_pp.{bucket}", on)
        if value is not None:
            spreads[bucket] = value
    return spreads


def seed_draft_assumptions(
    db: Session,
    rows: list[tuple[uuid.UUID, str, Decimal]],
    *,
    actor: AdminUser,
    effective_from: date,
    reason: str,
) -> int:
    if actor.role == "owner":
        raise ValueError("An owner cannot seed unapproved scenario drafts")
    for scenario_id, suffix, value in rows:
        propose_setting(db, actor, f"scenario.{scenario_id}.{suffix}", value,
                        effective_from=effective_from, reason=reason)
    return len(rows)
