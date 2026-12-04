"""Replaceable category classifier; the dated signature is the debt-plan seam."""
from datetime import date
from decimal import Decimal
from enum import StrEnum

from sqlalchemy.orm import object_session

from app.models.reference import Scheme
from app.services.classifier_overrides import overrides_for
from app.services.fund_classification import (
    ClassSource, _legacy_heading_fallback, classify_fund, legacy_bucket, look_through_mix,
)


class TaxClass(StrEnum):
    EQUITY_ORIENTED = 'equity_oriented'
    SPECIFIED = 'specified'
    OTHER_DEBT = 'other_debt'
    HYBRID = 'hybrid'
    FOF = 'fof'
    GOLD = 'gold'
    INTERNATIONAL = 'international'
    OTHER = 'other'


def tax_class_for(scheme: Scheme, on: date) -> TaxClass:
    db = object_session(scheme) if isinstance(scheme, Scheme) else None
    overrides = overrides_for(db, on=on) if db is not None else {}
    override = overrides.get(scheme.id) if db is not None else None
    mix = look_through_mix(db, scheme.id, on=on) if db is not None and override is None else None
    category = scheme.sebi_category
    # This legacy spelling is one of the explicitly approved Decision F changes.
    if category == 'Hybrid Scheme - Arbitrage':
        category = 'Hybrid Scheme - Arbitrage Fund'
    classification = classify_fund(category, getattr(scheme, 'name', ''), mix=mix, override=override)
    if classification.source is ClassSource.UNKNOWN_HEADING:
        return _legacy_tax_class_for(scheme)
    if scheme.tax_class_override:
        return TaxClass(scheme.tax_class_override)
    is_fof = 'fof' in category.lower() or 'fund of fund' in category.lower()
    if (override is None and is_fof and mix is not None
            and classification.tax_class in {'specified', 'hybrid'} and mix.debt_pct < Decimal('65')):
        return TaxClass.FOF
    # A fund of funds is specified from 65% debt (ordinary funds only above it), so settle the boundary here.
    if (override is None and is_fof and mix is not None and classification.tax_class == 'hybrid'
            and mix.equity_pct < Decimal('65') and mix.debt_pct >= Decimal('65')):
        return TaxClass.SPECIFIED
    return TaxClass(classification.tax_class)


def lot_tax_class(base: TaxClass, purchase_date: date | None) -> TaxClass:
    if base in {TaxClass.SPECIFIED, TaxClass.OTHER_DEBT} and purchase_date is not None:
        return TaxClass.SPECIFIED if purchase_date >= date(2023, 4, 1) else TaxClass.OTHER_DEBT
    return base


def _legacy_tax_class_for(scheme: Scheme) -> TaxClass:
    category = scheme.sebi_category.lower()
    if any(term in category for term in ('index fund', 'etf', 'aggressive hybrid', 'arbitrage')):
        return TaxClass.OTHER
    if scheme.tax_class_override:
        return TaxClass(scheme.tax_class_override)
    if 'equity savings' in category:
        return TaxClass.EQUITY_ORIENTED
    if 'fof' in category or 'fund of fund' in category:
        if 'overseas' in category or 'international' in category:
            return TaxClass.INTERNATIONAL
        return TaxClass.FOF
    return {'Equity': TaxClass.EQUITY_ORIENTED, 'Debt': TaxClass.SPECIFIED,
            'Hybrid': TaxClass.HYBRID}.get(_legacy_tax_bucket(scheme), TaxClass.OTHER)


def _legacy_tax_bucket(scheme: Scheme) -> str:
    # Tax keeps the old keyword guess for unrecognised headings; the dashboard bucket no longer does.
    name = getattr(scheme, 'name', '')
    fc = _legacy_heading_fallback(classify_fund(scheme.sebi_category, name), scheme.sebi_category)
    return legacy_bucket(fc, scheme.sebi_category)
