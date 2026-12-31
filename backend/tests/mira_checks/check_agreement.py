"""Run 6c: verify every numeric Mira skill against its page service and 12 hand-computed figures."""
import asyncio
from collections import defaultdict
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import UUID

import pytest
from sqlalchemy import select

from app.api import gold as gold_api
from app.api import home as home_api
from app.api import real_estate as re_api
from app.models.enums import AssetType, PlanType, TransactionType
from app.models.folio import Folio
from app.models.reference import StockMaster
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.analytics.investment_withdrawal import compute_investment_withdrawal
from app.services.analytics.lookthrough import build_lookthrough_table
from app.services.analytics.overlap import compute_overlap as page_overlap
from app.services.analytics.ter import _direct_ter_gaps, _latest_ter_for_scheme, _weighted_ter_for_holdings
from app.services.dashboard.cash_flow import compute_cash_flow
from app.services.dashboard.holdings import _process_folio_lots, compute_holdings
from app.services.dashboard.sip import _folio_transactions_by_id, _references, compute_active_sips, sip_streams, statement_date
from app.services.dashboard.xirr import calculate_dashboard_xirr
from app.services.explore import compare as explore_compare, lists as explore_lists, search as explore_search, similar as explore_similar, stock_funds as explore_stock_funds
from app.services.explore.holdings_changes import holdings_changes
from app.services.explore.overview import overview as explore_overview
from app.services.explore.screener import ScreenFilters, screen as explore_screen
from app.services.folio_health.view import health_view
from app.services.fund_page.composition import build_composition
from app.services.fund_page.manager import build_manager
from app.services.fund_page.overlap import build_fund_comparison
from app.services.fund_page.returns import inception_returns
from app.services.fund_page.risk import compute_risk
from app.services.fund_page.scope import ScopeContext as FundScopeContext
from app.services.home.allocation import build_allocation, load_allocation
from app.services.home.benchmarks import load_cap_mix, recommend_benchmark
from app.services.home.context import ScopeContext, load_home_inputs
from app.services.home.wealth import build_wealth_series
from app.services.mira.registry import all_skills
from app.services.mira.skills.shared import stored_analytics, stored_disclosure
from app.services.tax.classes import TaxClass
from app.services.tax.lots import build_lots, exemption_used_this_year, lots_turning_long_term
from app.services.tax.report import tax_report
from app.services.tax.rules import rule_for
from app.services.tax.whatif import run_whatif
from app.services.tax.whatif_lots import SellInput, select_lots
from app.services.tax.whatif_schemas import SellIn, WhatIfRequest
from tests.mira_checks.c_cases import NOW, TODAY, build_family

CENT = Decimal('0.01')

NO_PAGE_SKILLS = frozenset({
    'portfolio.second_you',
    'explain.term',
    'explain.how_calculated',
    'explain.app_help',
    'explain.why_moved',
})

NON_NUMERIC_SKILLS = frozenset({
    'fund.manager',
    'records.freshness',
    'records.family',
    'records.journal',
    'records.vault',
})

# ---------------------------------------------------------------------------
# 12 hand-computed figures from c_cases.py (NAV on 2026-12-29 = base + 26.25 + 0.10 * idx):
#   elss=126.25, debt=76.35, sold_out=106.45, regular_plan=146.55, direct_plan=156.65,
#   sip_active=116.75, dividend_fund=86.85, switch_target=136.95, gold_etf=97.05 (child only)
#
# 1. portfolio.total_value (Asha):
#    200*126.25 (25250.00) + 146*116.75 (17045.50) + 80*146.55 (11724.00) + 21.481*136.95 (2941.82)
#    = 56961.32
# 2. portfolio.total_value (Vikram):
#    100*156.65 (15665.00) + 400*76.35 (30540.00) = 46205.00
# 3. portfolio.total_value (Meera):
#    200*86.85 (17370.00) + 108*126.25 (13635.00) = 31005.00
# 4. portfolio.total_value (Family, child Kabir 100*97.05=9705.00 excluded):
#    56961.32 + 46205.00 + 31005.00 = 134171.32
# 5. portfolio.holdings fund_count (Family):
#    elss, debt, regular_plan, direct_plan, sip_active, dividend_fund, switch_target = 7
# 6. assets.gold total (Family):
#    10g * 8000 (Asha physical) + 5g * 8000 (Vikram SGB) = 80000 + 40000 = 120000.00
# 7. assets.property total (Family):
#    5000000 * (60% + 40%) = 5000000.00
# 8. assets.property owed (Family):
#    1500000 * 100% = 1500000.00
# 9. assets.debt total (Family):
#    400 * 76.35 (Vikram debt fund) = 30540.00
# 10. sips.payouts payout_total (Family, all):
#     600.00 (Nov 20) + 400.00 (Dec 10) = 1000.00
# 11. sips.list sip_monthly (Family):
#     5000.00 (Asha active SIP) + 3000.00 (Vikram active SIP) = 8000.00
# 12. costs.regular_vs_direct extra (Family):
#     11724.00 * (1.85 - 0.75) / 100 = 128.964 -> 128.96
# ---------------------------------------------------------------------------
HAND_FIGURES = {
    'asha_total': Decimal('56961.32'),
    'vikram_total': Decimal('46205.00'),
    'meera_total': Decimal('31005.00'),
    'family_total': Decimal('134171.32'),
    'family_fund_count': Decimal('7'),
    'family_gold': Decimal('120000.00'),
    'family_property': Decimal('5000000.00'),
    'family_owed': Decimal('1500000.00'),
    'family_debt': Decimal('30540.00'),
    'family_payouts': Decimal('1000.00'),
    'family_sip_monthly': Decimal('8000.00'),
    'family_regular_extra': Decimal('128.96'),
}


def _q2(value: Decimal) -> Decimal:
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _fig_map(result) -> dict[str, Decimal]:
    return {f.key: Decimal(f.value) for f in result.figures if f.unit in ('inr', 'pct', 'units', 'count')}


def _run_skill(skills_by_key, ctx, key: str, **kwargs):
    entry = skills_by_key[key]
    return entry.execute(ctx, entry.inputs(**kwargs))


def _page_scope(db, user, member_ids: tuple[UUID, ...], members: tuple[HouseholdMember, ...]) -> ScopeContext:
    if len(member_ids) == 1:
        member = next(m for m in members if m.id == member_ids[0])
        return ScopeContext('member', member.id, member_ids, (), member.name)
    return ScopeContext('aggregate', None, member_ids, (), 'Family')


def _fund_page_scope(member_ids: tuple[UUID, ...]) -> FundScopeContext:
    if len(member_ids) == 1:
        return FundScopeContext(list(member_ids), str(member_ids[0]), False)
    return FundScopeContext(list(member_ids), 'combined', True)


def test_agreement(db_session):
    fx = build_family(db_session)
    ctx = fx.ctx
    db = ctx.db
    skills_by_key = {s.key: s for s in all_skills()}

    adult_ids = tuple(m.id for m in fx.adults)
    scopes: list[tuple[str, UUID | None, tuple[UUID, ...]]] = [('family', None, adult_ids)]
    for adult in fx.adults:
        scopes.append((adult.name, adult.id, (adult.id,)))

    mismatches: list[str] = []
    pack_stats: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])  # [skills, figures, different]
    seen_skills: set[str] = set()
    not_run: list[str] = []
    compared: set[str] = set()

    def check(pack: str, case_label: str, expected: Decimal, actual: Decimal):
        pack_stats[pack][1] += 1
        compared.add(case_label.removeprefix('hand:').split(':')[0])
        if _q2(expected) != _q2(actual):
            pack_stats[pack][2] += 1
            mismatches.append(f'#{len(mismatches) + 1} [{case_label}] expected={expected}, actual={actual}')

    def mark_skill(pack: str, key: str):
        if key not in seen_skills:
            seen_skills.add(key)
            pack_stats[pack][0] += 1

    # Hand-checked assertions (12 figures)
    hand_checks = [
        ('portfolio', 'hand:asha_total', HAND_FIGURES['asha_total'],
         _fig_map(_run_skill(skills_by_key, ctx, 'portfolio.total_value', member_id=fx.adults[0].id))['total']),
        ('portfolio', 'hand:vikram_total', HAND_FIGURES['vikram_total'],
         _fig_map(_run_skill(skills_by_key, ctx, 'portfolio.total_value', member_id=fx.adults[1].id))['total']),
        ('portfolio', 'hand:meera_total', HAND_FIGURES['meera_total'],
         _fig_map(_run_skill(skills_by_key, ctx, 'portfolio.total_value', member_id=fx.adults[2].id))['total']),
        ('portfolio', 'hand:family_total', HAND_FIGURES['family_total'],
         _fig_map(_run_skill(skills_by_key, ctx, 'portfolio.total_value'))['total']),
        ('portfolio', 'hand:family_fund_count', HAND_FIGURES['family_fund_count'],
         _fig_map(_run_skill(skills_by_key, ctx, 'portfolio.holdings'))['fund_count']),
        ('assets', 'hand:family_gold', HAND_FIGURES['family_gold'],
         _fig_map(_run_skill(skills_by_key, ctx, 'assets.gold'))['total']),
        ('assets', 'hand:family_property', HAND_FIGURES['family_property'],
         _fig_map(_run_skill(skills_by_key, ctx, 'assets.property'))['total']),
        ('assets', 'hand:family_owed', HAND_FIGURES['family_owed'],
         _fig_map(_run_skill(skills_by_key, ctx, 'assets.property'))['owed']),
        ('assets', 'hand:family_debt', HAND_FIGURES['family_debt'],
         _fig_map(_run_skill(skills_by_key, ctx, 'assets.debt'))['total']),
        ('sips', 'hand:family_payouts', HAND_FIGURES['family_payouts'],
         _fig_map(_run_skill(skills_by_key, ctx, 'sips.payouts'))['payout_total']),
        ('sips', 'hand:family_sip_monthly', HAND_FIGURES['family_sip_monthly'],
         _fig_map(_run_skill(skills_by_key, ctx, 'sips.list'))['sip_monthly']),
        ('costs', 'hand:family_regular_extra', HAND_FIGURES['family_regular_extra'],
         _fig_map(_run_skill(skills_by_key, ctx, 'costs.regular_vs_direct'))['extra']),
    ]
    for pack, label, exp, act in hand_checks:
        check(pack, label, exp, act)

    # 1. PORTFOLIO
    for sname, mid, mids in scopes:
        pscope = _page_scope(db, fx.user, mids, fx.adults)

        # portfolio.total_value
        mark_skill('portfolio', 'portfolio.total_value')
        res = _run_skill(skills_by_key, ctx, 'portfolio.total_value', member_id=mid)
        inp = asyncio.run(load_home_inputs(db, pscope, TODAY, nav_start=TODAY - timedelta(days=15)))
        check('portfolio', f'portfolio.total_value:{sname}', home_api._total_value(inp), _fig_map(res)['total'])

        # portfolio.change_explained (2 periods)
        mark_skill('portfolio', 'portfolio.change_explained')
        inp_ce = asyncio.run(load_home_inputs(db, pscope, TODAY, nav_start=TODAY - timedelta(days=400), view='fund'))
        for period in ('1D', '1M'):
            res = _run_skill(skills_by_key, ctx, 'portfolio.change_explained', member_id=mid, period=period)
            fmap = _fig_map(res)
            wealth = build_wealth_series(db, pscope, inp_ce, today=TODAY, period=period)
            check('portfolio', f'portfolio.change_explained:{sname}:{period}:market', wealth.change_amount, fmap['market'])
            check('portfolio', f'portfolio.change_explained:{sname}:{period}:net',
                  wealth.net_contributions, fmap['new_money'] + fmap.get('moving', Decimal('0')))

        # portfolio.returns
        mark_skill('portfolio', 'portfolio.returns')
        res = _run_skill(skills_by_key, ctx, 'portfolio.returns', member_id=mid)
        fmap = _fig_map(res)
        holdings = asyncio.run(compute_holdings(db, list(mids), allow_stale_today=True, stored_only=True))
        xirr_sum = calculate_dashboard_xirr(db, list(mids), holdings)
        for k in ('lifetime_xirr', 'current_holdings_xirr', 'lifetime_since_purchase', 'current_holdings_since_purchase'):
            val = getattr(xirr_sum, k)
            if val is not None and k in fmap:
                check('portfolio', f'portfolio.returns:{sname}:{k}', Decimal(val) * 100, fmap[k])

        # portfolio.allocation
        mark_skill('portfolio', 'portfolio.allocation')
        res = _run_skill(skills_by_key, ctx, 'portfolio.allocation', member_id=mid)
        fmap = _fig_map(res)
        if mid is None:
            pages = [asyncio.run(load_allocation(db, fx.user.id, scope='member', household_member_ids=(m,),
                                                 members=[(m, db.get(HouseholdMember, m).name)], on=TODAY)) for m in mids]
            amounts = {k: sum((r.value for p in pages for r in p.classes if r.key == k and r.value is not None), Decimal('0'))
                       for k in ('equity', 'debt', 'gold', 'real_estate', 'others')}
            alloc_page = build_allocation(total_value=sum(amounts.values(), Decimal('0')), mix=None, buckets=amounts, members=None)
        else:
            alloc_page = asyncio.run(load_allocation(db, fx.user.id, scope='member', household_member_ids=mids,
                                                     members=[(mid, sname)], on=TODAY))
        check('portfolio', f'portfolio.allocation:{sname}:total', alloc_page.total_value, fmap['allocation_total'])
        row_by_name = {r['name'].value: r for r in res.rows['allocation']}
        for cls_row in alloc_page.classes:
            if cls_row.status == 'live' and cls_row.value is not None and cls_row.value > 0:
                check('portfolio', f'portfolio.allocation:{sname}:{cls_row.label}:val', cls_row.value, row_by_name[cls_row.label]['value'].value)
                check('portfolio', f'portfolio.allocation:{sname}:{cls_row.label}:pct', cls_row.percentage, row_by_name[cls_row.label]['share'].value)

        # portfolio.holdings
        mark_skill('portfolio', 'portfolio.holdings')
        res = _run_skill(skills_by_key, ctx, 'portfolio.holdings', member_id=mid)
        grouped = defaultdict(lambda: Decimal('0'))
        for row in holdings:
            if row.current_value is not None:
                grouped[row.scheme_name] += Decimal(row.current_value)
        check('portfolio', f'portfolio.holdings:{sname}:count', Decimal(len(grouped)), _fig_map(res)['fund_count'])
        h_rows = {r['name'].value: r['value'].value for r in res.rows['holdings']}
        for name, val in grouped.items():
            check('portfolio', f'portfolio.holdings:{sname}:{name}', val, h_rows[name])

        # portfolio.movers
        mark_skill('portfolio', 'portfolio.movers')
        res = _run_skill(skills_by_key, ctx, 'portfolio.movers', member_id=mid)
        m_inp = asyncio.run(load_home_inputs(db, pscope, TODAY, nav_start=TODAY - timedelta(days=15), view='fund'))
        m_rows = {r['name'].value: r['change'].value for r in res.rows['funds']}
        for mf in m_inp.movers.funds:
            check('portfolio', f'portfolio.movers:{sname}:{mf.name}', mf.change, m_rows[mf.name])

        # portfolio.money_in_out (2 periods)
        mark_skill('portfolio', 'portfolio.money_in_out')
        iw = asyncio.run(compute_investment_withdrawal(db, list(mids), stored_only=True))
        for period in ('2026-11', '2026-12'):
            res = _run_skill(skills_by_key, ctx, 'portfolio.money_in_out', member_id=mid, period=period)
            fmap = _fig_map(res)
            bucket = next((b for b in iw.monthly if b.period == period and b.entries), None)
            if bucket is not None and fmap:
                check('portfolio', f'portfolio.money_in_out:{sname}:{period}:in', Decimal(bucket.invested), fmap['put_in'])
                check('portfolio', f'portfolio.money_in_out:{sname}:{period}:out', Decimal(bucket.withdrawn), fmap['taken_out'])

        # portfolio.benchmark_gap (2 periods)
        mark_skill('portfolio', 'portfolio.benchmark_gap')
        mix = load_cap_mix(db, fx.user.id, scope=pscope.scope, household_member_ids=pscope.member_ids) if mid else None
        choice = recommend_benchmark(mix)
        for period in ('1M', '1Y'):
            res = _run_skill(skills_by_key, ctx, 'portfolio.benchmark_gap', member_id=mid, period=period)
            fmap = _fig_map(res)
            wealth = build_wealth_series(db, pscope, inp_ce, today=TODAY, period=period, benchmark=choice.index)
            if wealth.change_pct is not None and wealth.benchmark and wealth.benchmark.pct is not None and fmap:
                check('portfolio', f'portfolio.benchmark_gap:{sname}:{period}:gap',
                      wealth.change_pct - wealth.benchmark.pct, fmap['gap'])

    # 2. FUND
    elss_scheme = fx.schemes['elss']
    for sname, mid, _ in scopes:
        mark_skill('fund', 'fund.facts')
        res = _run_skill(skills_by_key, ctx, 'fund.facts', member_id=mid, fund=elss_scheme.id)
        ov = explore_overview(db, fx.user.id, elss_scheme.id, now=NOW)
        check('fund', f'fund.facts:{sname}:size', ov.facts.size * Decimal('100000'), _fig_map(res)['size'])

        mark_skill('fund', 'fund.returns')
        inc = inception_returns(db, elss_scheme, TODAY)
        for period in ('1M', '1Y'):
            res = _run_skill(skills_by_key, ctx, 'fund.returns', member_id=mid, fund=elss_scheme.id, period=period)
            check('fund', f'fund.returns:{sname}:{period}', Decimal(inc.rows['fund'][period]), _fig_map(res)['return_pct'])

        mark_skill('fund', 'fund.risk')
        res = _run_skill(skills_by_key, ctx, 'fund.risk', member_id=mid, fund=elss_scheme.id)
        rsk = compute_risk(db, elss_scheme, TODAY)
        check('fund', f'fund.risk:{sname}:fall', Decimal(rsk.max_drawdown.value), _fig_map(res)['fall'])

        mark_skill('fund', 'fund.holds')
        res = _run_skill(skills_by_key, ctx, 'fund.holds', member_id=mid, fund=elss_scheme.id)
        comp = build_composition(db, elss_scheme, TODAY)
        check('fund', f'fund.holds:{sname}:count', Decimal(comp.stock_count), _fig_map(res)['stock_count'])
        h_by_name = {r['name'].value: r['share'].value for r in res.rows['holdings']}
        for item in comp.top10:
            check('fund', f'fund.holds:{sname}:{item.name}', Decimal(item.weight), h_by_name[item.name])

        mark_skill('fund', 'fund.costs')
        res = _run_skill(skills_by_key, ctx, 'fund.costs', member_id=mid, fund=elss_scheme.id)
        fmap = _fig_map(res)
        mids = adult_ids if mid is None else (mid,)
        held = [h for h in asyncio.run(compute_holdings(db, list(mids), allow_stale_today=True, stored_only=True))
                if h.scheme_id == str(elss_scheme.id) and h.current_value is not None]
        if held:
            wt = asyncio.run(_weighted_ter_for_holdings(db, held))
            check('fund', f'fund.costs:{sname}:expense', Decimal(wt.weighted_ter), fmap['expense'])
            check('fund', f'fund.costs:{sname}:cost', Decimal(wt.cost_1y), fmap['annual_cost'])
        else:
            ter = _latest_ter_for_scheme(db, elss_scheme.id)
            check('fund', f'fund.costs:{sname}:expense', ter[0], fmap['expense'])

        mark_skill('fund', 'fund.changes')
        res = _run_skill(skills_by_key, ctx, 'fund.changes', member_id=mid, fund=elss_scheme.id)
        chg = holdings_changes(db, elss_scheme.id, now=NOW)
        mgr = build_manager(db, elss_scheme, TODAY)
        exp_changes = len([r for r in chg.rows if r.kind in ('new', 'exited')]) + len(
            [m for m in mgr.managers if m.managing_since and chg.comparison.previous_month < m.managing_since <= TODAY]
        )
        check('fund', f'fund.changes:{sname}:count', Decimal(exp_changes), _fig_map(res)['change_count'])

    # 3. SIPS
    for sname, mid, mids in scopes:
        mark_skill('sips', 'sips.list')
        res = _run_skill(skills_by_key, ctx, 'sips.list', member_id=mid)
        active = [r for r in compute_active_sips(db, list(mids), today=TODAY) if r.status == 'active']
        fmap = _fig_map(res)
        if active:
            check('sips', f'sips.list:{sname}:count', Decimal(sum(r.series_count for r in active)), fmap['sip_count'])
            check('sips', f'sips.list:{sname}:monthly', sum(Decimal(r.sip_amount) * r.series_count for r in active), fmap['sip_monthly'])

        mark_skill('sips', 'sips.missed')
        folios = db.scalars(select(Folio).where(Folio.household_member_id.in_(mids))).all()
        refs = _references(db, folios)
        by_folio = _folio_transactions_by_id(db, folios)
        for period in (None, '2026-12'):
            res = _run_skill(skills_by_key, ctx, 'sips.missed', member_id=mid, period=period)
            fmap = _fig_map(res)
            if fmap:
                exp_missed = sum(stream.missed(statement_date(f, refs, TODAY))
                                 for f in folios if _process_folio_lots(by_folio.get(f.id, []))[0] > 0
                                 for stream in sip_streams(by_folio.get(f.id, []), statement_date(f, refs, TODAY)))
                check('sips', f'sips.missed:{sname}:{period}', Decimal(exp_missed), fmap['missed_count'])

        mark_skill('sips', 'sips.history')
        for period in (None, '2026-11'):
            res = _run_skill(skills_by_key, ctx, 'sips.history', member_id=mid, period=period)
            fmap = _fig_map(res)
            if fmap:
                all_paid = [amt for f in folios for s in sip_streams(by_folio.get(f.id, []), statement_date(f, refs, TODAY))
                            for paid_on, amt in s.paid if period is None or f'{paid_on:%Y-%m}' == period]
                check('sips', f'sips.history:{sname}:{period}:count', Decimal(len(all_paid)), fmap['installments'])
                check('sips', f'sips.history:{sname}:{period}:total', sum(all_paid, Decimal('0')), fmap['sip_invested'])

        mark_skill('sips', 'sips.find_transaction')
        for period in (None, '2026-12'):
            res = _run_skill(skills_by_key, ctx, 'sips.find_transaction', member_id=mid, period=period)
            q_tx = select(Transaction).join(Folio, Folio.id == Transaction.folio_id).where(Folio.household_member_id.in_(mids))
            if period == '2026-12':
                q_tx = q_tx.where(Transaction.date >= TODAY.replace(day=1), Transaction.date <= TODAY)
            txns = db.scalars(q_tx).all()
            fmap = _fig_map(res)
            if txns:
                check('sips', f'sips.find_transaction:{sname}:{period}', Decimal(len(txns)), fmap['transaction_count'])

        mark_skill('sips', 'sips.payouts')
        cf = [r for r in compute_cash_flow(db, list(mids)) if r.type == TransactionType.DIVIDEND_PAYOUT]
        for period in (None, '2026-12'):
            res = _run_skill(skills_by_key, ctx, 'sips.payouts', member_id=mid, period=period)
            fmap = _fig_map(res)
            filtered = [r for r in cf if period is None or r.date.strftime('%Y-%m') == period]
            if filtered:
                check('sips', f'sips.payouts:{sname}:{period}', sum(Decimal(r.amount) for r in filtered), fmap['payout_total'])

    # 4. OVERLAP
    for sname, mid, mids in scopes:
        mark_skill('overlap', 'overlap.two_funds')
        res = _run_skill(skills_by_key, ctx, 'overlap.two_funds', member_id=mid,
                         fund=fx.schemes['elss'].id, fund_b=fx.schemes['direct_plan'].id)
        fmap = _fig_map(res)
        if fmap:
            cmp_page = asyncio.run(build_fund_comparison(db, fx.schemes['elss'], fx.schemes['direct_plan'],
                                                         _fund_page_scope(mids), TODAY))
            check('overlap', f'overlap.two_funds:{sname}', Decimal(cmp_page.overlap_pct), fmap['overlap_share'])

        mark_skill('overlap', 'overlap.all_funds')
        res = _run_skill(skills_by_key, ctx, 'overlap.all_funds', member_id=mid)
        fmap = _fig_map(res)
        if fmap:
            async def _ov():
                async with stored_analytics(db, list(mids)):
                    return await page_overlap(db, list(mids))
            ov_page = asyncio.run(_ov())
            pair_map = {(r['name'].value, r['fund_b'].value): r['share'].value for r in res.rows['pairs']}
            for p in ov_page.pairs_above_low:
                check('overlap', f'overlap.all_funds:{sname}:{p.fund_a.scheme_name}:{p.fund_b.scheme_name}',
                      p.overlap_pct, pair_map[(p.fund_a.scheme_name, p.fund_b.scheme_name)])

        mark_skill('overlap', 'overlap.sector')
        res = _run_skill(skills_by_key, ctx, 'overlap.sector', member_id=mid)
        lt = build_lookthrough_table(asyncio.run(stored_disclosure(db, list(mids))))
        isins = {r.isin for r in lt.rows if r.isin}
        sec_master = {r.isin: r.sector for r in db.query(StockMaster).filter(StockMaster.isin.in_(isins)).all()}
        sec_totals = defaultdict(lambda: [Decimal('0'), Decimal('0')])
        for r in lt.rows:
            if r.asset_type not in (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL):
                continue        # a government bond has no sector; the skill counts shares only
            sname_sec = sec_master.get(r.isin) or r.sector_raw or 'Unclassified'
            sec_totals[sname_sec][0] += r.exposure_value
            sec_totals[sname_sec][1] += r.exposure_pct
        sec_rows = {r['name'].value: r for r in res.rows['sectors']}
        for s_key, (amt, pct) in sec_totals.items():
            check('overlap', f'overlap.sector:{sname}:{s_key}:amt', amt, sec_rows[s_key]['amount'].value)
            check('overlap', f'overlap.sector:{sname}:{s_key}:pct', pct, sec_rows[s_key]['share'].value)

        mark_skill('overlap', 'overlap.stock')
        res = _run_skill(skills_by_key, ctx, 'overlap.stock', member_id=mid)
        stk_rows = {r['name'].value: r for r in res.rows['stocks']}
        for r in lt.rows:
            if r.asset_type not in (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL):
                continue
            check('overlap', f'overlap.stock:{sname}:{r.instrument_name}:amt', r.exposure_value, stk_rows[r.instrument_name]['amount'].value)
            check('overlap', f'overlap.stock:{sname}:{r.instrument_name}:pct', r.exposure_pct, stk_rows[r.instrument_name]['share'].value)

    # 5. COSTS
    for sname, mid, mids in scopes:
        mark_skill('costs', 'costs.expense')
        res = _run_skill(skills_by_key, ctx, 'costs.expense', member_id=mid)
        held = [h for h in asyncio.run(compute_holdings(db, list(mids), allow_stale_today=True, stored_only=True))
                if h.current_value is not None]
        wt = asyncio.run(_weighted_ter_for_holdings(db, held))
        fmap = _fig_map(res)
        check('costs', f'costs.expense:{sname}:cost', Decimal(wt.cost_1y), fmap['annual_cost'])
        check('costs', f'costs.expense:{sname}:ter', Decimal(wt.weighted_ter), fmap['expense'])

        mark_skill('costs', 'costs.regular_vs_direct')
        res = _run_skill(skills_by_key, ctx, 'costs.regular_vs_direct', member_id=mid)
        fmap = _fig_map(res)
        reg = [h for h in held if h.plan_type == PlanType.REGULAR]
        if reg:
            ters = {r.scheme_id: t for r in reg if (t := _latest_ter_for_scheme(db, UUID(r.scheme_id)))}
            gaps = _direct_ter_gaps(db, reg, ters, held=PlanType.REGULAR)
            exp_extra = sum((Decimal(r.current_value) * gaps[r.scheme_id] / 100 for r in reg if r.scheme_id in gaps), Decimal('0'))
            check('costs', f'costs.regular_vs_direct:{sname}', exp_extra, fmap['extra'])

    mark_skill('costs', 'costs.exit_load_today')
    res = _run_skill(skills_by_key, ctx, 'costs.exit_load_today', member_id=fx.adults[0].id,
                     fund=fx.schemes['sip_active'].id, amount=Decimal('5000'))
    lots_sel = select_lots(db, member_id=fx.adults[0].id, sell=SellInput(fx.schemes['sip_active'].id, None, 'amount', Decimal('5000')), sale_date=TODAY)
    check('costs', 'costs.exit_load_today:Asha', sum((l.load for l in lots_sel.lots), Decimal('0')), _fig_map(res)['exit_load'])

    # 6. TAX
    for sname, mid, mids in scopes:
        mark_skill('tax', 'tax.gains_this_year')
        mark_skill('tax', 'tax.report')
        for ty in ('2026-27', '2025-26'):
            rep = tax_report(db, member_ids=list(mids), tax_year=ty, today=TODAY)
            res_g = _run_skill(skills_by_key, ctx, 'tax.gains_this_year', member_id=mid, period=ty)
            res_r = _run_skill(skills_by_key, ctx, 'tax.report', member_id=mid, period=ty)
            check('tax', f'tax.gains_this_year:{sname}:{ty}', rep.estimated_tax, _fig_map(res_g)['estimated_tax'])
            rmap = _fig_map(res_r)
            check('tax', f'tax.report:{sname}:{ty}:tax', rep.estimated_tax, rmap['estimated_tax'])
            check('tax', f'tax.report:{sname}:{ty}:st', rep.realised_st, rmap['realised_st'])
            check('tax', f'tax.report:{sname}:{ty}:lt', rep.realised_lt, rmap['realised_lt'])

        mark_skill('tax', 'tax.allowance_left')
        res = _run_skill(skills_by_key, ctx, 'tax.allowance_left', member_id=mid)
        limit = rule_for(db, TaxClass.EQUITY_ORIENTED, TODAY).ltcg_exemption
        row_by_owner = {r['allowance_left'].owner: r['allowance_left'].value for r in res.rows['members']}
        for m_id in mids:
            m_name = db.get(HouseholdMember, m_id).name
            exp_left = max(limit - exemption_used_this_year(db, m_id, TODAY), Decimal('0'))
            check('tax', f'tax.allowance_left:{sname}:{m_name}', exp_left, row_by_owner[m_name])

        mark_skill('tax', 'tax.lots')
        res = _run_skill(skills_by_key, ctx, 'tax.lots', member_id=mid)
        exp_lots = [l for m_id in mids for l in build_lots(db, member_id=m_id, scheme_id=None, as_of=TODAY)]
        check('tax', f'tax.lots:{sname}:count', Decimal(len(exp_lots)), _fig_map(res)['lot_count'])

        mark_skill('tax', 'tax.turning_long_term')
        res = _run_skill(skills_by_key, ctx, 'tax.turning_long_term', member_id=mid, days=30)
        exp_turn = [l for m_id in mids for l in lots_turning_long_term(build_lots(db, member_id=m_id, scheme_id=None, as_of=TODAY), TODAY, 30)]
        fmap = _fig_map(res)
        if exp_turn:
            check('tax', f'tax.turning_long_term:{sname}:count', Decimal(len(exp_turn)), fmap['lot_count'])

    mark_skill('tax', 'tax.sale_what_if')
    for adult, skey in ((fx.adults[0], 'regular_plan'), (fx.adults[1], 'direct_plan'), (fx.adults[2], 'dividend_fund')):
        scheme = fx.schemes[skey]
        res = _run_skill(skills_by_key, ctx, 'tax.sale_what_if', member_id=adult.id, fund=scheme.id, amount=Decimal('5000'))
        wi = run_whatif(db, WhatIfRequest(member_id=adult.id, sale_date=TODAY, sells=[SellIn(scheme_id=scheme.id, by='amount', value=Decimal('5000'))]))
        fmap = _fig_map(res)
        exp_receive = Decimal(wi.costs.sale_value) - Decimal(wi.costs.exit_load) - Decimal(wi.costs.stt) - Decimal(wi.costs.tax_total)
        check('tax', f'tax.sale_what_if:{adult.name}:receive', exp_receive, fmap['receive'])
        check('tax', f'tax.sale_what_if:{adult.name}:tax', Decimal(wi.costs.tax_total), fmap['tax'])

    # 7. EXPLORE (compare rows by fund name, not by position)
    for sname, mid, _ in scopes:
        pscope_str = str(mid) if mid else 'family'
        mark_skill('explore', 'explore.find')
        res = _run_skill(skills_by_key, ctx, 'explore.find', member_id=mid, text='Invented')
        pg = explore_search.search_funds(db, fx.user.id, 'Invented', now=NOW)
        check('explore', f'explore.find:{sname}:count', Decimal(pg.total_matches), _fig_map(res)['count'])

        mark_skill('explore', 'explore.filter')
        res = _run_skill(skills_by_key, ctx, 'explore.filter', member_id=mid, cost_max=Decimal('1'))
        pg = explore_screen(db, fx.user.id, ScreenFilters(cost_max=Decimal('1'), scope=pscope_str), now=NOW)
        check('explore', f'explore.filter:{sname}:count', Decimal(pg.total), _fig_map(res)['count'])

        mark_skill('explore', 'explore.compare')
        cmp_ids = [fx.schemes['elss'].id, fx.schemes['direct_plan'].id]
        res = _run_skill(skills_by_key, ctx, 'explore.compare', member_id=mid, scheme_ids=cmp_ids)
        pg = explore_compare.compare(db, fx.user.id, cmp_ids, pscope_str, now=NOW)
        by_name = {r['name'].value: r for r in res.rows['funds']}
        for row in pg.rows:
            check('explore', f'explore.compare:{sname}:{row.name}:ret_3y', row.ret_3y, by_name[row.name]['ret_3y'].value)
            check('explore', f'explore.compare:{sname}:{row.name}:ter', row.ter, by_name[row.name]['ter'].value)

        mark_skill('explore', 'explore.similar')
        res = _run_skill(skills_by_key, ctx, 'explore.similar', member_id=mid, scheme_id=elss_scheme.id)
        pg = explore_similar.similar_funds(db, fx.user.id, elss_scheme.id, now=NOW, scope=pscope_str)
        check('explore', f'explore.similar:{sname}:count', Decimal(len(pg.rows)), _fig_map(res)['count'])

        mark_skill('explore', 'explore.category')
        res = _run_skill(skills_by_key, ctx, 'explore.category', member_id=mid, category='large_cap')
        pg = explore_lists.category_funds(db, fx.user.id, 'large_cap', now=NOW, scope=pscope_str)
        check('explore', f'explore.category:{sname}:count', Decimal(pg.total), _fig_map(res)['count'])

        mark_skill('explore', 'explore.holds_stock')
        res = _run_skill(skills_by_key, ctx, 'explore.holds_stock', member_id=mid, isin=fx.stocks[0].isin)
        pg = explore_stock_funds.funds_holding(db, fx.user.id, fx.stocks[0].isin, now=NOW, scope=pscope_str)
        check('explore', f'explore.holds_stock:{sname}:count', Decimal(pg.total), _fig_map(res)['count'])

    # 8. ASSETS
    for sname, mid, mids in scopes:
        g_scope = str(mid) if mid else 'combined'
        mark_skill('assets', 'assets.gold')
        res = _run_skill(skills_by_key, ctx, 'assets.gold', member_id=mid)
        g_dash = gold_api.build_dashboard(db, fx.user.id, g_scope, TODAY)
        fmap = _fig_map(res)
        if g_dash.tiles.total_value:        # nothing owned: the page says ₹0, Mira says there is no gold
            check('assets', f'assets.gold:{sname}', g_dash.tiles.total_value, fmap['total'])

        mark_skill('assets', 'assets.property')
        res = _run_skill(skills_by_key, ctx, 'assets.property', member_id=mid)
        re_dash = re_api.build_dashboard(db, fx.user.id, g_scope, TODAY)
        fmap = _fig_map(res)
        if re_dash.tiles.current_value is not None and re_dash.tiles.current_value > 0:
            check('assets', f'assets.property:{sname}:val', re_dash.tiles.current_value, fmap['total'])
            check('assets', f'assets.property:{sname}:owed', re_dash.tiles.loans, fmap['owed'])

        mark_skill('assets', 'assets.debt')
        res = _run_skill(skills_by_key, ctx, 'assets.debt', member_id=mid)
        fmap = _fig_map(res)
        if fmap:
            # assets.debt computes debt_value / total_mf_value
            h_list = asyncio.run(compute_holdings(db, list(mids), allow_stale_today=True, stored_only=True))
            tot_mf = sum((Decimal(h.current_value) for h in h_list if not h.nav_unavailable), Decimal('0'))
            debt_mf = sum((Decimal(h.current_value) for h in h_list if not h.nav_unavailable and h.asset_class == 'Debt'), Decimal('0'))
            check('assets', f'assets.debt:{sname}:total', debt_mf, fmap['total'])
            check('assets', f'assets.debt:{sname}:share', (debt_mf / tot_mf * 100).quantize(CENT), fmap['share'])

        mark_skill('assets', 'assets.maturity')
        res = _run_skill(skills_by_key, ctx, 'assets.maturity', member_id=mid)
        mat_rows = res.rows.get('maturities', ())
        if g_dash.tiles.next_sgb_maturity is not None and mat_rows:
            sgb_row = next((h for h in g_dash.holdings if h.gold_type == 'sgb'), None)
            if sgb_row is not None and sgb_row.value is not None:
                check('assets', f'assets.maturity:{sname}:value', sgb_row.value, mat_rows[0]['current_value'].value)

        mark_skill('assets', 'assets.missing')
        res = _run_skill(skills_by_key, ctx, 'assets.missing', member_id=mid)
        exp_missing = g_dash.excluded_count + sum(1 for p in re_dash.properties if p.current_value is None)
        check('assets', f'assets.missing:{sname}:count', Decimal(exp_missing), _fig_map(res).get('count', Decimal('0')))

    # 9. RECORDS
    for sname, mid, mids in scopes:
        mark_skill('records', 'records.folio_health')
        res = _run_skill(skills_by_key, ctx, 'records.folio_health', member_id=mid)
        hv = health_view(db, user_id=fx.user.id, member_id=mid, now=NOW)
        gap_folios = {r['folio_id'] for r in hv.rows
                      if r['member_id'] in mids and r.get('severity') != 'info' and not str(r.get('check', '')).endswith('_unknown')}
        fmap = _fig_map(res)
        if 'count' in fmap:
            check('records', f'records.folio_health:{sname}', Decimal(len(gap_folios)), fmap['count'])

    # Account for every registered skill
    for key in sorted(skills_by_key):
        if key in NO_PAGE_SKILLS:
            print(f'{key}: no page')
        elif key in NON_NUMERIC_SKILLS:
            print(f'{key}: no numeric figure (text/date only)')
        elif key not in seen_skills:
            not_run.append(f'{key}: not covered by agreement checks')
            print(f'{key}: not run')
        elif key not in compared:
            not_run.append(f'{key}: called, but no figure was ever compared')
            print(f'{key}: not run')

    total_figures = sum(v[1] for v in pack_stats.values())
    total_diff = sum(v[2] for v in pack_stats.values())
    for pack in sorted(pack_stats):
        sk_count, fig_count, diff_count = pack_stats[pack]
        print(f'{pack}: {sk_count} skills, {fig_count} figures, {diff_count} different')
    print(f'agreement: {total_figures} figures, {total_diff} different, {len(NO_PAGE_SKILLS)} without a page, {len(not_run)} not run')

    if mismatches or not_run:
        lines = mismatches[:10] + not_run[:10]
        pytest.fail('\n'.join(lines))
