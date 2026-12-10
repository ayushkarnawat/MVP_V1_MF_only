"""Admin reference data; contact decisions use the owning directory service."""
import uuid
from datetime import date, datetime, timezone
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.app_settings import AppSetting
from app.models.contacts import EscalationEntry, IntermediaryRegister
from app.models.reference import ArnDirectory, Scheme
from app.services.admin.audit import audit
from app.services.admin.roles import has_permission
from app.services.admin.settings_admin import SettingsError, _change, propose_setting
from app.services.contacts import directory_queue


class ReferenceError(SettingsError):
    pass


class TaxClassAdmin(Protocol):
    def list_overrides(self, db: Session) -> list[dict[str, Any]]: ...
    def set_override(self, db: Session, actor: AdminUser, scheme_id: uuid.UUID, *,
                     value: dict[str, Any], effective_from: date, reason: str) -> Any: ...


_tax_class_admin: TaxClassAdmin | None = None


def register_tax_class_admin(impl: TaxClassAdmin) -> None:
    global _tax_class_admin
    _tax_class_admin = impl


def _access(db: Session, actor: AdminUser, permission: str) -> AdminUser:
    current = db.get(AdminUser, actor.id, populate_existing=True)
    if current is None or current.status != "active" or not has_permission(current.role, permission):
        raise ReferenceError(403, "permission_denied")
    return current


def _view(row, fields):
    return {key: getattr(row, key) for key in fields}


_ENTRY_FIELDS = ("id", "kind", "ref_key", "name", "email", "phone", "url", "source_url",
                 "status", "fetched_value", "fetched_at", "verified_by", "verified_on")


def rows(db: Session, actor: AdminUser, tab: str, *, status: str | None = None,
         since: date | None = None, on: date | None = None) -> list[dict[str, Any]]:
    _access(db, actor, "refdata.taxclass" if tab in {"tax_class_overrides", "class_overrides"} else "refdata.edit")
    if tab == "classes_changed":
        from app.services.admin.cron import IST
        from app.services.admin.today_debt import classes_changed
        return classes_changed(db, since=since, on=on if on is not None else datetime.now(IST).date())
    if tab == "sgb_series":
        from app.models.metals import SgbSeries
        from app.services.gold.sgb_schedule import derived_tranches

        series = derived_tranches(db) if status == "derived" else db.scalars(
            select(SgbSeries).order_by(SgbSeries.issue_date, SgbSeries.tranche_code))
        fields = tuple(column.name for column in SgbSeries.__table__.columns)
        result = []
        for row in series:
            item = _view(row, fields)
            for key in ("issue_price", "online_price", "rate_pct"):
                item[key] = str(item[key]) if item[key] is not None else None
            result.append(item)
        return result
    if tab == "sector_map":
        from app.models.reference import SectorMap
        return [_view(row, ("id", "raw_sector", "canonical_sector", "status"))
                for row in db.scalars(select(SectorMap).where(SectorMap.status == "unmapped")
                                     .order_by(SectorMap.raw_sector))]
    if tab == "class_overrides":
        from app.services.classifier_overrides import PREFIX
        result = []
        for row in db.scalars(select(AppSetting).where(
            AppSetting.key.startswith(PREFIX), AppSetting.approved_by.is_not(None),
        ).order_by(AppSetting.key, AppSetting.effective_from.desc(), AppSetting.id.desc())):
            try:
                scheme_id = uuid.UUID(row.key.removeprefix(PREFIX))
            except ValueError:
                continue
            scheme = db.get(Scheme, scheme_id)
            if scheme is not None:
                result.append({"id": row.id, "scheme_id": scheme_id, "name": scheme.name,
                               "value": row.value, "effective_from": row.effective_from,
                               "approved_by": row.approved_by, "reason": row.reason})
        return result
    if tab == "escalation":
        try:
            return [_view(row, _ENTRY_FIELDS) for row in directory_queue.list_queue(db, status=status)]
        except ValueError as exc:
            raise ReferenceError(400, str(exc)) from exc
    if tab == "exit_loads":
        settings = db.scalars(select(AppSetting).where(AppSetting.key.startswith("exit_load."))
                              .order_by(AppSetting.key, AppSetting.effective_from.desc(), AppSetting.id.desc()))
        result = []
        for row in settings:
            try:
                scheme_id = uuid.UUID(row.key.removeprefix("exit_load."))
            except ValueError:
                continue
            scheme = db.get(Scheme, scheme_id)
            if scheme is not None:
                result.append({"id": row.id, "scheme_id": scheme_id, "name": scheme.name,
                               "value": row.value, "effective_from": row.effective_from,
                               "approved_by": row.approved_by})
        return result
    if tab == "tax_class_overrides":
        if _tax_class_admin is None:
            raise ReferenceError(404, "not_available")
        return _tax_class_admin.list_overrides(db)
    if tab == "sebi_registers":
        return [_view(row, ("reg_no", "kind", "name", "valid_from", "valid_to", "synced_at"))
                for row in db.scalars(select(IntermediaryRegister).order_by(IntermediaryRegister.kind, IntermediaryRegister.reg_no))]
    if tab == "arn_cache":
        return [_view(row, ("arn_code", "distributor_name", "status", "valid_till", "last_checked_at", "details_checked_at"))
                for row in db.scalars(select(ArnDirectory).order_by(ArnDirectory.arn_code))]
    raise ReferenceError(404, "not_found")


def decide_entry(db: Session, actor: AdminUser, entry_id: uuid.UUID, *, action: str, reason: str,
                 now: datetime | None = None) -> None:
    with _change(db, actor, "refdata.edit", reason) as actor:
        if action not in {"verify", "keep_old"}:
            raise ReferenceError(400, "invalid_action")
        try:
            row = db.scalar(select(EscalationEntry).where(EscalationEntry.id == entry_id).with_for_update())
            if row is None:
                raise LookupError("Directory entry not found")
            before = _view(row, _ENTRY_FIELDS)
            # Audit JSON contains strings for UUIDs and dates, and a separate
            # snapshot so the later mutation cannot overwrite the before view.
            from fastapi.encoders import jsonable_encoder
            before = jsonable_encoder(before)
            handler = directory_queue.verify_entry if action == "verify" else directory_queue.keep_old_entry
            row = handler(db, entry_id, actor=actor, now=now or datetime.now(timezone.utc))
            audit(db, actor, "reference." + action, str(entry_id), before=before,
                  after=jsonable_encoder(_view(row, _ENTRY_FIELDS)), reason=reason)
        except LookupError as exc:
            raise ReferenceError(404, "not_found") from exc
        except ValueError as exc:
            raise ReferenceError(400, str(exc)) from exc


def set_exit_load(db: Session, actor: AdminUser, scheme_id: uuid.UUID, *, value: dict[str, Any],
                  effective_from: date, reason: str) -> int:
    _access(db, actor, "refdata.edit")
    if db.get(Scheme, scheme_id) is None:
        raise ReferenceError(404, "not_found")
    return propose_setting(db, actor, f"exit_load.{scheme_id}", value,
                           effective_from=effective_from, reason=reason)


def set_tax_class(db: Session, actor: AdminUser, scheme_id: uuid.UUID, *, value: dict[str, Any],
                  effective_from: date, reason: str) -> Any:
    with _change(db, actor, "refdata.taxclass", reason) as actor:
        if _tax_class_admin is None:
            raise ReferenceError(404, "not_available")
        result = _tax_class_admin.set_override(db, actor, scheme_id, value=value,
                                               effective_from=effective_from, reason=reason)
        from fastapi.encoders import jsonable_encoder
        audit(db, actor, "reference.tax_class", str(scheme_id),
              after=jsonable_encoder({"value": value, "effective_from": effective_from}), reason=reason)
        return result
