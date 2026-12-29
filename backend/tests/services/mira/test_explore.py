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
        ctx.db.add(ExploreFundMetrics(scheme_id=scheme.id, name=scheme.name, amc_name=scheme.amc_name,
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
