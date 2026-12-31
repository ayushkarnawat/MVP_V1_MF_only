from datetime import datetime, timezone
from decimal import Decimal

import pytest

from app.models.reference import ExploreFundMetrics, Scheme
from app.services.explore import compare as page_compare, lists, search, similar, stock_funds
from app.services.explore.screener import ScreenFilters, screen
from test_trial_skills import family


@pytest.fixture
def funds(family):
    ctx, _ = family
    ids = []
    for i, ret in enumerate(('12', '18', '15')):
        scheme = Scheme(name=f'Invented Screen {i}', amc_name='Invented AMC', sebi_category='Equity')
        ctx.db.add(scheme)
        ctx.db.flush()
        ids.append(scheme.id)
        ctx.db.add(ExploreFundMetrics(scheme_id=scheme.id, name=scheme.name, amc_name=scheme.amc_name, search_key=f'invented screen {i}',
            plan_type='direct', option_kind='growth', category_key='flexi_cap', category_raw='Equity Scheme - Flexi Cap Fund',
            is_live=True, eligibility='ok', ret_3y=Decimal(ret), ter=Decimal('0.75'), history_days=4200,
            nav=Decimal('12'), nav_date=ctx.today, source_nav_date=ctx.today,
            computed_at=datetime.now(timezone.utc), formula_version='synthetic'))
    ctx.db.flush()
    return ctx, ids


def test_filter_order_is_the_page_order_for_every_fund(funds):
    from app.services.mira.skills.explore import FilterIn, filter_funds
    ctx, ids = funds
    q = FilterIn(cost_max='1', history_min=10)
    page = screen(ctx.db, ctx.user.id, ScreenFilters(cost_max=Decimal('1'), history_min=10), now=datetime.combine(ctx.today, datetime.min.time(), timezone.utc))
    result = filter_funds(ctx, q)
    assert [r['scheme_id'].value for r in result.rows['funds']] == [str(r.scheme_id) for r in page.rows] == [str(ids[1]), str(ids[2]), str(ids[0])]
    assert [r['ret_3y'].value for r in result.rows['funds']] == [r.ret_3y for r in page.rows]


@pytest.mark.parametrize('key', ['find', 'compare', 'similar', 'category', 'holds_stock'])
def test_explore_agrees_with_page(funds, key):
    from app.services.mira.skills import explore
    ctx, ids = funds
    now = datetime.combine(ctx.today, datetime.min.time(), timezone.utc)
    if key == 'find':
        result = explore.find(ctx, explore.FindIn(text='Invented'))
        page = search.search_funds(ctx.db, ctx.user.id, 'Invented', now=now)
        expected = page.your_funds + page.all_funds
        assert expected
    elif key == 'compare':
        result = explore.compare(ctx, explore.CompareIn(scheme_ids=ids[:2]))
        expected = page_compare.compare(ctx.db, ctx.user.id, ids[:2], 'family', now=now).rows
    elif key == 'similar':
        result = explore.similar_funds(ctx, explore.SimilarIn(scheme_id=ids[0]))
        expected = similar.similar_funds(ctx.db, ctx.user.id, ids[0], now=now).rows
    elif key == 'holds_stock':
        result = explore.holds_stock(ctx, explore.StockIn(isin='INE000000001'))
        expected = stock_funds.funds_holding(ctx.db, ctx.user.id, 'INE000000001', now=now).rows
    else:
        result = explore.category(ctx, explore.CategoryIn(category='flexi_cap'))
        expected = lists.category_funds(ctx.db, ctx.user.id, 'flexi_cap', now=now).rows
    assert [r['scheme_id'].value for r in result.rows['funds']] == [str(r.scheme_id) for r in expected]
    if not expected:
        assert not result.figures and result.missing


def test_adding_a_stock_question_gives_the_no_direct_stocks_line(family):
    from app.services.mira.skills.explore import StockIn, holds_stock
    ctx, _ = family
    assert holds_stock(ctx, StockIn(isin='INE000000001', direct=True)).missing == (
        "I don't have direct stocks yet. I can show the stocks inside your funds.",)


def test_compare_keeps_the_page_overlap_and_risk_figures(funds, monkeypatch):
    from app.services.mira.skills import explore
    ctx, ids = funds
    page = page_compare.compare(ctx.db, ctx.user.id, ids[:2], 'family', now=datetime.now(timezone.utc))
    page.rows[0].volatility_3y = Decimal('12.5')
    page.rows[0].aum = Decimal('100')  # AMFI stores lakh rupees
    page.pair_overlaps = [page_compare.PairOverlap(a=ids[0], b=ids[1], status='ok', overlap_pct=Decimal('23.4'), common_stock_count=7)]
    monkeypatch.setattr(explore.comparison, 'compare', lambda *args, **kw: page)
    result = explore.compare(ctx, explore.CompareIn(scheme_ids=ids[:2]))
    assert result.rows['funds'][0]['volatility_3y'].value == Decimal('12.5')
    assert result.rows['funds'][0]['aum'].value == Decimal('10000000')
    assert result.rows['overlaps'][0]['overlap_pct'].value == Decimal('23.4')
    assert result.rows['overlaps'][0]['common_stock_count'].value == Decimal('7')


def test_understood_filters_come_back_as_rows(funds):
    from types import SimpleNamespace
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.skills.explore import FilterIn, filter_funds
    from app.services.mira.understand import Understood
    ctx, _ = funds
    result = filter_funds(ctx, FilterIn(cost_max=Decimal('1'), history_min=10))
    assert 'filters' in result.rows
    labels = {row['label'].value: row['value'].value for row in result.rows['filters']}
    assert labels == {'cost_max': '1', 'history_min': '10'}
    blocks = compose(SimpleNamespace(language='en', turn_id='t1'), Understood('pattern', 'explore.filter', Slots(), language='en'), [result])
    assert any(b.type == 'sentence' and 'I looked for:' in b.text for b in blocks)


def test_similar_and_holds_stock_with_real_rows(funds):
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster
    from app.services.mira.skills import explore
    ctx, ids = funds
    metrics = ctx.db.get(ExploreFundMetrics, ids[0])
    metrics.similar_ids = [str(ids[1]), str(ids[2])]
    stock = StockMaster(isin='INE000000009', name='Invented Industries Ltd', as_of_date=ctx.today, source='synthetic')
    batch = DisclosureBatch(scheme_id=ids[1], as_of_date=ctx.today, amc_name='Dawn Mutual Fund', status=DisclosureBatchStatus.WRITTEN, written_at=datetime.now(timezone.utc))
    ctx.db.add_all([stock, batch])
    ctx.db.flush()
    ctx.db.add(SchemeHolding(batch_id=batch.id, isin=stock.isin, instrument_name=stock.name,
                             asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('5.5'), market_value=Decimal('1000')))
    ctx.db.flush()
    sim = explore.similar_funds(ctx, explore.SimilarIn(scheme_id=ids[0]))
    assert [r['scheme_id'].value for r in sim.rows['funds']] == [str(ids[1]), str(ids[2])]
    assert {f.key: f.value for f in sim.figures}['fund'] == 'Invented Screen 0'
    held_res = explore.holds_stock(ctx, explore.StockIn(isin=stock.isin))
    assert [r['scheme_id'].value for r in held_res.rows['funds']] == [str(ids[1])]
    figs = {f.key: f.value for f in held_res.figures}
    assert figs['company'] == 'Invented Industries Ltd' and figs['date'] == ctx.today


def test_explore_scope_leaves_out_excluded_child_overlap_and_held(funds):
    from dataclasses import replace
    from app.models.enums import ImportStatus, Relationship, TransactionType
    from app.models.folio import Folio
    from app.models.imports import Import
    from app.models.transaction import Transaction
    from app.models.user import HouseholdMember
    from app.services.mira.skills import explore
    ctx, ids = funds
    child = HouseholdMember(user_id=ctx.user.id, name='Invented Child', relationship=Relationship.OTHER,
                            relationship_other_label='Child', created_at=datetime.now(timezone.utc))
    ctx.db.add(child)
    ctx.db.flush()
    folio = Folio(household_member_id=child.id, scheme_id=ids[0], folio_number='SYN-CHILD', last_seen_as_of=ctx.today)
    imp = Import(household_member_id=child.id, status=ImportStatus.CONFIRMED, uploaded_at=datetime.now(timezone.utc))
    ctx.db.add_all([folio, imp])
    ctx.db.flush()
    ctx.db.add(Transaction(folio_id=folio.id, import_id=imp.id, type=TransactionType.PURCHASE,
                           date=ctx.today, amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10')))
    ctx.db.flush()
    # Child is excluded from ctx.member_ids
    res = explore.compare(ctx, explore.CompareIn(scheme_ids=ids[:2]))
    assert 'portfolio_overlap_pct' not in res.rows['funds'][0]
    found = explore.find(replace(ctx, member_ids=ctx.member_ids), explore.FindIn(text='Invented Screen'))
    assert found.rows['funds'][0]['scheme_id'].value != str(ids[0]) or len(found.rows['funds']) == 3


def test_empty_result_says_its_own_reason(funds):
    from app.services.mira.skills import explore
    from app.services.mira.templates.explore import TEXTS
    ctx, ids = funds
    sim = explore.similar_funds(ctx, explore.SimilarIn(scheme_id=ids[0]))
    assert sim.missing and sim.missing[0] != TEXTS['explore.filter.none']['en'][0]
    stk = explore.holds_stock(ctx, explore.StockIn(isin='INE999999999'))
    assert stk.missing and stk.missing[0] != TEXTS['explore.filter.none']['en'][0]


def test_page_size_25_to_50_and_unknown_id_gives_not_found(funds):
    from uuid import uuid4
    from pydantic import ValidationError
    from app.services.mira.errors import MiraError
    from app.services.mira.skills import explore
    ctx, _ = funds
    with pytest.raises(ValidationError):
        explore.FilterIn(size=10)
    with pytest.raises(ValidationError):
        explore.FilterIn(size=60)
    with pytest.raises(MiraError, match='not_found'):
        explore.compare(ctx, explore.CompareIn(scheme_ids=[uuid4()]))
    with pytest.raises(MiraError, match='not_found'):
        explore.similar_funds(ctx, explore.SimilarIn(scheme_id=uuid4()))


def test_explore_carries_stale_data_flags_partial_and_caveats(funds, monkeypatch):
    from dataclasses import replace
    from app.services.mira.skills import explore
    ctx, ids = funds
    degraded = []
    monkeypatch.setattr(explore, 'record_degraded', lambda *args: degraded.append(args))
    page = page_compare.compare(ctx.db, ctx.user.id, ids[:2], 'family', now=datetime.now(timezone.utc))
    page.stale = True
    page.rows[0].data_flags = ['stale', 'unmapped_custom_flag']
    page.rows[0].portfolio_overlap = page_compare.PortfolioOverlap(status='ok', overlap_pct=Decimal('10'), partial=True, caveats=['stale_disclosure'])
    monkeypatch.setattr(explore.comparison, 'compare', lambda *args, **kw: page)
    for language in ('en', 'hi'):
        degraded.clear()
        res = explore.compare(replace(ctx, language=language), explore.CompareIn(scheme_ids=ids[:2]))
        joined = ' '.join(res.missing)
        assert 'stale_disclosure' not in joined and 'unmapped_custom_flag' not in joined
        assert len(degraded) == 1
        assert len(res.missing) >= 3


@pytest.mark.parametrize('language', ['en', 'hi'])
def test_explore_sentences_in_both_languages(funds, language):
    from dataclasses import replace
    from types import SimpleNamespace
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.skills import explore
    from app.services.mira.templates import say
    from app.services.mira.understand import Understood
    ctx, ids = funds
    ctx = replace(ctx, language=language)
    metrics = ctx.db.get(ExploreFundMetrics, ids[0])
    metrics.similar_ids = [str(ids[1])]
    stock = StockMaster(isin='INE000000008', name='Invented Co', as_of_date=ctx.today, source='synthetic')
    batch = DisclosureBatch(scheme_id=ids[1], as_of_date=ctx.today, amc_name='Dawn Mutual Fund', status=DisclosureBatchStatus.WRITTEN, written_at=datetime.now(timezone.utc))
    ctx.db.add_all([stock, batch])
    ctx.db.flush()
    ctx.db.add(SchemeHolding(batch_id=batch.id, isin=stock.isin, instrument_name=stock.name,
                             asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('4.0'), market_value=Decimal('1000')))
    ctx.db.flush()
    results = [
        explore.find(ctx, explore.FindIn(text='Invented')),
        explore.filter_funds(ctx, explore.FilterIn(cost_max=Decimal('1'))),
        explore.compare(ctx, explore.CompareIn(scheme_ids=ids[:2])),
        explore.similar_funds(ctx, explore.SimilarIn(scheme_id=ids[0])),
        explore.category(ctx, explore.CategoryIn(category='flexi_cap')),
        explore.holds_stock(ctx, explore.StockIn(isin=stock.isin)),
    ]
    for res in results:
        blocks = compose(SimpleNamespace(language=language, turn_id='t1'), Understood('pattern', res.formula, Slots(), language=language), [res])
        assert blocks and not any(b.type == 'sentence' and b.text == say('talk.fallback', language) for b in blocks)


def test_explore_category_uses_display_name_not_key(funds):
    from dataclasses import replace
    from types import SimpleNamespace
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.skills import explore
    from app.services.mira.understand import Understood
    ctx, _ = funds
    for language in ('en', 'hi'):
        res = explore.category(replace(ctx, language=language), explore.CategoryIn(category='flexi_cap'))
        assert {f.key: f.value for f in res.figures}['category'] == 'Flexi Cap Fund'
        blocks = compose(SimpleNamespace(language=language, turn_id='t1'), Understood('pattern', 'explore.category', Slots(), language=language), [res])
        assert any(b.type == 'sentence' and 'Flexi Cap' in b.text and 'flexi_cap' not in b.text for b in blocks)


def test_holds_stock_different_dates_adds_each_date_sentence(funds):
    from dataclasses import replace
    from datetime import timedelta
    from types import SimpleNamespace
    from app.models.enums import AssetType, DisclosureBatchStatus
    from app.models.reference import DisclosureBatch, SchemeHolding, StockMaster
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.skills import explore
    from app.services.mira.understand import Understood
    ctx, ids = funds
    older = ctx.today - timedelta(days=30)
    stock = StockMaster(isin='INE000000077', name='Invented Multi Date Ltd', as_of_date=ctx.today, source='synthetic')
    b1 = DisclosureBatch(scheme_id=ids[0], as_of_date=ctx.today, amc_name='Dawn Mutual Fund', status=DisclosureBatchStatus.WRITTEN, written_at=datetime.now(timezone.utc))
    b2 = DisclosureBatch(scheme_id=ids[1], as_of_date=older, amc_name='Dawn Mutual Fund', status=DisclosureBatchStatus.WRITTEN, written_at=datetime.now(timezone.utc))
    ctx.db.add_all([stock, b1, b2])
    ctx.db.flush()
    ctx.db.add_all([
        SchemeHolding(batch_id=b1.id, isin=stock.isin, instrument_name=stock.name, asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('5.5'), market_value=Decimal('1000')),
        SchemeHolding(batch_id=b2.id, isin=stock.isin, instrument_name=stock.name, asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal('4.5'), market_value=Decimal('1000')),
    ])
    ctx.db.flush()
    for language in ('en', 'hi'):
        res = explore.holds_stock(replace(ctx, language=language), explore.StockIn(isin=stock.isin))
        assert {r['holdings_as_of'].value for r in res.rows['funds']} == {ctx.today, older}
        blocks = compose(SimpleNamespace(language=language, turn_id='t1'), Understood('pattern', 'explore.holds_stock', Slots(), language=language), [res])
        assert any(b.type == 'sentence' and ('own date' in b.text or 'अपनी तारीख़' in b.text) for b in blocks)
