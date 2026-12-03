"""Read-only tax-year reports over the tax replay and stored NAVs."""
import asyncio
import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.models.user import HouseholdMember
from app.services.dashboard.nav import get_navs_on_or_before
from app.services.tax.classes import TaxClass
from app.services.tax.estimate import MemberEstimate, ZERO, _estimate
from app.services.tax.lots import IncomeLine, build_lots, income_lines, realised_sales
from app.services.tax.profiles import member_tax_profile
from app.services.tax.replay import cost_for_tax, long_term_on
from app.services.tax.rules import NoTaxRule, rule_for


@dataclass(frozen=True)
class LotLine:
    member_id: UUID
    folio_id: UUID
    scheme_id: UUID
    sale_txn_id: UUID | None
    fund: str
    amc: str
    isin: str | None
    bought: date | None
    sold: date | None
    units: Decimal
    cost: Decimal | None
    value: Decimal | None
    grandfathered: bool
    grandfathered_value: Decimal | None
    cost_for_tax: Decimal | None
    term: str
    gain: Decimal | None
    long_term_on: date | None
    rule_version: str
    tax_class: TaxClass


@dataclass(frozen=True)
class AmcGain:
    amc: str
    long_term: Decimal
    short_term: Decimal
    lt_pct: Decimal
    st_pct: Decimal


@dataclass(frozen=True)
class MemberTaxPart:
    member_id: UUID
    name: str
    estimate: MemberEstimate
    realised: list[LotLine]
    unrealised: list[LotLine]
    unknown: list[LotLine]
    income: list[IncomeLine]
    tds_total: Decimal


@dataclass(frozen=True)
class TaxReport:
    tax_year: str
    rule_version: str
    rule_reviewed: str | None
    parts: list[MemberTaxPart]
    realised_st: Decimal
    realised_lt: Decimal
    lt_exempt: Decimal
    lt_taxable: Decimal
    estimated_tax: Decimal
    unrealised: Decimal | None
    unrealised_lt: Decimal | None
    unrealised_st: Decimal | None
    by_amc: list[AmcGain]
    slab_missing_names: list[str]
    nav_date: date | None


def tax_year_bounds(tax_year: str) -> tuple[date, date]:
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}', tax_year):
        raise ValueError('Invalid tax year')
    year = int(tax_year[:4])
    if not 1 <= year < 9999 or int(tax_year[-2:]) != (year+1) % 100:
        raise ValueError('Invalid tax year')
    return date(year, 4, 1), date(year+1, 3, 31)


def available_tax_years(db: Session, *, today: date) -> list[str]:
    rows = db.scalars(select(TaxRuleRow.tax_year).where(
        TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED)),
        TaxRuleRow.effective_from <= today)).all()
    return sorted({year for year in rows if tax_year_bounds(year)[0] <= today}, reverse=True)


def _amc_gains(lines: list[LotLine]) -> list[AmcGain]:
    gains = defaultdict(lambda: [ZERO, ZERO])
    for line in lines:
        gains[line.amc][line.term != 'long'] += line.gain
    maximum = max((max(lt, ZERO)+max(st, ZERO) for lt, st in gains.values()), default=ZERO)
    unit = Decimal(10) ** (maximum.adjusted()-1) if maximum else Decimal(1)
    scale = (maximum / unit).to_integral_value(rounding=ROUND_CEILING) * unit
    def pct(value):
        return (max(value,ZERO)*100/scale).quantize(Decimal('.0001'), rounding=ROUND_HALF_UP) if scale else ZERO
    return [AmcGain(amc, lt, st, pct(lt), pct(st)) for amc, (lt, st) in
            sorted(gains.items(), key=lambda item: (-sum(item[1]), item[0]))]


def tax_report(db: Session, *, member_ids: Sequence[UUID], tax_year: str,
               today: date | None = None) -> TaxReport:
    today = today or datetime.now(ZoneInfo('Asia/Kolkata')).date()
    start, end = tax_year_bounds(tax_year)
    if tax_year not in available_tax_years(db, today=today):
        raise NoTaxRule(f'No rules for {tax_year}')
    on = min(today, end)
    # Preserve caller order and prevent duplicate member ids pooling exemptions.
    ids = list(dict.fromkeys(member_ids))
    members = {m.id:m for m in db.scalars(select(HouseholdMember).where(HouseholdMember.id.in_(ids)))}
    if set(ids) != set(members):
        raise LookupError('Member not found')
    sales = realised_sales(db, member_ids=ids, from_date=start, to_date=on)
    income = income_lines(db, member_ids=ids, from_date=start, to_date=on)
    open_lots = {mid:build_lots(db, member_id=mid, as_of=on) for mid in ids}
    scheme_ids = {s.scheme_id for s in sales} | {lot.scheme_id for lots in open_lots.values() for lot in lots}
    schemes = {s.id:s for s in db.scalars(select(Scheme).where(Scheme.id.in_(scheme_ids)))}
    held_ids = {lot.scheme_id for lots in open_lots.values() for lot in lots}
    prices = asyncio.run(get_navs_on_or_before(db, [(schemes[sid], on) for sid in sorted(held_ids)],
                                             stored_only=True)) if held_ids else {}
    defaults = {'equity_st':rule_for(db, TaxClass.EQUITY_ORIENTED, on),
                'equity_lt':rule_for(db, TaxClass.EQUITY_ORIENTED, on),
                'slab':rule_for(db, TaxClass.SPECIFIED, on),
                'other_lt':rule_for(db, TaxClass.HYBRID, on)}
    parts = []
    versions = set()
    for mid in ids:
        realised, unrealised, unknown, estimate_parts, dated_rules = [], [], [], [], []
        for sale in sales:
            if sale.member_id != mid:
                continue
            scheme = schemes[sale.scheme_id]
            for part in sale.parts:
                rule = rule_for(db, sale.tax_class, sale.sale_date, bought_on=part.purchase_date)
                line = LotLine(mid, sale.folio_id, sale.scheme_id, sale.sale_txn_id, scheme.name,
                    scheme.amc_name, scheme.isin, part.purchase_date, sale.sale_date, part.units,
                    part.cost if part.cost_known and part.purchase_date else None, part.sale_value,
                    part.grandfathered_value is not None, part.grandfathered_value, part.cost_for_tax,
                    part.term, part.gain, long_term_on(part.purchase_date,rule), part.rule_version,sale.tax_class)
                versions.add(part.rule_version)
                (unknown if line.cost is None or line.term == 'unknown' or line.gain is None else realised).append(line)
                estimate_parts.append(part)
                dated_rules.append(rule)
        for lot in open_lots[mid]:
            scheme = schemes[lot.scheme_id]
            price = prices.get(lot.scheme_id)
            value = lot.units * price[0] if price else None
            rule = rule_for(db, lot.tax_class, on, bought_on=lot.purchase_date)
            gf_missing = (rule.grandfather_date is not None and lot.purchase_date is not None
                          and lot.purchase_date <= rule.grandfather_date and lot.grandfathered_cost is None)
            known = lot.cost_known and lot.purchase_date is not None
            taxable_cost = cost_for_tax(lot.cost,lot.grandfathered_cost,value) if known and value is not None and not gf_missing else None
            line = LotLine(mid,lot.folio_id,lot.scheme_id,None,scheme.name,scheme.amc_name,scheme.isin,
                lot.purchase_date,None,lot.units,lot.cost if known else None,value,
                lot.grandfathered_cost is not None,lot.grandfathered_cost,taxable_cost,lot.term,
                value-taxable_cost if taxable_cost is not None else None,lot.long_term_on,lot.rule_version,lot.tax_class)
            versions.add(lot.rule_version)
            (unknown if not known or gf_missing else unrealised).append(line)
        profile = member_tax_profile(db,mid,on=on)
        estimate = _estimate(mid,estimate_parts,defaults,profile,dated_rules)
        member_income = [line for line in income if line.member_id == mid]
        parts.append(MemberTaxPart(mid,members[mid].name,estimate,realised,unrealised,unknown,member_income,
                                   sum((line.amount for line in member_income if line.kind == 'tds'),ZERO)))
    versions = versions or {rule.version for rule in defaults.values()}
    rule_rows = db.scalars(select(TaxRuleRow).where(TaxRuleRow.version_label.in_(versions),
        TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE,TaxRuleStatus.RETIRED)))).all()
    notes = sorted({row.approval_note for row in rule_rows if row.approval_note})
    all_realised = [line for part in parts for line in part.realised]
    all_open = [line for part in parts for line in part.unrealised]
    def unrealised_sum(term=None):
        lines = [line for line in all_open if term is None or line.term == term]
        return None if any(line.gain is None for line in lines) else sum((line.gain for line in lines),ZERO)
    return TaxReport(tax_year,', '.join(sorted(versions)),'; '.join(notes) or None,parts,
        sum((line.gain for line in all_realised if line.term == 'short'),ZERO),
        sum((line.gain for line in all_realised if line.term == 'long'),ZERO),
        sum((part.estimate.exempt_used for part in parts),ZERO),
        sum((part.estimate.lt_taxable for part in parts),ZERO),
        sum((part.estimate.total for part in parts),ZERO),unrealised_sum(),unrealised_sum('long'),unrealised_sum('short'),
        _amc_gains(all_realised),[part.name for part in parts if part.estimate.slab_missing],
        min((price[1] for price in prices.values() if price is not None),default=None))
