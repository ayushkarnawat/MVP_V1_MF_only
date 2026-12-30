import logging
import uuid
from copy import deepcopy
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from time import monotonic
from typing import Any, TypeVar, cast
from weakref import WeakKeyDictionary
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.orm import Session

from app.config import settings
from app.models.app_settings import AppSetting, FeatureFlag

T = TypeVar("T")
logger = logging.getLogger(__name__)
_clock = monotonic
_MISSING = object()
_setting_cache: WeakKeyDictionary[Engine | Connection, dict[tuple[str, date], tuple[float, Any]]] = WeakKeyDictionary()
_flag_cache: WeakKeyDictionary[Engine | Connection, dict[tuple[str, str], tuple[float, Any]]] = WeakKeyDictionary()

KNOWN_SETTING_KEYS: dict[str, tuple[Any, str]] = {
    "admin.invite_expiry_days": (7, "days"),
    "admin.flag_approval_max_hours": (24, "hours"),
    "freshness.amber_days": (30, "days"),
    "freshness.red_days": (35, "days"),
    "reminders.day_of_month": (10, "day of month"),
    "reminders.weekly_cap": (1, "emails per week"),
    "overview.small_holding_pct": (2, "%"),
    "xray.change_pct": (Decimal("0.25"), "%"),
    "xray.highlight_pct": (1, "%"),
    "xray.highlight_sector_pct": (2, "%"),
    "vault.storage_mb": (500, "MB"),
    "vault.upload_max_mb": (10, "MB"),
    "notify.quiet_from": ("21:00", "IST"),
    "notify.quiet_until": ("08:00", "IST"),
    "gold.making_pct.jewellery": (12, "%"),
    "gold.making_pct.coin": (3, "%"),
    "gold.making_pct.bar": (1, "%"),
    "gold.purity_factor.22k": (Decimal("0.916"), "factor"),
    "gold.purity_factor.18k": (Decimal("0.750"), "factor"),
    "gold.purity_factor.14k": (Decimal("0.585"), "factor"),
    "gold.anchor_warn_days": (45, "days"),
    "gold.anchor_low_confidence_days": (60, "days"),
    "gold.anchor_stop_days": (120, "days"),
    "gold.min_clean_etfs": (3, "ETFs"),
    "gold.unit_break_factor": (3, "factor"),
    "gold.median_outlier_pct": (3, "%"),
    "gold.spread_alert_pct": (Decimal("0.30"), "%"),
    "gold.outlier_mad_k": (Decimal("3.5"), "factor"),
    "gold.outlier_floor_pct": (Decimal("0.10"), "%"),
    "gold.outlier_max_trim_pct": (Decimal("20"), "%"),
    "re.index_estimate_enabled": (True, "flag"),
    "gold.stale_business_days": (3, "business days"),
    "metal.rate_chain": (["etf_nav_derived", "admin_manual"], "providers"),
    "assets.xirr_valuation_max_age_months": (12, "months"),
    "re.value_nudge_months": (12, "months"),
    "re.reminder_repeat_months": (6, "months"),
    "re.nhb_link_ratio_by2018_to_by2024": (None, "ratio"),
    "reminders.family_weekly_cap": (1, "prompts per week"),
    "reminders.sgb_maturity_days": (60, "days"),
    "reminders.loan_balance_months": (6, "months"),
    "mira.packs_off": ([], "packs"),
    "mira.questions_a_day": (60, "questions"),
    "mira.characters": (500, "characters"),
}
KNOWN_FLAG_KEYS: tuple[str, ...] = ("mfcentral", "vault_forwarding", "scenario_hypotheticals", "gold", "real_estate", "assets.minors_enabled", "mira", "mira_model", "mira_checker", "mira_suggestions", "mira_voice", "mira_pictures")


def clear_settings_cache() -> None:
    _setting_cache.clear()
    _flag_cache.clear()


def _convert(value: Any, default: T) -> T:
    target = type(default)
    if target is bool:
        if isinstance(value, bool):
            return cast(T, value)
        if isinstance(value, (str, int)):
            text = str(value).lower()
            if text in ("true", "1"):
                return cast(T, True)
            if text in ("false", "0"):
                return cast(T, False)
        raise ValueError
    if target in (Decimal, int):
        number = Decimal(str(value))
        if not number.is_finite() or (target is int and number != number.to_integral_value()):
            raise ValueError
        return cast(T, int(number) if target is int else number)
    if target is date:
        return cast(T, date.fromisoformat(value))
    if target in (list, dict):
        if not isinstance(value, target):
            raise ValueError
        return cast(T, deepcopy(value))
    if target is str:
        return cast(T, str(value))
    raise ValueError


def get_setting(db: Session, key: str, default: T, *, on: date | None = None) -> T:
    on = on if on is not None else datetime.now(ZoneInfo("Asia/Kolkata")).date()
    cache = _setting_cache.setdefault(db.get_bind(), {})
    cache_key = (key, on)
    now = _clock()
    cached = cache.get(cache_key)
    if cached is None or now - cached[0] >= 60:
        row = db.execute(
            select(AppSetting.value)
            .where(AppSetting.key == key, AppSetting.effective_from <= on, AppSetting.approved_by.is_not(None))
            .order_by(AppSetting.effective_from.desc(), AppSetting.id.desc())
            .limit(1)
        ).first()
        value = deepcopy(row[0]) if row is not None else _MISSING
        cache[cache_key] = (now, value)
    else:
        value = cached[1]
    if value is _MISSING:
        return default
    try:
        return _convert(value, default)
    except (ValueError, TypeError, InvalidOperation, OverflowError):
        logger.warning("SETTING_BAD_VALUE key=%s", key)
        return default


class FlagReadError(RuntimeError):
    """Invalid flag data; database and programming errors must propagate."""


def flag_enabled(db: Session, key: str, *, account_id: uuid.UUID | None = None) -> bool:
    cache = _flag_cache.setdefault(db.get_bind(), {})
    cache_key = (key, settings.environment)
    now = _clock()
    cached = cache.get(cache_key)
    if cached is None or now - cached[0] >= 60:
        row = db.execute(
            select(FeatureFlag.on, FeatureFlag.allow_list)
            .where(FeatureFlag.key == key, FeatureFlag.environment == settings.environment, FeatureFlag.approved_by.is_not(None))
            .order_by(FeatureFlag.at.desc(), FeatureFlag.id.desc())
            .limit(1)
        ).first()
        if row is not None and (
            not isinstance(row[0], bool) or not isinstance(row[1], list)
            or not all(isinstance(account, str) for account in row[1])
        ):
            raise FlagReadError("Invalid feature flag value")
        value = (row[0], tuple(row[1])) if row is not None else (False, ())
        cache[cache_key] = (now, value)
    else:
        value = cached[1]
    enabled, allow_list = value
    return enabled or (account_id is not None and str(account_id) in allow_list)
