"""Read immutable rule snapshots by sale date and purchase window."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.services.tax.classes import TaxClass


@dataclass(frozen=True)
class TaxRule:
    tax_class: TaxClass
    version: str
    version_no: int
    tax_year: str
    effective_from: date
    effective_to: date | None
    bought_from: date | None
    bought_before: date | None
    long_term_months: int | None
    stcg_rate: Decimal | None
    ltcg_rate: Decimal | None
    slab_based: bool
    ltcg_exemption: Decimal | None
    grandfather_date: date | None
    surcharge_cap: Decimal | None
    cess_rate: Decimal | None
    stt_rate: Decimal | None
    stamp_duty_rate: Decimal | None
    elss_lock_in_years: int | None
    stcg_section: str | None
    ltcg_section: str | None


class NoTaxRule(LookupError):
    pass


@dataclass(frozen=True)
class ProfileChoices:
    slabs: dict[str, list[Decimal]]
    bands: list[tuple[str, Decimal, Decimal]]


def _row_for(db: Session, tax_class: str, on: date, bought_on: date | None = None) -> TaxRuleRow:
    bought = bought_on if bought_on is not None else on
    # 'other_debt' is a per-lot display class (debt bought before 1 Apr 2023); the seeded rules keep
    # both purchase windows under 'specified' (bought_from/bought_before), so look it up there.
    if tax_class == 'other_debt':
        tax_class = 'specified'
    row = db.scalars(select(TaxRuleRow).where(
        TaxRuleRow.tax_class == tax_class,
        TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED)),
        TaxRuleRow.effective_from <= on,
        or_(TaxRuleRow.effective_to.is_(None), TaxRuleRow.effective_to >= on),
        or_(TaxRuleRow.bought_from.is_(None), TaxRuleRow.bought_from <= bought),
        or_(TaxRuleRow.bought_before.is_(None), TaxRuleRow.bought_before > bought),
    ).order_by(TaxRuleRow.effective_from.desc(), TaxRuleRow.version_no.desc())).first()
    if row is None:
        raise NoTaxRule(f'No tax rule for {tax_class} on {on} (bought {bought})')
    return row


def rule_for(db: Session, tax_class: TaxClass, on: date, *, bought_on: date | None = None) -> TaxRule:
    row = _row_for(db, tax_class, on, bought_on)
    return TaxRule(tax_class=TaxClass(row.tax_class), version=row.version_label,
        version_no=row.version_no, tax_year=row.tax_year, effective_from=row.effective_from,
        effective_to=row.effective_to, bought_from=row.bought_from, bought_before=row.bought_before,
        long_term_months=row.long_term_after_months, stcg_rate=row.stcg_rate, ltcg_rate=row.ltcg_rate,
        slab_based=row.long_term_after_months is None, ltcg_exemption=row.exemption_amount,
        grandfather_date=row.grandfather_date, surcharge_cap=row.surcharge_cap, cess_rate=row.cess,
        stt_rate=row.stt_rate, stamp_duty_rate=row.stamp_duty_rate,
        elss_lock_in_years=row.elss_lock_in_years, stcg_section=row.stcg_section, ltcg_section=row.ltcg_section)


def profile_choices(db: Session, on: date) -> ProfileChoices:
    row = _row_for(db, 'income', on)
    if row.slab_choices is None or row.surcharge_bands is None:
        raise NoTaxRule(f'No profile choices on {on}')
    return ProfileChoices(
        slabs={key: [Decimal(value) for value in values] for key, values in row.slab_choices.items()},
        bands=[(key, Decimal(rates[0]), Decimal(rates[1])) for key, rates in row.surcharge_bands.items()],
    )
