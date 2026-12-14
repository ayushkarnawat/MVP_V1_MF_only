"""Scheme details from stored reference facts and dated tax rules."""
from datetime import date
from decimal import Decimal
import re
from typing import Generic, Literal, TypeVar
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models.reference import Scheme, SchemeFacts
from app.services.tax.classes import tax_class_for
from app.services.tax.rules import NoTaxRule, rule_for
from app.services.tax.whatif_exit_load import ExitLoadRule, ExitLoadSlabs, _setting_rule, exit_load_for

T = TypeVar('T')
_SOURCE = re.compile(r'^s3://[^/]+/scheme-docs/[^/]+/(sid|kim|factsheet)/(\d{4}-\d{2})/[^/]+$')


class Fact(BaseModel, Generic[T]):
    state: Literal['known', 'unknown']
    value: T | None


class Identity(BaseModel):
    name: str
    amc_name: str
    category: str
    plan_type: Literal['direct', 'regular'] | None
    option_kind: str | None
    isin: str | None
    isin_reinvest: str | None


class LatestSource(BaseModel):
    kind: Literal['sid', 'kim', 'factsheet']
    month: str


class ExitLoadSlab(BaseModel):
    days_max: int | None
    pct: Decimal


class ExitLoadValue(BaseModel):
    slabs: list[ExitLoadSlab]
    effective: date | None


class FactsReady(BaseModel):
    status: Literal['ready'] = 'ready'
    latest_source: LatestSource | None
    facts_as_of: date | None
    launch_date: Fact[date]
    objective: Fact[str]
    min_lumpsum: Fact[Decimal]
    min_sip: Fact[Decimal]
    lock_in_months: Fact[int]
    exit_load: Fact[ExitLoadValue]
    redemption_days: Fact[int]
    riskometer: Fact[str]
    benchmark_name: Fact[str]


class FactsUnavailable(BaseModel):
    status: Literal['unavailable'] = 'unavailable'
    reason: Literal['no_source', 'nothing_extracted']


class TaxReady(BaseModel):
    status: Literal['ready'] = 'ready'
    tax_class: str
    tax_year: str
    rule_version: str
    effective_from: date
    long_term_after_months: int | None
    slab_based: bool
    stcg_rate_pct: Decimal | None
    ltcg_rate_pct: Decimal | None
    ltcg_exemption: Decimal | None
    stcg_section: str | None
    ltcg_section: str | None


class TaxUnavailable(BaseModel):
    status: Literal['unavailable'] = 'unavailable'
    reason: Literal['no_tax_rule'] = 'no_tax_rule'


class SchemeDetails(BaseModel):
    scheme_id: UUID
    as_of: date
    identity: Identity
    facts: FactsReady | FactsUnavailable
    tax: TaxReady | TaxUnavailable


def _fact(value: T | None) -> Fact[T]:
    if isinstance(value, str) and not value.strip():
        value = None
    return Fact(state='unknown' if value is None else 'known', value=value)


def _facts(db: Session, scheme_id: UUID, row: SchemeFacts | None, on: date) -> FactsReady | FactsUnavailable:
    setting_won = _setting_rule(db, scheme_id, on) is not None
    if row is None or row.extraction_status != 'extracted':
        if not setting_won:
            return FactsUnavailable(reason='no_source')
        # Owner decision 13 (8 Dec 2026): a hand-set exit load still shows the card;
        # with no usable facts row, every other field is unknown and there is no source.
        row = None
    load = exit_load_for(db, scheme_id, on)
    load_value = None
    if load is not None:
        rules = load.slabs if isinstance(load, ExitLoadSlabs) else (load,) if isinstance(load, ExitLoadRule) else ()
        slabs = ([ExitLoadSlab(days_max=None, pct=Decimal('0.00'))] if load == 'none' else [
            ExitLoadSlab(days_max=rule.days, pct=rule.pct) for rule in rules])
        # Preserve the parsed terminal nil slab in the existing facts payload.
        if not setting_won and load != 'none' and any(slab['days_max'] is None for slab in row.exit_load):
            slabs.append(ExitLoadSlab(days_max=None, pct=Decimal('0.00')))
        dates = [] if setting_won else [date.fromisoformat(slab['effective']) for slab in row.exit_load if 'effective' in slab]
        load_value = ExitLoadValue(slabs=slabs, effective=max(dates) if dates else None)
    values = {key: _fact(getattr(row, key, None)) for key in (
        'launch_date', 'objective', 'min_lumpsum', 'min_sip', 'lock_in_months',
        'redemption_days', 'riskometer', 'benchmark_name',
    )}
    values['exit_load'] = _fact(load_value)
    if all(fact.state == 'unknown' for fact in values.values()):
        return FactsUnavailable(reason='nothing_extracted')
    match = _SOURCE.fullmatch(row.source_url or '') if row is not None else None
    source = LatestSource(kind=match[1], month=match[2]) if match else None
    return FactsReady(latest_source=source, facts_as_of=row.as_of if row is not None else None, **values)


def _percent(rate: Decimal | None) -> Decimal | None:
    return Decimal(format((rate * 100).normalize(), 'f')) if rate is not None else None


def scheme_details(db: Session, scheme_id: UUID, *, on: date) -> SchemeDetails:
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, 'Scheme not found.')
    facts = _facts(db, scheme_id, db.get(SchemeFacts, scheme_id), on)
    try:
        tax_class = tax_class_for(scheme, on)
        rule = rule_for(db, tax_class, on)
        tax = TaxReady(tax_class=tax_class, tax_year=rule.tax_year, rule_version=rule.version,
            effective_from=rule.effective_from, long_term_after_months=rule.long_term_months,
            slab_based=rule.slab_based,
            stcg_rate_pct=None if rule.slab_based else _percent(rule.stcg_rate),
            ltcg_rate_pct=None if rule.slab_based else _percent(rule.ltcg_rate),
            ltcg_exemption=rule.ltcg_exemption, stcg_section=rule.stcg_section,
            ltcg_section=rule.ltcg_section)
    except NoTaxRule:
        tax = TaxUnavailable()
    return SchemeDetails(scheme_id=scheme_id, as_of=on,
        identity=Identity(name=scheme.name, amc_name=scheme.amc_name, category=scheme.sebi_category,
            plan_type=scheme.plan_type, option_kind=scheme.option_kind, isin=scheme.isin,
            isin_reinvest=scheme.isin_reinvest), facts=facts, tax=tax)
