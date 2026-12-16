from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

from app.models.assets import AssetCashFlow
from app.services.gold.fine_grams import GoldHolding
from app.services.gold.performance import holding_performance
from app.services.metals.provider import RateQuote


def test_xirr_hint_needs_year_under_365_days_for_estimated():
    bought = date(2026, 1, 1)
    on = bought + timedelta(days=347)
    asset_id = uuid4()
    quote = RateQuote(Decimal('5000'), on, 'etf_nav_derived', 'Test rate', False, 0)
    flow = AssetCashFlow(id=uuid4(), asset_id=asset_id, flow_date=bought, kind='purchase',
                         quantity=Decimal('10'), amount=Decimal('40000'),
                         source='estimate', is_estimate=True)
    holding = GoldHolding(id=asset_id, gold_type='physical', quantity=Decimal('10'),
                          quote=quote, acquired_on=bought, cost_basis_kind='estimated_from_rate',
                          flows=(flow,))
    result = holding_performance(holding, on)
    assert result.xirr is None
    assert result.xirr_hint == 'needs_year'
