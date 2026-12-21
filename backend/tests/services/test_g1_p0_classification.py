import asyncio
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock

import pytest

from app.models.enums import AssetType, DisclosureBatchStatus
from app.services.fund_classification import classify_fund, legacy_bucket, look_through_mix
from tests.services.analytics.test_lookthrough import _batch, _holding, _scheme
from tests.services.tax.test_g1_p5 import dated_book  # noqa: F401


def test_wrappers_project_name_answer():
    from app.services.dashboard.allocation_labels import asset_class_bucket
    from app.services.analytics.scenario_asset_class import underlying_asset_class
    from app.services.tax.classes import tax_class_for
    from types import SimpleNamespace

    assert asset_class_bucket('EQUITY', 'Beacon Liquid Fund') == 'Debt'
    assert underlying_asset_class('EQUITY', 'Beacon Liquid Fund') == 'Debt-short'
    scheme = SimpleNamespace(sebi_category='EQUITY', name='Beacon Liquid Fund', tax_class_override=None)
    assert tax_class_for(scheme, date(2026, 10, 13)).value == 'specified'


def test_unseen_debt_heading_bucket_is_other():
    fc = classify_fund('Unseen Debt Heading', 'Beacon Fund')
    assert legacy_bucket(fc, 'Unseen Debt Heading') == 'Other'


@pytest.mark.parametrize('status', [DisclosureBatchStatus.PENDING, DisclosureBatchStatus.FAILED])
def test_unfinished_batch_does_not_hide_written_mix(db_session, status):
    scheme = _scheme(db_session)
    scheme.sebi_category = 'Solution Oriented Scheme - Retirement Fund'
    _batch(db_session, scheme, [('Bond', None, '100', AssetType.DEBT)])
    _batch(db_session, scheme, [], as_of=date(2026, 10, 31), status=status)
    mix = look_through_mix(db_session, scheme.id, on=date(2026, 11, 1))
    assert mix is not None and mix.as_of == date(2026, 9, 30)
    fc = classify_fund(scheme.sebi_category, scheme.name, mix=mix)
    assert (fc.asset_class, fc.source) == ('debt', 'look_through')


def test_empty_written_batch_returns_no_mix(db_session):
    scheme = _scheme(db_session)
    _batch(db_session, scheme, [('Bond', None, '100', AssetType.DEBT)])
    _batch(db_session, scheme, [], as_of=date(2026, 10, 31))
    assert look_through_mix(db_session, scheme.id) is None


def test_allocation_uses_disclosure_class(db_session):
    from app.services.analytics.asset_allocation_lookthrough import build_debt_lookthrough

    scheme = _scheme(db_session)
    scheme.name = 'Delta Retirement Equity Plan'
    scheme.sebi_category = 'Solution Oriented Scheme - Retirement Fund'
    batch = _batch(db_session, scheme, [('Stock', None, '20', AssetType.EQUITY_DOMESTIC),
                                        ('Bond', None, '80', AssetType.DEBT)])
    from types import SimpleNamespace
    from app.models.reference import SchemeHolding
    rows = db_session.query(SchemeHolding).filter(SchemeHolding.batch_id == batch.id).all()
    scope = SimpleNamespace(values={scheme.id: Decimal('1000')}, schemes={scheme.id: scheme},
                            nav_as_of=date(2026, 10, 13), selected={scheme.id: batch}, raw_rows=rows, nav_dates={})
    result = build_debt_lookthrough(db_session, scope)
    assert result is not None and result.coverage.funds_total == 1


def test_holdings_and_dashboard_allocation_use_disclosure_class(dated_book, monkeypatch):
    from app.models.reference import Scheme
    from app.services.dashboard import holdings
    from app.services.dashboard.allocation import compute_allocation

    db, member, position = dated_book
    folio, _ = position('Solution Oriented Scheme - Retirement Fund', date(2026, 1, 1))
    scheme = db.get(Scheme, folio.scheme_id)
    scheme.name = 'Delta Retirement Equity Plan'
    _batch(db, scheme, [('Stock', None, '20', AssetType.EQUITY_DOMESTIC),
                        ('Bond', None, '80', AssetType.DEBT)])

    class Clock(date):
        @classmethod
        def today(cls):
            return cls(2026, 10, 13)

    monkeypatch.setattr(holdings, 'date', Clock)
    monkeypatch.setattr(holdings, 'get_nav_on_or_before', AsyncMock(return_value=(Decimal('10'), Clock.today())))
    monkeypatch.setattr(holdings, 'get_previous_nav_from_cache', lambda *args: None)
    [row] = asyncio.run(holdings.compute_holdings(db, [member.id]))
    assert (row.asset_class, row.class_source) == ('Debt', 'look_through')
    result = asyncio.run(compute_allocation(db, [member.id]))
    assert [bucket.label for bucket in result.by_asset_class] == ['Debt']
