"""Replaceable category classifier; the dated signature is the debt-plan seam."""
from datetime import date
from enum import StrEnum

from app.models.reference import Scheme
from app.services.dashboard.allocation_labels import asset_class_bucket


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
    category = scheme.sebi_category.lower()
    # Decision F: these categories await the CA, including existing overrides.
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
            'Hybrid': TaxClass.HYBRID}.get(asset_class_bucket(scheme.sebi_category, getattr(scheme, "name", "")), TaxClass.OTHER)
