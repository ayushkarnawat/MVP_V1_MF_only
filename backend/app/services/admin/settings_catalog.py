from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.admin import AdminUser
from app.services.admin.roles import has_permission
from app.services.admin.settings_admin import KNOWN_FLAG_KEYS, SETTING_SPECS, SettingsError, setting_spec


class HistoryRow(BaseModel):
    value: Any
    from_: date | None
    by: str | None
    reason: str | None
    state: Literal["now", "scheduled", "past", "seed"]


class SettingRow(HistoryRow):
    key: str
    # fix/admin-rc7: what the key accepts, so the page draws a switch, a number box with its range,
    # a time box or a JSON box. min and max are strings because decimals must not become floats.
    kind: str | None = None
    min: str | None = None
    max: str | None = None


def history(db: Session, key: str, *, today: date | None = None) -> list[HistoryRow]:
    spec = setting_spec(key)
    today = today or date.today()
    approved = db.scalars(select(AppSetting).where(AppSetting.key == key, AppSetting.approved_by.is_not(None))
                         .order_by(AppSetting.effective_from.desc(), AppSetting.id.desc())).all()
    live = next((r.id for r in approved if r.effective_from <= today), None)
    return [HistoryRow(value=r.value, from_=r.effective_from, by=r.set_by, reason=r.reason,
                       state="now" if r.id == live else "scheduled" if r.effective_from > today else "past")
            for r in approved] + [HistoryRow(value=spec.default, from_=None, by=None, reason=None, state="seed")]


def rows(db: Session, today: date) -> list[SettingRow]:
    keys = set(SETTING_SPECS) | set(db.scalars(select(AppSetting.key).distinct()))
    result = []
    for key in sorted(keys):
        try:
            versions = history(db, key, today=today)
        except SettingsError:
            continue
        current = next((r for r in versions if r.state == "now"), versions[-1])
        spec = setting_spec(key)
        result.append(SettingRow(key=key, **current.model_dump(), kind=spec.kind,
                                 min=None if spec.min is None else str(spec.min),
                                 max=None if spec.max is None else str(spec.max)))
    return result


class FlagCell(BaseModel):
    on: bool
    editable: bool


class FlagRow(BaseModel):
    key: str
    label: str
    note: str
    cells: dict[str, FlagCell]
    last_change: datetime | None


def flags(db: Session, actor: AdminUser) -> list[FlagRow]:
    result = []
    for key in KNOWN_FLAG_KEYS:
        approved = db.scalars(select(FeatureFlag).where(FeatureFlag.key == key, FeatureFlag.environment == settings.environment, FeatureFlag.approved_by.is_not(None))
                             .order_by(FeatureFlag.at.desc(), FeatureFlag.id.desc())).all()
        cells = {}
        for environment in ("local", "staging", "production"):
            row = next((r for r in approved if r.environment == environment), None)
            cells[environment] = FlagCell(on=row.on if row else False, editable=environment == settings.environment and environment != "local" and
                has_permission(actor.role, f"flags.edit_{environment}"))
        result.append(FlagRow(key=key, label={"mfcentral": "MF Central", "vault_forwarding": "Vault forwarding",
            "scenario_hypotheticals": "Scenario hypotheticals", "tutorial_links": "Tutorial links",
            "monthly_reminder_email": "Monthly reminder email", "news": "News", "nse_symbol_fill": "NSE symbol fill",
            "gold": "Gold", "real_estate": "Real estate",
                "assets.minors_enabled": "Minors' assets", "mira": "Mira",
                "mira_model": "Mira: language model", "mira_checker": "Mira: checker",
                "mira_suggestions": "Mira: suggestions", "mira_voice": "Mira: voice",
                "mira_pictures": "Mira: pictures"}[key],
            note="Only the current environment can be changed here.", cells=cells,
            last_change=approved[0].at if approved else None))
    return result
