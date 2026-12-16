"""Read-only tax-year reports over the tax replay and stored NAVs."""
import asyncio
import re
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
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
from app.services.tax.classes import TaxClass, tax_class_for
from app.services.tax.availability import NOT_INCLUDED_TEXT, UnavailableFund
from app.services.tax.estimate import MemberEstimate, ZERO, _estimate
from app.services.tax.lots import IncomeLine, build_lots, income_lines, realised_sales, replay_warnings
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
    reason: str | None = None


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
    warnings: list[str] = field(default_factory=list)
    unavailable_lots: list[LotLine] = field(default_factory=list)


@dataclass(frozen=True)
class NotIncluded:
    """Tax D4: one fund's sales or holdings, for one member and one reason, left out of the totals."""
    member_id: UUID
    member_name: str
    scheme_id: UUID
    fund: str
    kind: str  # 'sold' or 'held'
    reason: str  # a NOT_INCLUDED_TEXT key
    text: str
    units: Decimal
    value: Decimal | None  # sale value, or today's value; None when not known
    lots: int


@dataclass(frozen=True)
class TaxReport:
    tax_year: str
    rule_version: str
    rule_reviewed: str | None
    parts: list[MemberTaxPart]
    realised_st: Decimal | None
    realised_lt: Decimal | None
    lt_exempt: Decimal | None
    lt_taxable: Decimal | None
    estimated_tax: Decimal | None
    unrealised: Decimal | None
    unrealised_lt: Decimal | None
    unrealised_st: Decimal | None
    by_amc: list[AmcGain]
    slab_missing_names: list[str]
    nav_date: date | None
    unavailable_funds: list[UnavailableFund] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    partial: bool = False
    realised_partial: bool = False
    unrealised_partial: bool = False
    not_included: list[NotIncluded] = field(default_factory=list)
    # Tax D3: False when a rule version used here was changed by the Owner after the CA review.
    rules_ca_reviewed: bool = True


def _not_included_reason(line: LotLine) -> str:
    if line.reason in ('tax_rule_missing', 'nav_2018_missing'):
        return line.reason
    if line.sold is None and line.value is None and line.cost is not None:
        return 'price_missing'
    # No purchase date, or a cost that is not on record (opening balance, missing history,
    # an unmatched merger, an approximate segregation): the gain cannot be worked out.
    return 'unknown_date'


def _not_included(parts: list[MemberTaxPart]) -> list[NotIncluded]:
    grouped: dict[tuple, list[LotLine]] = {}
    for part in parts:
        left_out = part.unknown + part.unavailable_lots + [l for l in part.unrealised if l.gain is None]
        for line in left_out:
            key = (part.member_id, part.name, line.scheme_id, line.fund,
                   'held' if line.sold is None else 'sold', _not_included_reason(line))
            grouped.setdefault(key, []).append(line)
    result = []
    for (member_id, name, scheme_id, fund, kind, reason), lines in grouped.items():
        values = [line.value for line in lines]
        result.append(NotIncluded(member_id, name, scheme_id, fund, kind, reason, NOT_INCLUDED_TEXT[reason],
            sum((line.units for line in lines), ZERO),
            sum(values, ZERO) if all(v is not None for v in values) else None, len(lines)))
    return result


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
    defaults = {}
    for bucket, cls in (('equity_st', TaxClass.EQUITY_ORIENTED), ('equity_lt', TaxClass.EQUITY_ORIENTED),
                        ('slab', TaxClass.SPECIFIED), ('other_lt', TaxClass.HYBRID)):
        try:
            defaults[bucket] = rule_for(db, cls, on)
        except NoTaxRule:
            pass
    parts = []
    versions = set()
    unavailable = []
    warnings = []
    def unavailable_fund(mid, scheme):
        if not any(f.member_id == mid and f.scheme_id == scheme.id for f in unavailable):
            unavailable.append(UnavailableFund(scheme.id, scheme.name, member_id=mid))
    for mid in ids:
        member_warnings = list(dict.fromkeys(replay_warnings(db, mid, on, realised_from=start)))
        for warning in member_warnings:
            attributed = f'{members[mid].name}: {warning}' if len(ids) > 1 else warning
            if attributed not in warnings:
                warnings.append(attributed)
        realised, unrealised, unknown, estimate_parts, dated_rules, unavailable_lots = [], [], [], [], [], []
        for sale in sales:
            if sale.member_id != mid:
                continue
            scheme = schemes[sale.scheme_id]
            for part in sale.parts:
                rule = None
                if part.rule_available:
                    rule = rule_for(db, sale.tax_class, sale.sale_date, bought_on=part.purchase_date)
                else:
                    unavailable_fund(mid, scheme)
                line = LotLine(mid, sale.folio_id, sale.scheme_id, sale.sale_txn_id, scheme.name,
                    scheme.amc_name, scheme.isin, part.purchase_date, sale.sale_date, part.units,
                    part.cost if part.cost_known and part.purchase_date else None, part.sale_value,
                    part.grandfathered_value is not None, part.grandfathered_value, part.cost_for_tax,
                    part.term, part.gain, long_term_on(part.purchase_date,rule) if rule else None, part.rule_version,part.tax_class or sale.tax_class)
                if part.rule_version:
                    versions.add(part.rule_version)
                if not part.rule_available:
                    line = replace(line, reason='tax_rule_missing')
                elif line.bought is None:
                    line = replace(line, reason='unknown_date')
                elif line.gain is None:
                    line = replace(line, reason='nav_2018_missing')
                (unavailable_lots if line.reason in ('tax_rule_missing', 'nav_2018_missing') else
                 unknown if line.cost is None or line.term == 'unknown' or line.gain is None else realised).append(line)
                if rule:
                    estimate_parts.append(part)
                    dated_rules.append(rule)
        for lot in open_lots[mid]:
            scheme = schemes[lot.scheme_id]
            price = prices.get(lot.scheme_id)
            value = lot.units * price[0] if price else None
            rule = rule_for(db, tax_class_for(scheme, on), on, bought_on=lot.purchase_date) if lot.rule_available else None
            if rule is None:
                unavailable_fund(mid, scheme)
            gf_missing = (rule is not None and rule.grandfather_date is not None and lot.purchase_date is not None
                          and lot.purchase_date <= rule.grandfather_date and lot.grandfathered_cost is None)
            known = lot.rule_available and lot.cost_known and lot.purchase_date is not None
            taxable_cost = cost_for_tax(lot.cost,lot.grandfathered_cost,value) if known and value is not None and not gf_missing else None
            line = LotLine(mid,lot.folio_id,lot.scheme_id,None,scheme.name,scheme.amc_name,scheme.isin,
                lot.purchase_date,None,lot.units,lot.cost if known else None,value,
                lot.grandfathered_cost is not None,lot.grandfathered_cost,taxable_cost,lot.term,
                value-taxable_cost if taxable_cost is not None else None,lot.long_term_on,lot.rule_version,lot.tax_class)
            if lot.rule_version:
                versions.add(lot.rule_version)
            if not lot.rule_available:
                line = replace(line, reason='tax_rule_missing')
            elif lot.purchase_date is None:
                line = replace(line, reason='unknown_date')
            elif gf_missing:
                line = replace(line, reason='nav_2018_missing')
            (unavailable_lots if line.reason in ('tax_rule_missing', 'nav_2018_missing') else
             unknown if not known else unrealised).append(line)
        profile = member_tax_profile(db,mid,on=on)
        estimate = _estimate(mid,estimate_parts,defaults,profile,dated_rules)
        # Tax D4: a sale that cannot be worked out is left out of the estimate (bucket_for and
        # the rule check above already skip it) instead of blanking the member's whole estimate.
        # Only when nothing at all can be worked out is the estimate withheld.
        partial = any(line.sold is not None for line in unknown + unavailable_lots) or bool(member_warnings)
        if partial and not realised:
            estimate = replace(estimate, total=None, exempt_used=None, lt_taxable=None,
                buckets=dict.fromkeys(estimate.buckets, None),
                lines=[replace(line, amount=None) for line in estimate.lines])
        estimate = replace(estimate, partial=partial)
        member_income = [line for line in income if line.member_id == mid]
        parts.append(MemberTaxPart(mid,members[mid].name,estimate,realised,unrealised,unknown,member_income,
                                   sum((line.amount for line in member_income if line.kind == 'tds'),ZERO),
                                   member_warnings, unavailable_lots))
    versions = versions or {rule.version for rule in defaults.values()}
    rule_rows = db.scalars(select(TaxRuleRow).where(TaxRuleRow.version_label.in_(versions),
        TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE,TaxRuleStatus.RETIRED)))).all()
    notes = sorted({row.approval_note for row in rule_rows if row.approval_note})
    # An Owner-changed version is approved by the person who drafted it (the CA flow refuses that).
    ca_reviewed = not any(row.approved_by is not None and row.approved_by == row.drafted_by for row in rule_rows)
    all_realised = [line for part in parts for line in part.realised]
    all_open = [line for part in parts for line in part.unrealised if line.gain is not None]
    not_included = _not_included(parts)
    # Tax D4: totals cover what can be worked out; the rest is listed in not_included.
    # A total is withheld (None) only when something is left out and nothing is left to add up.
    realised_partial = any(part.estimate.partial for part in parts)
    unrealised_partial = any(item.kind == 'held' for item in not_included)
    no_sales_figure = realised_partial and not all_realised
    def total(values):
        return None if no_sales_figure else sum((v for v in values if v is not None), ZERO)
    def unrealised_sum(term=None):
        if unrealised_partial and not all_open:
            return None
        return sum((line.gain for line in all_open if term is None or line.term == term), ZERO)
    estimated = [part.estimate.total for part in parts]
    return TaxReport(tax_year,', '.join(sorted(versions)),'; '.join(notes) or None,parts,
        total(line.gain for line in all_realised if line.term == 'short'),
        total(line.gain for line in all_realised if line.term == 'long'),
        total(part.estimate.exempt_used for part in parts),
        total(part.estimate.lt_taxable for part in parts),
        None if no_sales_figure or (estimated and all(v is None for v in estimated)) else total(estimated),
        unrealised_sum(),unrealised_sum('long'),unrealised_sum('short'),
        _amc_gains(all_realised),[part.name for part in parts if part.estimate.slab_missing],
        min((price[1] for price in prices.values() if price is not None),default=None), unavailable, warnings,
        realised_partial or unrealised_partial, realised_partial, unrealised_partial, not_included, ca_reviewed)
