from decimal import Decimal

from app.services.gold.fine_grams import GoldHolding
from app.services.gold.valuation import view
from app.services.metals.provider import RateQuote
from test_trial_skills import family


def test_gold_equals_gold_page(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    ctx, _ = family
    quote = RateQuote(Decimal('8000'), ctx.today, 'test', 'Synthetic price', False, 0)
    holding = GoldHolding(ctx.member_ids[0], 'physical', Decimal('12'), quote)
    monkeypatch.setattr(assets, 'load_holdings', lambda db, uid, mids, on: [holding])
    result = assets.gold(ctx, MemberIn())
    assert result.figures[0].value == view(holding, quote, ctx.today).value == Decimal('96000')
    assert result.figures[0].owner == 'Family'


def test_gold_covers_owned_gold_instead_of_gold_fund_returns():
    from app.services.mira.registry import all_skills
    entry = next(s for s in all_skills() if s.key == 'assets.gold')
    assert 'owns' in entry.covers and 'return' in entry.covers


def test_property_equals_property_value_service(family):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.models.assets import Asset, AssetOwner, AssetValuation
    from app.services.real_estate.value_feed import gross_value
    ctx, _ = family
    asset = Asset(user_id=ctx.user.id, name='Invented Flat', asset_class='real_estate', subtype='flat',
        status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add(asset)
    ctx.db.flush()
    ctx.db.add_all([AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('50')),
        AssetValuation(asset_id=asset.id, as_of=ctx.today, value=Decimal('2000000'), source='self')])
    ctx.db.flush()
    result = assets.property_value(ctx, MemberIn())
    assert result.figures[0].value == gross_value(ctx.db, asset, ctx.today) * Decimal('0.5') == Decimal('1000000')


def test_debt_equals_allocation_page(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn, scope_for
    from app.services.mira.skills.shared import stored_holdings
    ctx, _ = family
    holdings = stored_holdings(ctx, scope_for(ctx, MemberIn()))
    for holding in holdings:
        holding.asset_class = 'Debt'
    async def stored(*args, **kwargs):
        return holdings
    monkeypatch.setattr('app.services.dashboard.allocation.compute_holdings', stored)
    result = assets.debt(ctx, MemberIn())
    assert [(f.key, f.value) for f in result.figures] == [('total', Decimal('240')), ('share', Decimal('100.00'))]


def test_gold_past_holdings_are_not_valued_as_owned(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    ctx, _ = family
    quote = RateQuote(Decimal('8000'), ctx.today, 'test', 'Synthetic price', False, 0)
    holding = GoldHolding(ctx.member_ids[0], 'physical', Decimal('12'), quote, status='past')
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [holding])
    assert not assets.gold(ctx, MemberIn()).figures


def test_maturity_uses_the_recorded_fund_date_and_value(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn, scope_for
    from app.services.mira.skills.shared import stored_holdings
    from datetime import date
    ctx, _ = family
    holdings = stored_holdings(ctx, scope_for(ctx, MemberIn()))
    holdings[0].maturity_date = date(2027, 6, 1)
    monkeypatch.setattr(assets, 'stored_holdings', lambda *args: holdings)
    result = assets.maturity(ctx, MemberIn())
    assert result.rows['maturities'][0]['maturity_date'].value == date(2027, 6, 1)
    assert result.rows['maturities'][0]['current_value'].value == Decimal(holdings[0].current_value)


def test_missing_cost_uses_gold_page_visibility(family):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.services.gold.cost_basis import visibility
    from app.models.assets import Asset, AssetOwner
    ctx, _ = family
    asset = Asset(user_id=ctx.user.id, name='Invented Gold', asset_class='gold', subtype='physical',
        status='active', acquired_on_precision='day', cost_basis_kind='unknown', entry_precision='rough', source='quick_capture')
    ctx.db.add(asset)
    ctx.db.flush()
    ctx.db.add(AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')))
    ctx.db.flush()
    assert not visibility(asset.cost_basis_kind, asset.entry_precision).show_return
    result = assets.missing(ctx, MemberIn())
    assert result.rows['assets'][0]['name'].value == asset.name
    assert result.rows['assets'][0]['missing_cost'].value == Decimal('1')


def test_gold_does_not_hide_an_unpriced_owned_asset(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.models.assets import Asset, AssetOwner
    ctx, _ = family
    quote = RateQuote(Decimal('8000'), ctx.today, 'test', 'Synthetic price', False, 0)
    holding = GoldHolding(ctx.member_ids[0], 'physical', Decimal('12'), quote)
    for i in range(2):
        asset = Asset(user_id=ctx.user.id, name=f'Invented Gold {i}', asset_class='gold', subtype='physical',
            status='active', acquired_on_precision='day', cost_basis_kind='unknown', entry_precision='rough', source='quick_capture')
        ctx.db.add(asset)
        ctx.db.flush()
        ctx.db.add(AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')))
    ctx.db.flush()
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [holding])
    result = assets.gold(ctx, MemberIn())
    assert not result.figures and result.missing


def test_maturity_includes_owned_sgb(family):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.models.assets import Asset, AssetOwner, GoldDetail
    from app.models.metals import SgbSeries
    from datetime import date
    ctx, _ = family
    series = SgbSeries(name='Invented SGB', tranche_code='SYNTHETIC-1', isin='IN0000000001',
        subscription_from=date(2019, 1, 1), subscription_to=date(2019, 1, 5), issue_date=date(2019, 1, 10),
        issue_price=Decimal('3000'), rate_pct=Decimal('2.5'), first_premature_date=date(2024, 1, 10),
        maturity_date=date(2027, 1, 10), interest_dates=[], source_url='https://example.test')
    asset = Asset(user_id=ctx.user.id, name='Invented Bond', asset_class='gold', subtype='sgb', status='active',
        acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add_all([series, asset])
    ctx.db.flush()
    ctx.db.add_all([GoldDetail(asset_id=asset.id, gold_type='sgb', sgb_series_id=series.id),
        AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100'))])
    ctx.db.flush()
    result = assets.maturity(ctx, MemberIn())
    assert result.rows['maturities'][0]['maturity_date'].value == series.maturity_date
    assert result.rows['maturities'][0]['name'].value == asset.name
