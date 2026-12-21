from datetime import date, timedelta, datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.models.assets import AssetCashFlow
from app.services.gold.fine_grams import GoldHolding
from app.services.gold.performance import holding_performance
from app.services.metals.provider import RateQuote
from app.api.gold import holding_view
from app.models.assets import Asset, GoldDetail
from app.models.user import User


def test_xirr_hint_needs_year_under_365_days_for_estimated(db_session):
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
    user = User(phone_number='test-xirr-hint', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    asset = Asset(id=asset_id, user_id=user.id, asset_class='gold', subtype='physical',
                  name='Test bar', status='active', acquired_on=bought, acquired_on_precision='day',
                  cost_basis_kind='estimated_from_rate', entry_precision='exact', source='manual')
    db_session.add(asset)
    db_session.flush()
    db_session.add(GoldDetail(asset_id=asset_id, gold_type='physical', form='bar',
                             gross_weight_g=Decimal('10'), fine_weight_g=Decimal('10')))
    db_session.flush()
    payload = holding_view(db_session, asset, Decimal('100'), [], holding, on).model_dump(mode='json')
    assert payload['xirr_hint'] == 'needs_year'
