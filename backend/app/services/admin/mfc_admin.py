import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.services import mfc_quota
from app.services.admin.settings_admin import SETTING_SPECS
from app.services.settings import get_setting


class MfcPage(BaseModel):
    used: int
    limit: int
    pct: str
    by_day: dict[date, int]
    by_member: dict[uuid.UUID, int]
    policy: dict[str, Any]


def page(db: Session, now: datetime) -> MfcPage:
    usage = mfc_quota.usage(db, now)
    today = now.astimezone(ZoneInfo("Asia/Kolkata")).date()
    return MfcPage(used=usage.used, limit=usage.limit,
        pct=str(Decimal(usage.used) * 100 / usage.limit) if usage.limit else "0",
        by_day=usage.by_day, by_member=usage.by_member,
        policy={key: get_setting(db, key, spec.default, on=today)
                for key, spec in SETTING_SPECS.items() if key.startswith("mfc.quota.")})
