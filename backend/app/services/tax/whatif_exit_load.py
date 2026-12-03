"""Dated, single-slab exit-load settings. Missing rules remain unknown."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.settings import get_setting


@dataclass(frozen=True)
class ExitLoadRule:
    pct: Decimal
    days: int


def exit_load_for(db: Session, scheme_id: UUID, on: date) -> ExitLoadRule | Literal['none'] | None:
    setting = get_setting(db, f'exit_load.{scheme_id}', {}, on=on)
    if setting.get('none') is True:
        return 'none'
    try:
        if isinstance(setting['pct'], (float, bool)):
            return None
        pct = Decimal(setting['pct'])
        days = setting['days']
        if (not pct.is_finite() or not 0 <= pct <= 100 or
                type(days) is not int or days < 0):
            return None
        return ExitLoadRule(pct, days)
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return None


def lot_exit_load(rule: ExitLoadRule | Literal['none'], purchase_date: date,
                  sale_date: date, sale_value: Decimal) -> Decimal:
    if rule == 'none' or (sale_date - purchase_date).days >= rule.days:
        return Decimal(0)
    return sale_value * rule.pct / 100


def exit_load_ends_in(rule: ExitLoadRule | Literal['none'], purchase_date: date,
                      sale_date: date) -> int | None:
    if rule == 'none':
        return None
    left = (purchase_date + timedelta(days=rule.days) - sale_date).days
    return left if left > 0 else None
