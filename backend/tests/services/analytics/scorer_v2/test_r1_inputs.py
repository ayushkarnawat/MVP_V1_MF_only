"""Window-specific risk-free means and freshness regressions."""
from datetime import date
from decimal import Decimal as D
from importlib import import_module

import pytest

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory
from app.services.analytics.scorer_v2.universe import PeerGroup


def test_03_loader_provides_separate_full_and_provisional_means(db_session, monkeypatch):
    inputs = import_module('app.services.analytics.scorer_v2.inputs')
    monkeypatch.setattr(inputs, 'risk_free_month_end_mean', lambda db, ends: D('.04') if len(ends) == 85 else D('.09'))
    group = PeerGroup('Equity Scheme - Large Cap Fund', 'DIRECT', [], [], 'none', {})
    bundle = inputs.load_inputs(db_session, group, date(2026, 11, 30))
    assert (bundle.rf_annual, bundle.rf_annual_provisional) == (D('.04'), D('.09'))
    assert inputs.SeriesBundle([], {}, [], None, {}, None, {}).rf_annual_provisional is None


@pytest.mark.parametrize('age,maximum', [(11, 10), (10, 10), (11, 20)])
def test_07_stale_risk_free_is_none(db_session, monkeypatch, age, maximum):
    from datetime import timedelta
    risk_free = import_module('app.services.analytics.risk_free')
    monkeypatch.setattr(risk_free, 'get_setting', lambda db, name, default, **kw:
                        maximum if name == 'risk_free.max_age_days' else default)
    db_session.add(BenchmarkIndexHistory(index_name='tbill_91d', date=date(2026, 11, 30) - timedelta(days=age),
                                        return_type=BenchmarkReturnType.PRICE, value=D(6)))
    db_session.flush()
    rate = risk_free.risk_free_month_end_mean(db_session, [date(2026, 11, 30)])
    assert (rate is None) == (age > maximum)
