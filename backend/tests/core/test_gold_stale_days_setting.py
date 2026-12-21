from datetime import date, datetime, timezone
from decimal import Decimal as D

from app.models.assets import Asset, AssetOwner, GoldDetail
from app.models.app_settings import AppSetting
from app.models.user import User, HouseholdMember
from app.services.gold.holdings_reader import load_holdings
from app.services.gold.performance import holding_performance
from app.services.gold.valuation import view
from app.services.metals.provider import EtfDerivedProvider, RateQuote


def test_stale_uses_configured_days(db_session, monkeypatch):
    db = db_session
    user = User(phone_number='test-gold-staleness', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Test owner', created_at=datetime.now(timezone.utc))
    asset = Asset(user_id=user.id, asset_class='gold', subtype='physical', name='Test bar',
                  status='active', acquired_on_precision='day', cost_basis_kind='unknown',
                  entry_precision='exact', source='manual')
    db.add_all([member, asset])
    db.flush()
    db.add_all([GoldDetail(asset_id=asset.id, gold_type='physical', form='bar',
                           gross_weight_g=D('10'), fine_weight_g=D('10')),
                AssetOwner(asset_id=asset.id, household_member_id=member.id, share_pct=D('100'))])
    db.flush()
    quote = RateQuote(D('5000'), date(2026, 12, 7), 'etf_nav_derived', 'Test', False, 6)
    monkeypatch.setattr(EtfDerivedProvider, 'rate', lambda *args: quote)
    db.add(AppSetting(key='gold.stale_business_days', value=10,
                      effective_from=date(2026, 1, 1), approved_by='test'))
    db.flush()
    holding = load_holdings(db, user.id, [member.id], date(2026, 12, 15))[0]
    assert view(holding, quote, date(2026, 12, 15)).status == 'current'
    assert holding_performance(holding, date(2026, 12, 15)).stale_holdings == ()
