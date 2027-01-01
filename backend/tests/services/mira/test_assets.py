from decimal import Decimal

import pytest

from app.services.gold.fine_grams import GoldHolding
from app.services.gold.valuation import view
from app.services.metals.provider import RateQuote
from test_trial_skills import family


def _flags_on(monkeypatch, *keys):
    from app.services.mira.skills import assets
    allowed = set(keys) or {'gold', 'real_estate'}
    monkeypatch.setattr(assets, 'flag_enabled', lambda db, key, **kw: key in allowed)


def test_gold_equals_gold_page(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    _flags_on(monkeypatch, 'gold')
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


def test_property_equals_property_value_service(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.models.assets import Asset, AssetOwner, AssetValuation
    from app.services.real_estate.value_feed import gross_value
    _flags_on(monkeypatch, 'real_estate')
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
    from app.models.reference import Scheme
    ctx.db.query(Scheme).update({Scheme.sebi_category: 'Debt Scheme - Short Duration Fund'})
    ctx.db.flush()
    holdings = stored_holdings(ctx, scope_for(ctx, MemberIn()))
    for holding in holdings:
        holding.asset_class = 'Debt'
    monkeypatch.setattr(assets, 'stored_holdings', lambda *args: holdings)
    result = assets.debt(ctx, MemberIn())
    assert [(f.key, f.value) for f in result.figures] == [('total', Decimal('240')), ('share', Decimal('100.00'))]


def test_gold_past_holdings_are_not_valued_as_owned(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    _flags_on(monkeypatch, 'gold')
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


def test_missing_cost_uses_gold_page_visibility(family, monkeypatch):
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.services.gold.cost_basis import visibility
    from app.models.assets import Asset, AssetOwner
    _flags_on(monkeypatch, 'gold')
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
    from dataclasses import replace
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.models.assets import Asset, AssetOwner
    _flags_on(monkeypatch, 'gold')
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
    for language in ('en', 'hi'):
        result = assets.gold(replace(ctx, language=language), MemberIn())
        assert result.figures and result.figures[0].value == Decimal('96000')
        joined = ' '.join(result.missing)
        assert 'Invented Gold 0' in joined and 'Invented Gold 1' in joined
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [])
    no_rate = assets.gold(ctx, MemberIn())
    assert not no_rate.figures and no_rate.missing and 'no gold rate' in no_rate.missing[0]


def test_maturity_includes_owned_sgb(family, monkeypatch):
    from dataclasses import replace
    from types import SimpleNamespace
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.services.mira.understand import Understood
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
    _flags_on(monkeypatch, 'real_estate')
    assert not assets.maturity(ctx, MemberIn()).rows['maturities']
    _flags_on(monkeypatch, 'gold')
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [])
    result = assets.maturity(ctx, MemberIn())
    row = result.rows['maturities'][0]
    assert row['maturity_date'].value == series.maturity_date
    assert row['name'].value == asset.name
    assert row['name'].owner == 'Invented Member 0'
    for language in ('en', 'hi'):
        blocks = compose(SimpleNamespace(language=language, turn_id='t1'), Understood('pattern', 'assets.maturity', Slots(), language=language), [result])
        assert any(b.type == 'sentence' and '—' not in b.text for b in blocks)
    quote = RateQuote(Decimal('8000'), ctx.today, 'test', 'Synthetic price', False, 0)
    holding = GoldHolding(asset.id, 'sgb', Decimal('2'), quote)
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [holding])
    valued = assets.maturity(ctx, MemberIn())
    assert valued.rows['maturities'][0]['current_value'].value == view(holding, quote, ctx.today).value


def test_stale_gold_shows_value_and_stale_notice_with_date(family, monkeypatch):
    from datetime import timedelta
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    _flags_on(monkeypatch, 'gold')
    ctx, _ = family
    old_date = ctx.today - timedelta(days=10)
    quote = RateQuote(Decimal('8000'), old_date, 'test', 'Synthetic price', False, 10)
    holding = GoldHolding(ctx.member_ids[0], 'physical', Decimal('12'), quote, stale_business_days=3)
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [holding])
    result = assets.gold(ctx, MemberIn())
    assert result.figures and result.figures[0].value == Decimal('96000')
    assert result.data_dates['gold'] == old_date
    assert result.missing and 'rate is from' in result.missing[0]


def test_property_without_value_says_partly_and_counts_others(family, monkeypatch):
    from app.models.assets import Asset, AssetOwner, AssetValuation
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    _flags_on(monkeypatch, 'real_estate')
    ctx, _ = family
    valued = Asset(user_id=ctx.user.id, name='Valued Flat', asset_class='real_estate', subtype='flat',
                   status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    unvalued = Asset(user_id=ctx.user.id, name='Unvalued Plot', asset_class='real_estate', subtype='plot',
                     status='active', acquired_on_precision='day', cost_basis_kind='unknown', entry_precision='rough', source='manual')
    ctx.db.add_all([valued, unvalued])
    ctx.db.flush()
    ctx.db.add_all([
        AssetOwner(asset_id=valued.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        AssetValuation(asset_id=valued.id, as_of=ctx.today, value=Decimal('1500000'), source='self'),
        AssetOwner(asset_id=unvalued.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
    ])
    ctx.db.flush()
    result = assets.property_value(ctx, MemberIn())
    assert {f.key: f.value for f in result.figures}['total'] == Decimal('1500000')
    assert result.missing and 'Unvalued Plot' in result.missing[0]


def test_property_loan_unknown_vs_no_loan_and_future_acquired_on(family, monkeypatch):
    from datetime import timedelta
    from types import SimpleNamespace
    from app.models.assets import Asset, AssetLiability, AssetOwner, AssetValuation, LiabilityBalance
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.services.mira.understand import Understood
    _flags_on(monkeypatch, 'real_estate')
    ctx, _ = family
    flat = Asset(user_id=ctx.user.id, name='Flat A', asset_class='real_estate', subtype='flat',
                 status='active', acquired_on=ctx.today, acquired_on_precision='day',
                 cost_basis_kind='purchase', entry_precision='exact', source='manual')
    future = Asset(user_id=ctx.user.id, name='Future Flat', asset_class='real_estate', subtype='flat',
                   status='active', acquired_on=ctx.today + timedelta(days=30), acquired_on_precision='day',
                   cost_basis_kind='purchase', entry_precision='exact', source='manual')
    ctx.db.add_all([flat, future])
    ctx.db.flush()
    ctx.db.add_all([
        AssetOwner(asset_id=flat.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        AssetValuation(asset_id=flat.id, as_of=ctx.today, value=Decimal('2000000'), source='self'),
        AssetOwner(asset_id=future.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        AssetValuation(asset_id=future.id, as_of=ctx.today, value=Decimal('9000000'), source='self'),
    ])
    ctx.db.flush()
    # No loan -> owed == 0 -> .no_loan sentence
    res_no_loan = assets.property_value(ctx, MemberIn())
    assert {f.key: f.value for f in res_no_loan.figures} == {'total': Decimal('2000000'), 'owed': Decimal('0')}
    blocks = compose(SimpleNamespace(language='en', turn_id='t1'), Understood('pattern', 'assets.property', Slots(), language='en'), [res_no_loan])
    assert any(b.type == 'sentence' and 'no loan on it' in b.text for b in blocks)
    # Active loan with unknown balance -> owed omitted -> .value sentence
    loan = AssetLiability(asset_id=flat.id, kind='home_loan')
    ctx.db.add(loan)
    ctx.db.flush()
    res_unknown = assets.property_value(ctx, MemberIn())
    assert 'owed' not in {f.key: f.value for f in res_unknown.figures}
    blocks_u = compose(SimpleNamespace(language='en', turn_id='t1'), Understood('pattern', 'assets.property', Slots(), language='en'), [res_unknown])
    assert any(b.type == 'sentence' and 'Loans are not taken off' in b.text for b in blocks_u)
    # Known loan balance -> owed figure -> main sentence
    ctx.db.add(LiabilityBalance(liability_id=loan.id, as_on=ctx.today, outstanding=Decimal('500000'), source='manual'))
    ctx.db.flush()
    res_loan = assets.property_value(ctx, MemberIn())
    assert {f.key: f.value for f in res_loan.figures}['owed'] == Decimal('500000')
    blocks_l = compose(SimpleNamespace(language='en', turn_id='t1'), Understood('pattern', 'assets.property', Slots(), language='en'), [res_loan])
    assert any(b.type == 'sentence' and 'owed on it' in b.text for b in blocks_l)


def test_gold_and_property_flags_off_give_pack_off(family, monkeypatch):
    from app.services.mira.errors import MiraError
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    monkeypatch.setattr(assets, 'flag_enabled', lambda *args, **kw: False)
    ctx, _ = family
    with pytest.raises(MiraError, match='not_enabled') as g_err:
        assets.gold(ctx, MemberIn())
    assert 'switched off' in g_err.value.message
    with pytest.raises(MiraError, match='not_enabled') as p_err:
        assets.property_value(ctx, MemberIn())
    assert 'switched off' in p_err.value.message


def test_no_debt_fund_says_zero_not_add_statement(family):
    from dataclasses import replace
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    ctx, _ = family
    for language in ('en', 'hi'):
        res = assets.debt(replace(ctx, language=language), MemberIn())
        assert not res.figures
        assert res.missing and not any('Add a statement' in m for m in res.missing)


def test_debt_unpriced_fund_counted_partly_and_all_unpriced_no_figures(family, monkeypatch):
    from dataclasses import replace
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn, scope_for
    from app.services.mira.skills.shared import stored_holdings
    ctx, _ = family
    from app.models.reference import Scheme
    ctx.db.query(Scheme).update({Scheme.sebi_category: 'Debt Scheme - Short Duration Fund'})
    ctx.db.flush()
    holdings = stored_holdings(ctx, scope_for(ctx, MemberIn()))
    holdings[0].asset_class = 'Debt'
    holdings[1].asset_class = 'Debt'
    holdings[1].nav_unavailable = True
    monkeypatch.setattr(assets, 'stored_holdings', lambda *args: holdings)
    for language in ('en', 'hi'):
        res = assets.debt(replace(ctx, language=language), MemberIn())
        figs = {f.key: f.value for f in res.figures}
        assert figs == {'total': Decimal('120'), 'share': Decimal('100.00')}
        assert any(holdings[1].scheme_name in m for m in res.missing)
    holdings[0].nav_unavailable = True
    none_priced = assets.debt(ctx, MemberIn())
    assert not none_priced.figures and len(none_priced.missing) == len({h.scheme_name for h in holdings})


def test_property_ignores_loan_on_unvalued_property(family, monkeypatch):
    from app.models.assets import Asset, AssetLiability, AssetOwner, AssetValuation, LiabilityBalance
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    _flags_on(monkeypatch, 'real_estate')
    ctx, _ = family
    valued = Asset(user_id=ctx.user.id, name='Valued Flat', asset_class='real_estate', subtype='flat',
                   status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    unvalued = Asset(user_id=ctx.user.id, name='Unvalued Plot', asset_class='real_estate', subtype='plot',
                     status='active', acquired_on_precision='day', cost_basis_kind='unknown', entry_precision='rough', source='manual')
    ctx.db.add_all([valued, unvalued])
    ctx.db.flush()
    loan = AssetLiability(asset_id=unvalued.id, kind='home_loan')
    ctx.db.add_all([
        AssetOwner(asset_id=valued.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        AssetValuation(asset_id=valued.id, as_of=ctx.today, value=Decimal('1500000'), source='self'),
        AssetOwner(asset_id=unvalued.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        loan,
    ])
    ctx.db.flush()
    ctx.db.add(LiabilityBalance(liability_id=loan.id, as_on=ctx.today, outstanding=Decimal('400000'), source='manual'))
    ctx.db.flush()
    res = assets.property_value(ctx, MemberIn())
    assert {f.key: f.value for f in res.figures} == {'total': Decimal('1500000'), 'owed': Decimal('0')}


def test_gold_total_date_is_newest_current_or_newest_stale(family, monkeypatch):
    from datetime import timedelta
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    _flags_on(monkeypatch, 'gold')
    ctx, _ = family
    d_old = ctx.today - timedelta(days=10)
    d_mid = ctx.today - timedelta(days=5)
    d_cur = ctx.today - timedelta(days=1)
    stale_old = GoldHolding(ctx.member_ids[0], 'physical', Decimal('5'), RateQuote(Decimal('8000'), d_old, 'test', 'Synthetic', False, 10), stale_business_days=3)
    stale_mid = GoldHolding(ctx.member_ids[0], 'physical', Decimal('5'), RateQuote(Decimal('8000'), d_mid, 'test', 'Synthetic', False, 5), stale_business_days=3)
    current = GoldHolding(ctx.member_ids[0], 'physical', Decimal('5'), RateQuote(Decimal('8000'), d_cur, 'test', 'Synthetic', False, 1), stale_business_days=3)
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [stale_old, current])
    res_mixed = assets.gold(ctx, MemberIn())
    assert res_mixed.data_dates['gold'] == d_cur
    assert res_mixed.missing and 'rate is from' in res_mixed.missing[0]
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [stale_old, stale_mid])
    res_stale = assets.gold(ctx, MemberIn())
    assert res_stale.data_dates['gold'] == d_mid


def test_missing_both_packs_off_and_nothing_to_check(family, monkeypatch):
    from dataclasses import replace
    from app.services.mira.errors import MiraError
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    ctx, _ = family
    monkeypatch.setattr(assets, 'flag_enabled', lambda *args, **kw: False)
    with pytest.raises(MiraError, match='not_enabled'):
        assets.missing(ctx, MemberIn())
    _flags_on(monkeypatch, 'gold')
    for language in ('en', 'hi'):
        res = assets.missing(replace(ctx, language=language), MemberIn())
        assert not res.figures and res.missing


def test_gold_and_property_empty_have_own_sentences(family, monkeypatch):
    from dataclasses import replace
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn
    from app.services.mira.templates.common import TEXTS as COMMON
    _flags_on(monkeypatch, 'gold', 'real_estate')
    ctx, _ = family
    for language in ('en', 'hi'):
        lctx = replace(ctx, language=language)
        g_res = assets.gold(lctx, MemberIn())
        p_res = assets.property_value(lctx, MemberIn())
        assert not g_res.figures and g_res.missing[0] != COMMON['state.empty'][language][0]
        assert not p_res.figures and p_res.missing[0] != COMMON['state.empty'][language][0]


@pytest.mark.parametrize('language', ['en', 'hi'])
def test_assets_sentences_in_both_languages(family, monkeypatch, language):
    from dataclasses import replace
    from datetime import date
    from types import SimpleNamespace
    from app.models.assets import Asset, AssetOwner, AssetValuation
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.skills import assets
    from app.services.mira.skills.base import MemberIn, scope_for
    from app.services.mira.skills.shared import stored_holdings
    from app.services.mira.templates import say
    from app.services.mira.understand import Understood
    _flags_on(monkeypatch, 'gold', 'real_estate')
    ctx, _ = family
    ctx = replace(ctx, language=language)
    quote = RateQuote(Decimal('8000'), ctx.today, 'test', 'Synthetic price', False, 0)
    holding = GoldHolding(ctx.member_ids[0], 'physical', Decimal('12'), quote)
    monkeypatch.setattr(assets, 'load_holdings', lambda *args: [holding])
    asset = Asset(user_id=ctx.user.id, name='Flat S', asset_class='real_estate', subtype='flat',
                  status='active', acquired_on_precision='day', cost_basis_kind='purchase', entry_precision='exact', source='manual')
    gap_gold = Asset(user_id=ctx.user.id, name='Gold Gap', asset_class='gold', subtype='physical',
                     status='active', acquired_on_precision='day', cost_basis_kind='unknown', entry_precision='rough', source='quick_capture')
    ctx.db.add_all([asset, gap_gold])
    ctx.db.flush()
    ctx.db.add_all([
        AssetOwner(asset_id=asset.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
        AssetValuation(asset_id=asset.id, as_of=ctx.today, value=Decimal('2000000'), source='self'),
        AssetOwner(asset_id=gap_gold.id, household_member_id=ctx.member_ids[0], share_pct=Decimal('100')),
    ])
    ctx.db.flush()
    mf_holdings = stored_holdings(ctx, scope_for(ctx, MemberIn()))
    mf_holdings[0].maturity_date = date(2027, 6, 1)
    monkeypatch.setattr(assets, 'stored_holdings', lambda *args: mf_holdings)
    results = [
        assets.gold(ctx, MemberIn()),
        assets.property_value(ctx, MemberIn()),
        assets.debt(ctx, MemberIn()),
        assets.maturity(ctx, MemberIn()),
        assets.missing(ctx, MemberIn()),
    ]
    for res in results:
        blocks = compose(SimpleNamespace(language=language, turn_id='t1'), Understood('pattern', res.formula, Slots(), language=language), [res])
        assert blocks and not any(b.type == 'sentence' and b.text == say('talk.fallback', language) for b in blocks)


def test_no_pack_ever_counts_a_child(family):
    from app.models.enums import Relationship
    from app.models.user import HouseholdMember
    from app.services.mira.errors import MiraError
    from app.services.mira.skills import assets, records
    from app.services.mira.skills.base import MemberIn, scope_for
    ctx, _ = family
    child, adult = (ctx.db.get(HouseholdMember, mid) for mid in ctx.member_ids[:2])
    child.relationship = Relationship.CHILD         # the adult has none recorded, and still counts
    ctx.db.flush()
    scope = scope_for(ctx, MemberIn())
    assert (scope.member_ids, scope.member_name) == ((adult.id,), adult.name)
    for skill in (records.freshness, records.family):
        assert {row['name'].value for row in skill(ctx, MemberIn()).rows['people']} == {adult.name}
    for skill in (assets.debt, assets.maturity, records.folio_health, records.freshness, records.family):
        with pytest.raises(MiraError) as refused:
            skill(ctx, MemberIn(member_id=child.id))
        assert refused.value.reason == 'guard.child'
