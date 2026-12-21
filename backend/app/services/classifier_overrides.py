"""Approved, dated classifier overrides stored as JSON text settings."""
import json
import logging
import uuid
from dataclasses import replace
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.app_settings import AppSetting
from app.models.reference import Scheme
from app.services.admin.settings_admin import SETTING_FAMILIES, SettingSpec, register_setting_family
from app.services.fund_classification import AssetClass, ClassSource, DebtType, FundClass

logger = logging.getLogger(__name__)
PREFIX = "classifier.override."
_TAX_CLASSES = {"equity_oriented", "specified", "other_debt", "hybrid", "fof", "gold", "international", "other"}

if PREFIX not in SETTING_FAMILIES:
    register_setting_family(PREFIX, SettingSpec("str"))


def overrides_for(db: Session, *, on: date | None = None) -> dict[uuid.UUID, FundClass]:
    on = on if on is not None else datetime.now(ZoneInfo("Asia/Kolkata")).date()
    rows = db.scalars(select(AppSetting).where(
        AppSetting.key.startswith(PREFIX), AppSetting.approved_by.is_not(None),
        AppSetting.effective_from <= on,
    ).order_by(AppSetting.key, AppSetting.effective_from.desc(), AppSetting.id.desc()))
    seen, result = set(), {}
    for row in rows:
        if row.key in seen:
            continue
        seen.add(row.key)
        try:
            scheme_id = uuid.UUID(row.key.removeprefix(PREFIX))
            value = json.loads(row.value)
            if not isinstance(value, dict) or not isinstance(value.get("reason"), str) or not value["reason"].strip():
                raise ValueError("Missing reason")
            if value["tax_class"] not in _TAX_CLASSES:
                raise ValueError("Invalid tax class")
            asset = AssetClass(value["asset_class"])
            debt_type = DebtType(value["debt_type"]) if value["debt_type"] is not None else None
            if debt_type is not None and asset != AssetClass.DEBT:
                raise ValueError("Debt type on a non-debt fund")
            if "until" in value:
                until = date.fromisoformat(value["until"])
                if until.isoformat() != value["until"]:
                    raise ValueError("Invalid expiry date format")
                if on > until:
                    continue
            fc = FundClass(asset, debt_type, value["tax_class"], ClassSource.OVERRIDE, False)
            scheme = db.get(Scheme, scheme_id)
            if scheme is None:
                raise ValueError("Scheme not found")
            if scheme.tax_class_override:
                fc = replace(fc, tax_class=scheme.tax_class_override)
            result[scheme_id] = fc
        except (ValueError, TypeError, KeyError):
            # Do not log the setting value or its free-text reason.
            logger.warning("CLASS_OVERRIDE_INVALID setting_id=%s", row.id)
    return result
