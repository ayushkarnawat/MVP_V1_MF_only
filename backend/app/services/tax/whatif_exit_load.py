"""Dated, single-slab exit-load settings. Missing rules remain unknown."""
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.reference import SchemeFacts
from app.services.settings import get_setting


@dataclass(frozen=True)
class ExitLoadRule:
    pct: Decimal
    days: int


@dataclass(frozen=True)
class ExitLoadSlabs:
    slabs: tuple[ExitLoadRule, ...]

    def __post_init__(self):
        if len(self.slabs) < 2 or any(a.days >= b.days for a, b in zip(self.slabs, self.slabs[1:])):
            raise ValueError('At least two slabs in ascending day order required')


def exit_load_from_facts(row: SchemeFacts | None, on: date) -> ExitLoadRule | ExitLoadSlabs | Literal['none'] | None:
    if row is None or row.extraction_status != 'extracted' or not isinstance(row.exit_load, list) or not row.exit_load:
        return None
    bounded = []
    seen = set()
    nil_seen = False
    for slab in row.exit_load:
        if not isinstance(slab, dict) or not isinstance(slab.get('pct'), str) or 'days_max' not in slab:
            return None
        try:
            pct = Decimal(slab['pct'])
            if not pct.is_finite() or not 0 <= pct <= 100:
                return None
            if 'effective' in slab:
                effective = slab['effective']
                if not isinstance(effective, str):
                    return None
                parsed = date.fromisoformat(effective)
                if parsed.isoformat() != effective or parsed > on:
                    return None
        except (InvalidOperation, ValueError):
            return None
        days = slab['days_max']
        if days is None:
            if pct != 0 or nil_seen:
                return None
            nil_seen = True
            continue
        if type(days) is not int or days <= 0 or days in seen:
            return None
        seen.add(days)
        bounded.append(ExitLoadRule(pct, days))
    bounded.sort(key=lambda rule: rule.days)
    if not any(rule.pct > 0 for rule in bounded):
        return 'none'
    return bounded[0] if len(bounded) == 1 else ExitLoadSlabs(tuple(bounded))


def exit_load_for(db: Session, scheme_id: UUID, on: date) -> ExitLoadRule | ExitLoadSlabs | Literal['none'] | None:
    return _setting_rule(db, scheme_id, on) or exit_load_from_facts(db.get(SchemeFacts, scheme_id), on)


def _setting_rule(db: Session, scheme_id: UUID, on: date) -> ExitLoadRule | Literal['none'] | None:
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


def lot_exit_load(rule: ExitLoadRule | ExitLoadSlabs | Literal['none'], purchase_date: date,
                  sale_date: date, sale_value: Decimal) -> Decimal:
    if isinstance(rule, ExitLoadSlabs):
        held = (sale_date - purchase_date).days
        return next((sale_value * slab.pct / 100 for slab in rule.slabs if held < slab.days), Decimal(0))
    if rule == 'none' or (sale_date - purchase_date).days >= rule.days:
        return Decimal(0)
    return sale_value * rule.pct / 100


def exit_load_ends_in(rule: ExitLoadRule | ExitLoadSlabs | Literal['none'], purchase_date: date,
                      sale_date: date) -> int | None:
    if isinstance(rule, ExitLoadSlabs):
        days = max((slab.days for slab in rule.slabs if slab.pct > 0), default=0)
        left = (purchase_date + timedelta(days=days) - sale_date).days
        return left if left > 0 else None
    if rule == 'none':
        return None
    left = (purchase_date + timedelta(days=rule.days) - sale_date).days
    return left if left > 0 else None
