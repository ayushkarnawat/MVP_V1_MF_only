"""Member-scoped FIFO selection with explicit blocked units and facts."""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme
from app.services.dashboard.sip import compute_active_sips
from app.services.import_.facts import read_facts
from app.services.import_.unknown_reasons import UnknownReason, unknown_reason_for
from app.services.tax.classes import TaxClass, tax_class_for
from app.services.tax.grandfather import grandfather_nav
from app.services.tax.lots import build_lots
from app.services.tax.replay import long_term_on, term_on
from app.services.tax.rules import rule_for
from app.services.tax.whatif_copy import (
    BLOCKED_FIX, BlockedReason, FACT_BECOMES_LONG, FACT_LOAD_ENDS,
    FACT_OLDEST_LOTS, FACT_SIP, PLEDGES_NOT_CHECKED,
)
from app.services.tax.whatif_exit_load import exit_load_for, exit_load_ends_in, lot_exit_load

ZERO = Decimal(0)


class WhatIfInputError(ValueError):
    def __init__(self, code: str, **ctx):
        self.code, self.ctx = code, ctx
        super().__init__(code)


@dataclass(frozen=True)
class SellInput:
    scheme_id: UUID
    folio_id: UUID | None
    by: Literal['amount', 'units', 'pct']
    value: Decimal


@dataclass(frozen=True)
class BlockedUnit:
    scheme_id: UUID
    folio_id: UUID
    units: Decimal
    value: Decimal
    reason: BlockedReason
    until: date | None = None
    fix: str | None = None


@dataclass(frozen=True)
class SelectedLot:
    folio_id: UUID
    purchase_date: date
    units: Decimal
    cost: Decimal
    grandfathered_cost: Decimal | None
    value: Decimal
    long_term: bool
    load: Decimal | None
    load_ends_in: int | None
    becomes_long_in: int | None


@dataclass(frozen=True)
class Selection:
    lots: list[SelectedLot]
    blocked: list[BlockedUnit]
    facts: list[str]
    holding_value: Decimal
    usable_value: Decimal
    folios: int
    nav_date: date | None = None
    nav: Decimal | None = None


def nav_on_or_before(db: Session, scheme_id: UUID, on: date) -> Decimal | None:
    price = price_on_or_before(db, scheme_id, on)
    return price[0] if price else None


def price_on_or_before(db: Session, scheme_id: UUID, on: date):
    return db.execute(select(NavHistory.nav, NavHistory.date).where(NavHistory.scheme_id == scheme_id,
                     NavHistory.date <= on).order_by(NavHistory.date.desc()).limit(1)).first()


def value_on_grandfather_date(db: Session, scheme_id: UUID, units: Decimal,
                              *, on: date | None = None) -> Decimal | None:
    on = on or datetime.now(ZoneInfo('Asia/Kolkata')).date()
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise WhatIfInputError('scheme_not_found')
    rule = rule_for(db, tax_class_for(scheme, on), on)
    nav = grandfather_nav(db, scheme_id, rule)
    return nav * units if nav is not None else None


def select_lots(db: Session, *, member_id: UUID, sell: SellInput, sale_date: date) -> Selection:
    if sell.by not in ('amount', 'units', 'pct') or not sell.value.is_finite() or sell.value <= ZERO:
        raise WhatIfInputError('invalid_sale')
    scheme = db.get(Scheme, sell.scheme_id)
    if scheme is None:
        raise WhatIfInputError('scheme_not_found')
    lots = [lot for lot in build_lots(db, member_id=member_id, scheme_id=sell.scheme_id, as_of=sale_date)
            if sell.folio_id is None or lot.folio_id == sell.folio_id]
    if not lots:
        raise WhatIfInputError('sale_over_holding', usable_value=ZERO)
    lots.sort(key=lambda lot: (lot.purchase_date or date.min, str(lot.folio_id)))
    price = price_on_or_before(db, sell.scheme_id, sale_date)
    if price is None or price[0] <= ZERO or price[1] < sale_date - timedelta(days=7):
        raise WhatIfInputError('recent_price_missing', scheme_id=sell.scheme_id)
    nav, nav_date = price
    folio_ids = list(dict.fromkeys(lot.folio_id for lot in lots))
    facts_by_folio = read_facts(db, folio_ids)
    facts, blocked, usable = [], [], []
    cls = tax_class_for(scheme, sale_date)
    for folio_id in folio_ids:
        lien = facts_by_folio[folio_id].get('lien')
        if lien is None or lien.state != 'known':
            reason = unknown_reason_for(db, member_id=member_id, folio_id=folio_id, fact='lien',
                                        now=datetime.combine(sale_date, time(), ZoneInfo('Asia/Kolkata')))
            if reason == UnknownReason.NOT_IN_SOURCE and PLEDGES_NOT_CHECKED not in facts:
                facts.append(PLEDGES_NOT_CHECKED)
    for lot in lots:
        rule = rule_for(db, cls, sale_date, bought_on=lot.purchase_date)
        data = facts_by_folio[lot.folio_id]
        lien, redeem = data.get('lien'), data.get('redeem_allowed')
        until, reason, gf = None, None, None
        if lot.purchase_date is None:
            reason = 'unknown_date'
        elif (cls == TaxClass.EQUITY_ORIENTED and 'elss' in scheme.sebi_category.lower()
              and rule.elss_lock_in_years is not None
              and sale_date < lot.purchase_date + relativedelta(years=rule.elss_lock_in_years)):
            reason = 'elss_lock_in'
            until = lot.purchase_date + relativedelta(years=rule.elss_lock_in_years)
        elif lien and lien.state == 'known' and (lien.value is True or
                isinstance(lien.value, dict) and lien.value.get('pledged') is True):
            reason = 'pledged'
        elif redeem and redeem.state == 'known' and redeem.value is False:
            reason = 'redemption_blocked'
        elif (cls == TaxClass.EQUITY_ORIENTED and rule.grandfather_date is not None
              and lot.purchase_date <= rule.grandfather_date):
            if lot.grandfathered_cost is None:
                reason = 'nav_2018_missing'
            else:
                gf = lot.grandfathered_cost
        if reason is not None:
            blocked.append(BlockedUnit(sell.scheme_id, lot.folio_id, lot.units, lot.units * nav,
                                       reason, until, BLOCKED_FIX[reason]))
        else:
            usable.append((lot, rule, gf))
    holding = sum((lot.units * nav for lot in lots), ZERO)
    usable_value = sum((lot.units * nav for lot, _, _ in usable), ZERO)
    requested = (sell.value * nav if sell.by == 'units' else
                 usable_value * sell.value / 100 if sell.by == 'pct' else sell.value)
    if requested > usable_value or (sell.by == 'pct' and sell.value > 100):
        raise WhatIfInputError('sale_over_holding', usable_value=usable_value, blocked=blocked)
    load_rule = exit_load_for(db, sell.scheme_id, sale_date)
    selected, remaining = [], requested
    for lot, rule, gf in usable:
        if remaining <= ZERO:
            break
        value = min(remaining, lot.units * nav)
        units = value / nav
        fraction = units / lot.units
        first_long = long_term_on(lot.purchase_date, rule)
        becomes_long = (first_long - sale_date).days if first_long and first_long > sale_date else None
        ends = exit_load_ends_in(load_rule, lot.purchase_date, sale_date) if load_rule is not None else None
        load = lot_exit_load(load_rule, lot.purchase_date, sale_date, value) if load_rule is not None else None
        selected.append(SelectedLot(lot.folio_id, lot.purchase_date, units, lot.cost * fraction,
                                    gf * fraction if gf is not None else None, value,
                                    term_on(lot.purchase_date, sale_date, rule) == 'long',
                                    load, ends, becomes_long))
        remaining -= value
        if ends is not None:
            facts.append(FACT_LOAD_ENDS.format(n=len(selected), d=ends))
        if becomes_long is not None:
            facts.append(FACT_BECOMES_LONG.format(n=len(selected), d=becomes_long))
    used_folios = len({lot.folio_id for lot in selected})
    if used_folios > 1:
        facts.append(FACT_OLDEST_LOTS.format(n=used_folios))
    for sip in compute_active_sips(db, [member_id], today=sale_date):
        if sip.scheme_id != str(sell.scheme_id) or sip.sip_date > sale_date:
            continue
        day = sip.sip_date.day
        suffix = 'th' if 10 <= day % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th')
        facts.append(FACT_SIP.format(amount=format(Decimal(sip.sip_amount), ',.0f'), day=f'{day}{suffix}'))
    return Selection(selected, blocked, facts, holding, usable_value, used_folios, nav_date, nav)
