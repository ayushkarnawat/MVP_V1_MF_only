"""Pure fund lifecycle decisions and the caller's stale-price setting."""
from __future__ import annotations

import re
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.services.admin.settings_admin import SettingSpec, SettingsError, register_setting_spec
from app.services.settings import get_setting


# The six names seeded for the Franklin wind-up scenario (migration 0037).
_FRANKLIN_FROZEN = {
    "franklin india low duration fund", "franklin india ultra short bond fund",
    "franklin india short term income plan", "franklin india credit risk fund",
    "franklin india dynamic accrual fund", "franklin india income opportunities fund",
}
_PORTFOLIO_COUNT = re.compile(r"\s*\(no\.?\s*of\s+segregated\s+portfolios?\s*-\s*\d+\)\s*$", re.I)
_MONTHS = {name: index for index, name in enumerate(
    ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1
)}
_NAMED_DATE = re.compile(r"\b(?:(\d{1,2})\s+)?(Jan\w*|Feb\w*|Mar\w*|Apr\w*|May|Jun\w*|Jul\w*|Aug\w*|Sep\w*|Oct\w*|Nov\w*|Dec\w*)\s+(\d{4})\b", re.I)
_CLOSE_ENDED = re.compile(r"\b(?:FMP|fixed\s+maturity|close[\s-]*ended|interval)\b", re.I)
# Only these can mature: a plain fund whose name has a month and year ("... Jun 2028 Index Fund") is not
# closed by that date. Checked against the name and the SEBI heading.
_FIXED_MATURITY = re.compile(r"\b(?:FMP|fixed\s+maturity|target\s+maturity|fixed\s+term)\b", re.I)
_SIDE_POCKET = re.compile(r"\b(?:segregated\s*(?:portfolio\s*)?-?\s*\d+|side[\s-]*pocket)\b", re.I)
_WOUND_UP = re.compile(r"\b(?:wound|winding)\s+up\b", re.I)


def parse_fmp_maturity(name: str, first_nav_date: date | None) -> tuple[date | None, bool]:
    match = _NAMED_DATE.search(name)
    if match:
        day, month, year = match.groups()
        try:
            month_number = _MONTHS[month[:3].lower()]
            # Month and year only: the LAST day, so a fund sold in full during that month is not marked matured early.
            last_day = monthrange(int(year), month_number)[1] if day is None else int(day)
            return date(int(year), month_number, last_day), False
        except ValueError:
            return None, False
    days = re.search(r"\b(\d[\d,]*)\s+days\b", name, re.I)
    if days and first_nav_date is not None:
        try:
            return first_nav_date + timedelta(days=int(days[1].replace(",", ""))), True
        except OverflowError:
            pass
    return None, False


def is_wound_up(scheme: Scheme, last_nav: Decimal | None) -> bool:
    if last_nav == Decimal("0"):
        return True
    if _WOUND_UP.search(scheme.name):
        return True
    base = scheme.base_name or scheme.name.split(" - ")[0]
    normalized = " ".join(_PORTFOLIO_COUNT.sub("", base).lower().replace("-", " ").split())
    return "franklin templeton" in (scheme.amc_name or "").lower() and normalized in _FRANKLIN_FROZEN


def fund_status(
    scheme: Scheme, units: Decimal, last_nav: Decimal | None,
    last_nav_date: date | None, maturity: date | None, today: date,
    stale_nav_days: int = 30,
) -> Literal["held", "matured", "wound_up", "side_pocket", "no_price"]:
    if (units == 0 and maturity is not None and maturity <= today
            and _FIXED_MATURITY.search(f"{scheme.name} {scheme.sebi_category}")):
        return "matured"
    if _SIDE_POCKET.search(scheme.name):
        return "side_pocket"
    if is_wound_up(scheme, last_nav):
        return "wound_up"
    if last_nav is None or last_nav_date is None:
        return "no_price"
    if _CLOSE_ENDED.search(f"{scheme.name} {scheme.sebi_category}") and (today - last_nav_date).days > stale_nav_days:
        return "no_price"
    return "held"


def _register_stale_nav_days() -> None:
    try:
        register_setting_spec("debt.stale_nav_days", SettingSpec("int", 1, 3650, 30))
    except SettingsError as exc:
        if exc.detail != "setting_spec_exists":
            raise


# At import, not on first use: the admin Settings page lists (and accepts edits to) registered specs only,
# so a lazy registration left this key off until some request happened to read it in that process.
_register_stale_nav_days()


def stale_nav_days(db: Session) -> int:
    _register_stale_nav_days()
    return get_setting(db, "debt.stale_nav_days", 30)
