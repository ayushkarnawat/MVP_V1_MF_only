import inspect
import json
from datetime import date
from decimal import Decimal

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.fund_classification import ClassSource, classify_fund
from app.services.tax import classes
from app.services.tax.classes import TaxClass, tax_class_for


ON = date(2026, 12, 1)


@pytest.mark.parametrize('category, name, expected', [
    ('Equity Scheme - Flexi Cap Fund', 'Alpha Equity', 'equity_oriented'),
    ('Hybrid Scheme - Equity Savings', 'Alpha Savings', 'equity_oriented'),
    ('Debt Scheme - Liquid Fund', 'Alpha Liquid', 'specified'),
    ('Debt Scheme - Corporate Bond Fund', 'Alpha Bond', 'specified'),
    ('Debt Scheme - Gilt Fund', 'Alpha Gilt', 'specified'),
    ('Debt Scheme - Banking and PSU Fund', 'Alpha Banking', 'specified'),
    ('Index Funds - Debt Funds', 'Alpha Debt Index', 'specified'),
    ('Exchange Traded Funds (ETFs) - Debt ETF', 'Alpha Debt ETF', 'specified'),
    ('Exchange Traded Funds (ETFs) - Silver ETF', 'Alpha Silver', 'gold'),
    ('Other Scheme - FoF Overseas', 'Alpha International FoF', 'international'),
    # CA rule 9 Dec 2026: a Conservative Hybrid (75-90% debt by SEBI mandate) is a specified mutual fund.
    ('Hybrid Scheme - Conservative Hybrid Fund', 'Alpha Conservative', 'specified'),
    ('Hybrid Scheme - Balanced Hybrid Fund', 'Alpha Balanced', 'hybrid'),
    ('Other Scheme - Index Funds', 'Alpha Nifty50 Equal Weight Index Fund', 'equity_oriented'),
    ('Other Scheme - Index Funds', 'Alpha Nifty SDL Apr 2027 Index Fund', 'specified'),
    ('Other Scheme - Other  ETFs', 'Alpha Silver ETF', 'gold'),
])
def test_section_10_categories(category, name, expected):
    scheme = Scheme(name=name, amc_name='Alpha', sebi_category=category)
    assert tax_class_for(scheme, ON) == expected


@pytest.mark.parametrize('category, expected', [
    ('Hybrid Scheme - Arbitrage', 'equity_oriented'),
    ('Hybrid Scheme - Arbitrage Fund', 'equity_oriented'),
    ('Hybrid Scheme - Aggressive Hybrid Fund', 'equity_oriented'),
    ('Other Scheme - Gold ETF', 'gold'),
    ('Other Scheme - Index Funds', 'other'),
    ('Other Scheme - Other ETFs', 'other'),
])
def test_parked_decision_f_categories_follow_section_10(category, expected):
    scheme = Scheme(name='Alpha Fund', amc_name='Alpha', sebi_category=category)
    assert tax_class_for(scheme, ON) == expected


def test_category_signature_unchanged():
    signature = inspect.signature(tax_class_for)
    assert list(signature.parameters) == ['scheme', 'on']
    assert signature.parameters['scheme'].annotation is Scheme
    assert signature.parameters['on'].annotation is date
    assert signature.return_annotation is TaxClass


def test_legacy_heading_falls_back_after_dated_override(db_session):
    scheme = Scheme(name='Alpha Fund', amc_name='Alpha', sebi_category='Equity Scheme - Flexi Cap')
    db_session.add(scheme)
    db_session.flush()
    db_session.add(AppSetting(
        key=f'classifier.override.{scheme.id}',
        value=json.dumps(dict(asset_class='gold', debt_type=None, tax_class='gold',
                             reason='Approved treatment', until='2026-10-31')),
        effective_from=date(2026, 10, 1), approved_by='test-reviewer',
    ))
    db_session.flush()
    assert classify_fund(scheme.sebi_category, scheme.name).source is ClassSource.UNKNOWN_HEADING
    assert tax_class_for(scheme, date(2026, 10, 1)) is TaxClass.GOLD
    assert tax_class_for(scheme, date(2026, 9, 30)) is TaxClass.EQUITY_ORIENTED
    assert tax_class_for(scheme, date(2026, 11, 1)) is TaxClass.EQUITY_ORIENTED
    db_session.expunge(scheme)
    assert tax_class_for(scheme, ON) is TaxClass.EQUITY_ORIENTED


@pytest.mark.parametrize('category', [
    'Hybrid Scheme - Arbitrage Fund', 'Other Scheme - Gold ETF',
    'Hybrid Scheme - Aggressive Hybrid Fund', 'Debt Scheme - Liquid Fund',
])
def test_override_column_still_wins(category):
    scheme = Scheme(name='Alpha Fund', amc_name='Alpha', sebi_category=category,
                    tax_class_override='international')
    assert tax_class_for(scheme, ON) is TaxClass.INTERNATIONAL


def test_unknown_parked_heading_keeps_legacy_override_behavior():
    scheme = Scheme(name='Alpha Fund', amc_name='Alpha', sebi_category='Other Scheme - Equity ETF',
                    tax_class_override='international')
    assert classify_fund(scheme.sebi_category, scheme.name).source is ClassSource.UNKNOWN_HEADING
    assert tax_class_for(scheme, ON) is TaxClass.OTHER


@pytest.mark.parametrize('debt_pct, expected', [('64.999', TaxClass.FOF),
                                             ('65', TaxClass.SPECIFIED), ('65.001', TaxClass.SPECIFIED),
                                             ('70', TaxClass.SPECIFIED), ('100', TaxClass.SPECIFIED)])
def test_debt_fof_look_through_and_lot_dates(db_session, debt_pct, expected):
    scheme = Scheme(name='Alpha Equity FoF', amc_name='Alpha', sebi_category='Other Scheme - FoF Domestic')
    db_session.add(scheme)
    db_session.flush()
    batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2026, 10, 31), amc_name='Alpha',
                            status=DisclosureBatchStatus.WRITTEN)
    db_session.add(batch)
    db_session.flush()
    db_session.add(SchemeHolding(batch_id=batch.id, instrument_name='Alpha Debt Fund',
                                 asset_type=AssetType.DEBT, market_value=Decimal('100'),
                                 pct_to_nav=Decimal(debt_pct)))
    db_session.flush()
    base = tax_class_for(scheme, ON)
    assert base is expected
    assert classes.lot_tax_class(base, date(2023, 3, 31)) is (
        TaxClass.OTHER_DEBT if expected is TaxClass.SPECIFIED else expected)
    assert classes.lot_tax_class(base, date(2023, 4, 1)) is expected


def test_debt_fof_name_fallback_is_low_confidence():
    scheme = Scheme(name='Alpha Debt FoF', amc_name='Alpha', sebi_category='Other Scheme - FoF Domestic')
    assert classify_fund(scheme.sebi_category, scheme.name).low_confidence
    assert tax_class_for(scheme, ON) is TaxClass.SPECIFIED


@pytest.mark.parametrize('base', list(TaxClass))
@pytest.mark.parametrize('purchase_date', [None, date(2023, 3, 31), date(2023, 4, 1)])
def test_lot_tax_class(base, purchase_date):
    expected = base
    if base in {TaxClass.SPECIFIED, TaxClass.OTHER_DEBT} and purchase_date is not None:
        expected = TaxClass.SPECIFIED if purchase_date >= date(2023, 4, 1) else TaxClass.OTHER_DEBT
    assert classes.lot_tax_class(base, purchase_date) is expected


@pytest.mark.parametrize('bought, expected', [(date(2023, 3, 31), TaxClass.OTHER_DEBT),
                                             (date(2023, 4, 1), TaxClass.SPECIFIED)])
def test_conservative_hybrid_lot_splits_on_1_april_2023(bought, expected):
    """QA row DB-22: the same debt-side fund lands in a different class by purchase date."""
    scheme = Scheme(name='Alpha Conservative Hybrid Fund', amc_name='Alpha',
                    sebi_category='Hybrid Schemes - Conservative Hybrid Fund')
    assert classes.lot_tax_class(tax_class_for(scheme, ON), bought) is expected


def test_conservative_hybrid_with_low_debt_disclosure_is_hybrid(db_session):
    scheme = Scheme(name='Alpha Conservative Hybrid Fund', amc_name='Alpha',
                    sebi_category='Hybrid Scheme - Conservative Hybrid Fund')
    db_session.add(scheme)
    db_session.flush()
    batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=date(2026, 10, 31), amc_name='Alpha',
                            status=DisclosureBatchStatus.WRITTEN)
    db_session.add(batch)
    db_session.flush()
    for kind, pct in ((AssetType.EQUITY_DOMESTIC, '40'), (AssetType.DEBT, '60')):
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name='Alpha Holding', asset_type=kind,
                                     market_value=Decimal('1'), pct_to_nav=Decimal(pct)))
    db_session.flush()
    assert tax_class_for(scheme, ON) is TaxClass.HYBRID


def test_active_equity_fof_under_old_heading_is_taxed_fof_not_equity():
    """Review finding 2: before this branch the bare 'Fund of Funds' heading was unknown and tax returned FOF."""
    scheme = Scheme(name='Quantum Equity Fund of Funds - Direct Plan Growth', amc_name='Quantum',
                    sebi_category='Fund of Funds')
    assert tax_class_for(scheme, ON) is TaxClass.FOF
