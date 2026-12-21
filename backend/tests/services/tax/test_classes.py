from datetime import date
from types import SimpleNamespace

import pytest

from app.services.tax.classes import TaxClass, tax_class_for


@pytest.mark.parametrize('category, expected', [
    ('Equity Scheme - Flexi Cap', 'equity_oriented'),
    ('Debt Scheme - Gilt Fund', 'specified'),
    ('Hybrid Scheme - Arbitrage', 'equity_oriented'),
    ('Other Scheme - Gold ETF', 'gold'),
    ('Other Scheme - FoF Overseas', 'international'),
    ('Other Scheme - FoF Domestic', 'fof'),
    ('Unclassified', 'other'),
])
def test_class_from_category(category, expected):
    scheme = SimpleNamespace(sebi_category=category, tax_class_override=None, tax_class='other_debt')
    assert tax_class_for(scheme, date(2026, 12, 1)) == expected


def test_override_wins():
    scheme = SimpleNamespace(sebi_category='Hybrid Scheme - Balanced Hybrid', tax_class_override='equity_oriented')
    assert tax_class_for(scheme, date(2026, 12, 1)) is TaxClass.EQUITY_ORIENTED
