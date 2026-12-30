import re
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog, AdminUser
from app.models.app_settings import AppSetting, FeatureFlag
from app.services.admin.audit import audit
from app.services.admin.roles import has_permission
from app.services.settings import KNOWN_FLAG_KEYS as CORE_FLAG_KEYS, clear_settings_cache, get_setting

KNOWN_FLAG_KEYS = (*CORE_FLAG_KEYS, "tutorial_links", "monthly_reminder_email", "news", "nse_symbol_fill")


class SettingsError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


@dataclass(frozen=True)
class SettingSpec:
    kind: Literal["int", "decimal", "time", "bool", "str", "exit_load", "month_day", "percent_list", "corporate_actions", "domain_list", "registrar_map", "packs"]
    min: int | Decimal | None = None
    max: int | Decimal | None = None
    default: Any = None


_SECRET = re.compile(r"secret|key|token|password", re.IGNORECASE)
SETTING_SPECS: dict[str, SettingSpec] = {
    "mfc.quota.yearly_budget": SettingSpec("int", 1, default=12500),
    "mfc.quota.reserve": SettingSpec("int", 0, default=500),
    "mfc.quota.year_start": SettingSpec("month_day", default="01-01"),
    "mfc.quota.warn_levels_pct": SettingSpec("percent_list", default=[70, 90]),
    "mfc.quota.member_period_days": SettingSpec("int", 1, default=30),
    "mfc.quota.member_pulls": SettingSpec("int", 1, default=2),
    "mfc.quota.family_pulls_per_month": SettingSpec("int", 1, default=6),
    "xray.exposure_pct": SettingSpec("decimal", 0, 100, "0.1"),
    "xray.corporate_actions": SettingSpec("corporate_actions", default=[]),
    "admin.session_idle_minutes": SettingSpec("int", 1, 1440, 30),
    "admin.session_max_hours": SettingSpec("int", 1, 24, 8),
    "journal.overlap_rise_pct": SettingSpec("decimal", 0, 100, "10"),
    "journal.stock_line_pct": SettingSpec("decimal", 0, 100, "5"),
    "journal.silence_months": SettingSpec("int", 1, default=12),
    "privacy.due_days": SettingSpec("int", 1, 90, 30),
    "contacts.register_short_pct": SettingSpec("int", 1, 100, 80),
    "admin.invite_expiry_days": SettingSpec("int", 1, 365, 7),
    "admin.flag_approval_max_hours": SettingSpec("int", 1, 8760, 24),
    "freshness.amber_days": SettingSpec("int", 1, 3650, 30),
    "freshness.red_days": SettingSpec("int", 1, 3650, 35),
    "reminders.day_of_month": SettingSpec("int", 1, 31, 10),
    "reminders.weekly_cap": SettingSpec("int", 0, 7, 1),
    "overview.small_holding_pct": SettingSpec("decimal", 0, 100, 2),
    "xray.change_pct": SettingSpec("decimal", 0, 100, "0.25"),
    "xray.highlight_pct": SettingSpec("decimal", 0, 100, 1),
    "xray.highlight_sector_pct": SettingSpec("decimal", 0, 100, 2),
    "vault.storage_mb": SettingSpec("int", 1, 1048576, 500),
    "vault.upload_max_mb": SettingSpec("int", 1, 1048576, 10),
    "vault.request_overdue_hours": SettingSpec("int", 1, default=24),
    "vault.request_expire_hours": SettingSpec("int", 1, default=72),
    "vault.held_cas_hours": SettingSpec("int", 1, 24, 24),
    "vault.sender_allow_list": SettingSpec("domain_list", default=["camsonline.com", "kfintech.com", "nsdl.co.in", "cdslindia.com"]),
    "vault.inbox_per_hour": SettingSpec("int", 1, default=30),
    "vault.registrar_by_amc": SettingSpec("registrar_map", default={}),
    "notify.quiet_from": SettingSpec("time", default="21:00"),
    "notify.quiet_until": SettingSpec("time", default="08:00"),
    "mira.packs_off": SettingSpec("packs", default=[]),
    "mira.questions_a_day": SettingSpec("int", 1, 500, 60),
    "mira.characters": SettingSpec("int", 100, 1000, 500),
}


SETTING_FAMILIES: dict[str, SettingSpec] = {"exit_load.": SettingSpec("exit_load", default={"none": True})}

def _safe_key(key: str) -> None:
    if not key or len(key) > 100 or _SECRET.search(key):
        raise SettingsError(400, "setting_key_refused")


def register_setting_spec(key: str, spec: SettingSpec) -> None:
    _safe_key(key)
    if key in SETTING_SPECS:
        raise SettingsError(409, "setting_spec_exists")
    SETTING_SPECS[key] = spec


def register_setting_family(prefix: str, spec: SettingSpec) -> None:
    _safe_key(prefix)
    if not prefix.endswith("."):
        raise SettingsError(400, "invalid_setting_family")
    if prefix in SETTING_FAMILIES:
        raise SettingsError(409, "setting_spec_exists")
    SETTING_FAMILIES[prefix] = spec


def setting_spec(key: str) -> SettingSpec:
    _safe_key(key)
    spec = SETTING_SPECS.get(key)
    if spec is not None:
        return spec
    for prefix in sorted(SETTING_FAMILIES, key=len, reverse=True):
        if key.startswith(prefix) and key[len(prefix):]:
            return SETTING_FAMILIES[prefix]
    raise SettingsError(400, "unknown_setting")


def _normalize(key: str, value: Any) -> Any:
    _safe_key(key)
    spec = setting_spec(key)
    try:
        if spec.kind == "packs" and isinstance(value, list):
            from app.services.mira.registry import all_skills
            valid_packs = {skill.pack for skill in all_skills()}
            if all(isinstance(pack, str) and pack in valid_packs for pack in value):
                return list(dict.fromkeys(value))
        if spec.kind == "domain_list" and isinstance(value, list):
            label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
            if all(isinstance(domain, str) and len(domain) <= 253 and
                   re.fullmatch(label + r"(?:\." + label + r")+", domain) for domain in value):
                return list(dict.fromkeys(value))
        if spec.kind == "registrar_map" and isinstance(value, dict):
            if all(isinstance(amc, str) and amc.strip() == amc and 0 < len(amc) <= 200 and
                   isinstance(registrar, str) and registrar in {"cams", "kfintech"}
                   for amc, registrar in value.items()):
                return dict(value)
        if spec.kind == "exit_load" and isinstance(value, dict):
            if value == {"none": True} and type(value["none"]) is bool:
                return {"none": True}
            if set(value) == {"pct", "days"} and isinstance(value["pct"], str) and type(value["days"]) is int:
                pct = Decimal(value["pct"])
                if pct.is_finite() and 0 <= pct <= 5 and 1 <= value["days"] <= 1095:
                    return {"pct": str(pct), "days": value["days"]}
        if spec.kind == "month_day" and isinstance(value, str) and re.fullmatch(r"\d{2}-\d{2}", value):
            date.fromisoformat(f"2000-{value}")
            return value
        if spec.kind == "percent_list" and isinstance(value, list) and value:
            if all(type(n) is int and 0 <= n <= 100 for n in value) and value == sorted(set(value)):
                return list(value)
        if spec.kind == "corporate_actions" and isinstance(value, list):
            for item in value:
                if not isinstance(item, dict) or set(item) != {"kind", "from_isin", "to_isins", "effective"}:
                    raise ValueError
                if item["kind"] != "demerger" or not isinstance(item["from_isin"], str) or not item["from_isin"]:
                    raise ValueError
                if not isinstance(item["to_isins"], list) or not item["to_isins"] or not all(isinstance(i, str) and i for i in item["to_isins"]):
                    raise ValueError
                date.fromisoformat(item["effective"])
            return value
        if spec.kind in {"int", "decimal"}:
            if isinstance(value, (bool, float)) or not isinstance(value, (int, str, Decimal)):
                raise ValueError
            number = Decimal(value)
            if not number.is_finite() or (spec.kind == "int" and number != number.to_integral_value()):
                raise ValueError
            if (spec.min is not None and number < spec.min) or (spec.max is not None and number > spec.max):
                raise ValueError
            return int(number) if spec.kind == "int" else str(number)
        if spec.kind == "time" and isinstance(value, str) and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value):
            return value
        if spec.kind == "bool" and type(value) is bool:
            return value
        if spec.kind == "str" and isinstance(value, str):
            return value
    except (ValueError, TypeError, InvalidOperation, OverflowError):
        pass
    raise SettingsError(400, "invalid_setting_value")


def _permit(actor: AdminUser, permission: str) -> None:
    if not has_permission(actor.role, permission):
        raise SettingsError(403, "permission_denied")


@contextmanager
def _change(db: Session, actor: AdminUser, permission: str | None, reason: str) -> Iterator[AdminUser]:
    try:
        if not reason.strip():
            raise SettingsError(400, "reason_required")
        connection = db.connection()
        # Same lock and order as admin management: admin change, rows, audit chain.
        if connection.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(7002)"))
        elif connection.dialect.name == "sqlite":
            if connection.connection.driver_connection.in_transaction:
                connection.exec_driver_sql("UPDATE admin_audit_log SET id=id WHERE 0")
            else:
                connection.exec_driver_sql("BEGIN IMMEDIATE")
        else:
            raise RuntimeError("Unsupported settings database dialect")
        current = db.scalar(select(AdminUser).where(AdminUser.id == actor.id).with_for_update()
                            .execution_options(populate_existing=True))
        if current is None or current.status != "active":
            raise SettingsError(403, "permission_denied")
        if permission is not None:
            _permit(current, permission)
        yield current
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        clear_settings_cache()


def _live_setting(db: Session, key: str, on: date) -> AppSetting | None:
    return db.scalar(select(AppSetting).where(AppSetting.key == key, AppSetting.effective_from <= on,
                                              AppSetting.approved_by.is_not(None))
                     .order_by(AppSetting.effective_from.desc(), AppSetting.id.desc()).limit(1))


def _thresholds(db: Session, key: str, value: Any, on: date) -> None:
    pair = ("freshness.amber_days", "freshness.red_days")
    if key not in pair:
        return
    dates = {on, *db.scalars(select(AppSetting.effective_from).where(AppSetting.key.in_(pair),
                              AppSetting.approved_by.is_not(None), AppSetting.effective_from > on)).all()}
    for day in dates:
        values = {}
        for name in pair:
            row = _live_setting(db, name, day)
            values[name] = row.value if row is not None else SETTING_SPECS[name].default
            if name == key and (row is None or row.effective_from <= on):
                values[name] = value
        if Decimal(str(values[pair[0]])) >= Decimal(str(values[pair[1]])):
            raise SettingsError(400, "amber_must_be_less_than_red")


def _setting_view(row: AppSetting) -> dict[str, Any]:
    return {"id": row.id, "key": row.key, "value": row.value, "effective_from": row.effective_from.isoformat(),
            "set_by": row.set_by, "approved_by": row.approved_by}


def _setting(db: Session, row_id: int) -> AppSetting:
    row = db.get(AppSetting, row_id, populate_existing=True)
    if row is None:
        raise SettingsError(404, "setting_not_found")
    return row


def _pending_setting(db: Session, row: AppSetting) -> None:
    rejected = db.scalar(select(AdminAuditLog.id).where(AdminAuditLog.action == "settings.reject",
                                                       AdminAuditLog.target == f"setting:{row.id}").limit(1))
    if row.approved_by is not None or rejected is not None:
        raise SettingsError(409, "setting_not_pending")


def propose_setting(db: Session, actor: AdminUser, key: str, value: Any, *, effective_from: date, reason: str) -> int:
    with _change(db, actor, "settings.draft", reason) as actor:
        value = _normalize(key, value)
        _thresholds(db, key, value, effective_from)
        previous = _live_setting(db, key, effective_from)
        before = _setting_view(previous) if previous is not None else {"key": key, "value": setting_spec(key).default}
        row = AppSetting(key=key, value=value, effective_from=effective_from, reason=reason, set_by=str(actor.id),
                         approved_by=str(actor.id) if actor.role == "owner" else None)
        db.add(row)
        db.flush()
        audit(db, actor, "settings.propose", f"setting:{row.id}", before=before, after=_setting_view(row), reason=reason)
        row_id = row.id
    return row_id


def approve_setting(db: Session, actor: AdminUser, row_id: int, *, reason: str) -> None:
    with _change(db, actor, "settings.approve", reason) as actor:
        row = _setting(db, row_id)
        _pending_setting(db, row)
        value = _normalize(row.key, row.value)
        _thresholds(db, row.key, value, row.effective_from)
        newer = _live_setting(db, row.key, row.effective_from)
        if newer is not None and newer.effective_from == row.effective_from and newer.id > row.id:
            raise SettingsError(409, "setting_proposal_stale")
        before = _setting_view(row)
        row.approved_by = str(actor.id)
        audit(db, actor, "settings.approve", f"setting:{row.id}", before=before, after=_setting_view(row), reason=reason)


def reject_setting(db: Session, actor: AdminUser, row_id: int, *, reason: str) -> None:
    with _change(db, actor, "settings.approve", reason) as actor:
        row = _setting(db, row_id)
        _pending_setting(db, row)
        before = _setting_view(row)
        audit(db, actor, "settings.reject", f"setting:{row.id}", before=before,
              after={**before, "rejected": True}, reason=reason)


def rollback_setting(db: Session, actor: AdminUser, key: str, to_row_id: int, *, effective_from: date, reason: str) -> int:
    with _change(db, actor, "settings.approve", reason) as actor:
        source = _setting(db, to_row_id)
        if source.key != key or source.approved_by is None:
            raise SettingsError(409, "rollback_source_not_approved")
        value = _normalize(key, source.value)
        _thresholds(db, key, value, effective_from)
        previous = _live_setting(db, key, effective_from)
        before = _setting_view(previous) if previous is not None else {"key": key, "value": setting_spec(key).default}
        row = AppSetting(key=key, value=value, effective_from=effective_from, reason=reason,
                         set_by=str(actor.id), approved_by=str(actor.id))
        db.add(row)
        db.flush()
        audit(db, actor, "settings.rollback", f"setting:{row.id}", before=before, after=_setting_view(row), reason=reason)
        row_id = row.id
    return row_id


def _flag_key(key: str, environment: str) -> None:
    _safe_key(key)
    if key not in KNOWN_FLAG_KEYS or environment not in {"staging", "production"}:
        raise SettingsError(400, "unknown_flag_or_environment")


def _live_flag(db: Session, key: str, environment: str) -> FeatureFlag | None:
    return db.scalar(select(FeatureFlag).where(FeatureFlag.key == key, FeatureFlag.environment == environment,
                                               FeatureFlag.approved_by.is_not(None))
                     .order_by(FeatureFlag.at.desc(), FeatureFlag.id.desc()).limit(1))


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _next_flag_at(db: Session, key: str, environment: str) -> datetime:
    latest = db.scalar(select(func.max(FeatureFlag.at)).where(FeatureFlag.key == key, FeatureFlag.environment == environment))
    now = datetime.now(timezone.utc)
    return max(now, _utc(latest) + timedelta(microseconds=1)) if latest is not None else now


def _flag_view(row: FeatureFlag) -> dict[str, Any]:
    return {"id": row.id, "key": row.key, "environment": row.environment, "on": row.on,
            "allow_list": list(row.allow_list), "set_by": row.set_by, "approved_by": row.approved_by}


def _flag_before(db: Session, key: str, environment: str) -> dict[str, Any]:
    previous = _live_flag(db, key, environment)
    return _flag_view(previous) if previous is not None else {"key": key, "environment": environment, "on": False, "allow_list": []}


def propose_flag(db: Session, actor: AdminUser, key: str, environment: str, on: bool,
                 allow_list: list[uuid.UUID | str], *, reason: str) -> int:
    with _change(db, actor, None, reason) as actor:
        _flag_key(key, environment)
        _permit(actor, "flags.edit_production" if environment == "production" else "flags.edit_staging")
        if type(on) is not bool:
            raise SettingsError(400, "invalid_flag_value")
        try:
            accounts = sorted({str(uuid.UUID(str(value))) for value in allow_list})
        except (ValueError, TypeError, AttributeError):
            raise SettingsError(400, "invalid_account_id") from None
        before = _flag_before(db, key, environment)
        row = FeatureFlag(key=key, environment=environment, on=on, allow_list=accounts, set_by=str(actor.id),
                           approved_by=str(actor.id) if environment == "staging" else None, at=_next_flag_at(db, key, environment))
        db.add(row)
        db.flush()
        audit(db, actor, "flags.propose", f"flag:{row.id}", before=before, after=_flag_view(row), reason=reason)
        row_id = row.id
    return row_id


def approve_flag(db: Session, actor: AdminUser, row_id: int, *, reason: str) -> None:
    with _change(db, actor, None, reason) as actor:
        row = db.get(FeatureFlag, row_id, populate_existing=True)
        if row is None:
            raise SettingsError(404, "flag_not_found")
        _flag_key(row.key, row.environment)
        _permit(actor, "flags.edit_production" if row.environment == "production" else "flags.edit_staging")
        if row.approved_by is not None:
            raise SettingsError(409, "flag_not_pending")
        if row.environment == "production":
            now = datetime.now(timezone.utc)
            max_hours = get_setting(db, "admin.flag_approval_max_hours", 24, on=now.date())
            if now - _utc(row.at) > timedelta(hours=max_hours):
                raise SettingsError(409, "flag_proposal_expired")
            if row.set_by == str(actor.id):
                raise SettingsError(403, "second_owner_required")
            try:
                proposer_id = uuid.UUID(row.set_by)
            except (ValueError, TypeError, AttributeError):
                raise SettingsError(403, "active_owner_proposer_required") from None
            proposer = db.get(AdminUser, proposer_id, populate_existing=True)
            if proposer is None or proposer.role != "owner" or proposer.status != "active":
                raise SettingsError(403, "active_owner_proposer_required")
        latest = _live_flag(db, row.key, row.environment)
        if latest is not None and (_utc(latest.at), latest.id) > (_utc(row.at), row.id):
            raise SettingsError(409, "flag_proposal_stale")
        before = _flag_view(row)
        row.approved_by = str(actor.id)
        audit(db, actor, "flags.approve", f"flag:{row.id}", before=before, after=_flag_view(row), reason=reason)


def kill_switch(db: Session, actor: AdminUser, key: str, environment: str, *, reason: str) -> int:
    with _change(db, actor, "flags.edit_production", reason) as actor:
        _flag_key(key, environment)
        before = _flag_before(db, key, environment)
        row = FeatureFlag(key=key, environment=environment, on=False, allow_list=[], set_by=str(actor.id),
                           approved_by=str(actor.id), at=_next_flag_at(db, key, environment))
        db.add(row)
        db.flush()
        audit(db, actor, "flags.kill", f"flag:{row.id}", before=before, after=_flag_view(row), reason=reason)
        row_id = row.id
    return row_id
