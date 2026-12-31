"""Regression cases for the decided A4 correction round. All data is invented."""
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.models.enums import Relationship, TransactionType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.skills.base import Figure, SkillResult
from test_portfolio import family, sample_family, run, values


@pytest.fixture
def ready_family(sample_family):
    """A small, populated reference library and a family ledger, never a website."""
    import importlib.util
    from pathlib import Path
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from app.models.enums import DisclosureBatchStatus, AssetType, BenchmarkReturnType, PlanType
    from app.models.reference import (NavHistory, DisclosureBatch, SchemeHolding, SchemeTer, SchemeAaum,
                                     SchemeFacts, SchemeFundManager, BenchmarkIndexHistory, StockMaster)
    from app.models.tax import MemberTaxProfile
    from datetime import timedelta
    ctx = sample_family
    db = ctx.db
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('a4_tax_seed', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection()))
    seed.upgrade()
    first = db.query(Scheme).first()
    first.sebi_category, first.amfi_code = 'Equity Scheme - Flexi Cap Fund', 999001
    second = Scheme(name='Invented Second Fund', amc_name='Invented AMC', sebi_category=first.sebi_category, amfi_code=999002)
    db.add(second)
    db.flush()
    original = db.query(Transaction).first()
    folio = Folio(household_member_id=ctx.member_ids[0], scheme_id=second.id,
        folio_number='SYN-SECOND', last_seen_as_of=ctx.today, plan_type=PlanType.DIRECT)
    db.add(folio)
    db.flush()
    db.add(Transaction(folio_id=folio.id, import_id=original.import_id, type=TransactionType.PURCHASE,
        date=date(2026, 12, 27), amount=Decimal('100'), units=Decimal('10'), nav=Decimal('10')))
    for fund in (first, second):
        for n in range(1100):
            on = ctx.today - timedelta(days=n + 3)
            db.add(NavHistory(scheme_id=fund.id, date=on, nav=Decimal('10') + Decimal(n % 17) / 100))
        if fund == second:
            for day, price in ((27, '10'), (28, '11'), (29, '12')):
                db.add(NavHistory(scheme_id=fund.id, date=date(2026, 12, day), nav=Decimal(price)))
        db.add_all([SchemeTer(scheme_id=fund.id, reference_period=date(2026, 11, 30), ter_value=Decimal('1.2')),
            SchemeAaum(scheme_id=fund.id, reference_period=date(2026, 9, 30), aaum_value=Decimal('100')),
            SchemeFacts(scheme_id=fund.id, launch_date=date(2020, 1, 1), extraction_status='extracted',
                        as_of=date(2026, 11, 30), exit_load=[{'days_max': None, 'pct': '0'}]),
            SchemeFundManager(scheme_id=fund.id, manager_name='Invented Manager', reference_period=date(2026, 11, 30),
                managing_since=date(2026, 11, 15), match_method='EXACT')])
        for month in (10, 11):
            batch = DisclosureBatch(scheme_id=fund.id, as_of_date=date(2026, month, 30),
                amc_name=fund.amc_name, status=DisclosureBatchStatus.WRITTEN)
            db.add(batch)
            db.flush()
            for isin, name, weight in [('SYNTHCOMMON1', 'Invented Bank Limited', '80'),
                ('SYNTHOLD0001' if month == 10 else 'SYNTHNEW0001',
                 'Invented Old Company' if month == 10 else 'Invented New Company', '20')]:
                db.add(SchemeHolding(batch_id=batch.id, isin=isin, instrument_name=name,
                    sector_raw='Raw sector', asset_type=AssetType.EQUITY_DOMESTIC,
                    market_value=Decimal('100'), pct_to_nav=Decimal(weight)))
    db.add(StockMaster(isin='SYNTHCOMMON1', name='Invented Bank Limited', sector='Banking',
                       as_of_date=ctx.today, source='synthetic'))
    for on in (date(2025, 12, 29), date(2026, 12, 29)):
        db.add(BenchmarkIndexHistory(index_name='nifty_500', date=on, return_type=BenchmarkReturnType.TRI,
                                     value=Decimal('100' if on.year == 2025 else '110')))
    for mid in ctx.member_ids:
        db.add(MemberTaxProfile(member_id=mid, regime='new', slab_rate=Decimal('.3'), income_band='up_to_50l', residency='resident'))
    db.add_all([Transaction(folio_id=original.folio_id, import_id=original.import_id, type=TransactionType.PURCHASE,
        date=date(2026, 1, 10), amount=Decimal('20'), units=Decimal('2'), nav=Decimal('10')),
        Transaction(folio_id=original.folio_id, import_id=original.import_id, type=TransactionType.REDEMPTION,
        date=date(2026, 12, 28), amount=Decimal('15'), units=Decimal('-1'), nav=Decimal('15')),
        Transaction(folio_id=original.folio_id, import_id=original.import_id, type=TransactionType.DIVIDEND_PAYOUT,
        date=date(2026, 11, 1), amount=Decimal('5'), units=Decimal('0'), nav=Decimal('0'))])
    db.flush()
    add_sip(ctx, stamp='0.25')
    return ctx, first, second


READY_KEYS = [
    'portfolio.total_value', 'portfolio.change_explained', 'portfolio.returns',
    'portfolio.allocation', 'portfolio.holdings', 'portfolio.movers', 'portfolio.benchmark_gap',
    'fund.facts', 'fund.returns', 'fund.risk', 'fund.holds', 'fund.manager', 'fund.costs', 'fund.changes',
    'sips.list', 'sips.missed', 'sips.history', 'sips.find_transaction', 'sips.payouts',
    'overlap.two_funds', 'overlap.all_funds', 'overlap.sector', 'overlap.stock',
    'costs.expense', 'costs.exit_load_today', 'tax.gains_this_year', 'tax.allowance_left',
    'tax.lots', 'tax.turning_long_term', 'tax.sale_what_if', 'tax.report',
]


@pytest.mark.parametrize('key', READY_KEYS)
def test_ready_results_agree_with_page_and_have_their_own_sentence(ready_family, key):
    import asyncio
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    from app.services.mira.verify import verify
    from app.services.mira.templates import say
    from app.services.mira.skills.base import MemberIn, scope_for
    from app.services.mira.skills.shared import stored_holdings, stored_analytics, stored_disclosure
    from app.services.mira.registry import all_skills
    from app.services.fund_page.schemas import Unavailable
    from app.services.fund_page.scope import resolve_scope
    ctx, fund, second = ready_family
    entry = next(s for s in all_skills() if s.key == key)
    args = {}
    for name, value in [('fund', fund.id), ('fund_b', second.id), ('amount', '20')]:
        if name in entry.inputs.model_fields:
            args[name] = value
    if key.startswith('tax.') or key == 'costs.exit_load_today':
        args['member_id'] = ctx.member_ids[0]
    if key in ('overlap.all_funds', 'overlap.sector', 'overlap.stock', 'costs.expense', 'sips.list', 'sips.missed', 'sips.payouts'):
        args.pop('fund', None)
    result = run(ctx, key, **args)
    assert result.figures or result.rows, (key, result.missing)
    figures = {f.key: f.value for f in (*[f for rows in result.rows.values() for row in rows for f in row.values()], *result.figures)}
    scope = scope_for(ctx, MemberIn(member_id=args.get('member_id')))
    if key == 'portfolio.total_value':
        from app.services.home.context import valued_amounts_by_scheme
        assert figures['total'] == sum(valued_amounts_by_scheme(stored_holdings(ctx, scope)).values())
    elif key == 'portfolio.change_explained':
        from app.services.home.context import load_home_inputs
        from app.services.home.wealth import build_wealth_series
        from datetime import timedelta
        page = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=ctx.today - timedelta(days=400), view='fund'))
        assert figures['total_change'] == (lambda wealth: wealth.end_value - wealth.start_value)(
            build_wealth_series(ctx.db, scope, page, today=ctx.today, period='1D'))
    elif key == 'portfolio.returns':
        from app.services.dashboard.xirr import calculate_dashboard_xirr
        page = calculate_dashboard_xirr(ctx.db, list(scope.member_ids), stored_holdings(ctx, scope))
        assert figures['lifetime_xirr'] == Decimal(page.lifetime_xirr) * 100
    elif key == 'portfolio.allocation':
        from app.services.home.allocation import load_allocation
        page = asyncio.run(load_allocation(ctx.db, ctx.user.id, scope=scope.scope, household_member_ids=scope.member_ids,
            members=[(mid, ctx.db.get(HouseholdMember, mid).name) for mid in scope.member_ids], on=ctx.today))
        assert figures['allocation_total'] == page.total_value
    elif key == 'portfolio.holdings':
        page = stored_holdings(ctx, scope)
        assert sum(row['value'].value for row in result.rows['holdings']) == sum(Decimal(row.current_value) for row in page)
    elif key in ('portfolio.movers', 'portfolio.benchmark_gap'):
        from app.services.home.context import load_home_inputs
        from app.services.home.wealth import build_wealth_series
        from app.models.enums import BenchmarkIndex
        from datetime import timedelta
        page = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=ctx.today - timedelta(days=400), view='fund'))
        if key.endswith('movers'):
            assert result.rows['funds'][0]['change'].value == max(page.movers.funds, key=lambda row: abs(row.change)).change
        else:
            wealth = build_wealth_series(ctx.db, scope, page, today=ctx.today, period='1Y', benchmark=BenchmarkIndex.NIFTY_500)
            assert figures['gap'] == wealth.change_pct - wealth.benchmark.pct
    elif key.startswith('fund.'):
        from app.services.fund_page.returns import inception_returns
        from app.services.fund_page.risk import compute_risk
        from app.services.fund_page.composition import build_composition
        from app.services.fund_page.manager import build_manager
        from app.services.analytics.ter import _weighted_ter_for_holdings
        from app.services.explore.overview import overview
        if key.endswith('facts'):
            page = overview(ctx.db, ctx.user.id, fund.id, now=datetime.combine(ctx.today, datetime.min.time(), timezone.utc))
            assert figures['size'] == page.facts.size * Decimal('100000') == Decimal('10000000')
        elif key.endswith('returns'):
            assert figures['return_pct'] == Decimal(inception_returns(ctx.db, fund, ctx.today).rows['fund']['1Y'])
        elif key.endswith('risk'):
            assert figures['fall'] == Decimal(compute_risk(ctx.db, fund, ctx.today).max_drawdown.value)
        elif key.endswith('holds'):
            assert figures['stock_count'] == Decimal(build_composition(ctx.db, fund, ctx.today).stock_count)
        elif key.endswith('manager'):
            assert result.rows['managers'][0]['name'].value == build_manager(ctx.db, fund, ctx.today).managers[0].name
        elif key.endswith('costs'):
            page = asyncio.run(_weighted_ter_for_holdings(ctx.db, [row for row in stored_holdings(ctx, scope) if row.scheme_id == str(fund.id)]))
            assert figures['annual_cost'] == Decimal(page.cost_1y)
        else:
            from app.services.explore.holdings_changes import holdings_changes
            page = holdings_changes(ctx.db, fund.id)
            assert figures['change_count'] == sum(row.kind in ('new', 'exited') for row in page.rows) + 1
            assert figures['since'] == date(2026, 10, 30)
    elif key.startswith('sips.'):
        from app.services.dashboard.sip import compute_active_sips, _references, statement_date, sip_streams, _folio_transactions_by_id
        from app.services.lot_rules import paid_amount
        from app.services.dashboard.cash_flow import compute_cash_flow
        if key.endswith('list'):
            assert figures['sip_count'] == sum(row.series_count for row in compute_active_sips(ctx.db, list(scope.member_ids), today=ctx.today))
        elif key.endswith('missed'):
            assert figures['missed_count'] == sum(row.missed * row.series_count for row in compute_active_sips(ctx.db, list(scope.member_ids), include_stopped=True, today=ctx.today))
        elif key.endswith('history'):
            folios = ctx.db.query(Folio).filter(Folio.household_member_id.in_(scope.member_ids), Folio.scheme_id == fund.id).all()
            by_folio, references = _folio_transactions_by_id(ctx.db, folios), _references(ctx.db, folios)
            paid = [t for folio in folios for t in by_folio[folio.id] if t.type == TransactionType.PURCHASE_SIP]
            assert figures['sip_invested'] == sum(paid_amount(t) for t in paid)
            assert figures['installments'] == sum(len(stream.paid) for folio in folios
                for stream in sip_streams(by_folio[folio.id], statement_date(folio, references, ctx.today)))
        elif key.endswith('find_transaction'):
            txns = ctx.db.query(Transaction).join(Folio).filter(Folio.household_member_id.in_(scope.member_ids), Folio.scheme_id == fund.id).all()
            assert figures['transaction_count'] == sum(paid_amount(t) == Decimal('20') for t in txns)
        else:
            assert figures['payout_total'] == sum(Decimal(row.amount) for row in compute_cash_flow(ctx.db, list(scope.member_ids)) if row.type == TransactionType.DIVIDEND_PAYOUT)
    elif key.startswith('overlap.'):
        from app.services.fund_page.overlap import build_fund_comparison
        from app.services.analytics.overlap import compute_overlap
        from app.services.analytics.lookthrough import build_lookthrough_table
        if key.endswith('two_funds'):
            from app.services.mira.skills.fund import fund_scope
            page = asyncio.run(build_fund_comparison(ctx.db, fund, second, fund_scope(ctx, scope), ctx.today))
            assert figures['overlap_share'] == Decimal(page.overlap_pct)
        elif key.endswith('all_funds'):
            async def page_reply():
                async with stored_analytics(ctx.db, scope.member_ids):
                    return await compute_overlap(ctx.db, list(scope.member_ids))
            assert figures['overlap_share'] == asyncio.run(page_reply()).pairs_above_low[0].overlap_pct
        else:
            table = build_lookthrough_table(asyncio.run(stored_disclosure(ctx.db, scope.member_ids)))
            amount = 'stock_amount' if key.endswith('stock') else 'sector_amount'
            assert sum(row['amount'].value for row in next(iter(result.rows.values()))) == sum(row.exposure_value for row in table.rows)
    elif key.startswith('costs.'):
        if key.endswith('expense'):
            from app.services.analytics.ter import _weighted_ter_for_holdings
            assert figures['annual_cost'] == Decimal(asyncio.run(_weighted_ter_for_holdings(ctx.db, stored_holdings(ctx, scope))).cost_1y)
        else:
            from app.services.tax.whatif_lots import select_lots, SellInput
            page = select_lots(ctx.db, member_id=scope.member_id, sell=SellInput(fund.id, None, 'amount', Decimal('20')), sale_date=ctx.today)
            assert figures['exit_load'] == sum(lot.load for lot in page.lots)
    else:
        from app.services.tax.report import tax_report
        from app.services.tax.lots import build_lots, lots_turning_long_term, exemption_used_this_year
        from app.services.tax.rules import rule_for
        from app.services.tax.classes import TaxClass
        if key.endswith('gains_this_year') or key.endswith('report'):
            page = tax_report(ctx.db, member_ids=scope.member_ids, tax_year='2026-27', today=ctx.today)
            assert figures['estimated_tax'] == page.estimated_tax
        elif key.endswith('allowance_left'):
            limit = rule_for(ctx.db, TaxClass.EQUITY_ORIENTED, ctx.today).ltcg_exemption
            assert figures['allowance_left'] == limit - exemption_used_this_year(ctx.db, scope.member_id, ctx.today)
        elif key.endswith('lots'):
            assert figures['lot_count'] == len(build_lots(ctx.db, member_id=scope.member_id, scheme_id=fund.id, as_of=ctx.today))
        elif key.endswith('turning_long_term'):
            assert figures['lot_count'] == len(lots_turning_long_term(build_lots(ctx.db, member_id=scope.member_id, scheme_id=fund.id, as_of=ctx.today), ctx.today, 30))
        else:
            from app.services.tax.whatif import run_whatif
            from app.services.tax.whatif_schemas import WhatIfRequest, SellIn
            page = run_whatif(ctx.db, WhatIfRequest(member_id=scope.member_id, sale_date=ctx.today,
                sells=[SellIn(scheme_id=fund.id, by='amount', value=Decimal('20'))]))
            assert figures['tax'] == Decimal(page.costs.tax_total)
            assert figures['receive'] == Decimal(page.costs.sale_value) - Decimal(page.costs.exit_load) - Decimal(page.costs.stt) - Decimal(page.costs.tax_total)
    for language in ('en', 'hi'):
        localized = run(replace(ctx, language=language), key, **args)
        blocks = compose(SimpleNamespace(), Understood('pattern', key, Slots(), language=language), [localized])
        assert any(block.type == 'sentence' for block in blocks), key
        assert not any(block.plain == say('talk.fallback', language) for block in blocks)
        assert not verify(blocks, [localized])


def test_ready_agreement_walks_every_unblocked_a4_registry_entry():
    from app.services.mira.registry import all_skills
    packs = {'portfolio', 'fund', 'sips', 'overlap', 'costs', 'tax'}
    assert {s.key for s in all_skills() if s.pack in packs} - {'portfolio.money_in_out', 'costs.regular_vs_direct', 'circle.points',
        'portfolio.second_you'} == set(READY_KEYS)


def test_money_in_out_matches_page_when_payment_is_reversed(sample_family):
    import asyncio
    from app.services.analytics.investment_withdrawal import compute_investment_withdrawal
    ctx = sample_family
    folio = add_sip(ctx, months=(11,))
    original = ctx.db.query(Transaction).filter_by(folio_id=folio.id).first()
    ctx.db.add(Transaction(folio_id=folio.id, import_id=original.import_id, type=TransactionType.REVERSAL,
        date=date(2026, 11, 6), amount=Decimal('50'), units=Decimal('-5'), nav=Decimal('10')))
    ctx.db.flush()
    page = asyncio.run(compute_investment_withdrawal(ctx.db, ctx.member_ids))
    result = run(ctx, 'portfolio.money_in_out')
    assert values(result)['put_in'] == Decimal(page.total_invested)
    assert values(result)['taken_out'] == Decimal(page.total_withdrawn)


def add_sip(ctx, *, stamp='0', months=(10, 11), amount='50'):
    original = ctx.db.query(Transaction).first()
    for month in months:
        ctx.db.add(Transaction(folio_id=original.folio_id, import_id=original.import_id,
            type=TransactionType.PURCHASE_SIP, date=date(2026, month, 5),
            amount=Decimal(amount), stamp_duty=Decimal(stamp), units=Decimal('5'), nav=Decimal('10')))
    ctx.db.flush()
    return ctx.db.get(Folio, original.folio_id)


def test_implicit_all_child_scope_is_refused(sample_family):
    ctx = sample_family
    for mid in ctx.member_ids:
        ctx.db.get(HouseholdMember, mid).relationship = Relationship.CHILD
    ctx.db.flush()
    with pytest.raises(MiraError) as caught:
        run(ctx, 'portfolio.holdings')
    assert caught.value.reason == 'guard.child'


@pytest.mark.parametrize('key', ['portfolio.total_value', 'portfolio.change_explained', 'portfolio.returns'])
def test_original_portfolio_skills_also_exclude_children(sample_family, key):
    ctx = sample_family
    child = ctx.db.get(HouseholdMember, ctx.member_ids[1])
    child.relationship = Relationship.CHILD
    ctx.db.flush()
    result = run(ctx, key)
    assert result.figures
    assert {f.owner for f in result.figures} == {'Invented Member 0'}
    with pytest.raises(MiraError) as caught:
        run(ctx, key, member_id=child.id)
    assert caught.value.reason == 'guard.child'


def test_no_turning_lots_uses_its_own_missing_sentence(ready_family):
    from app.services.mira.templates.tax import TEXTS
    from app.services.mira.money_text import day
    from datetime import timedelta
    ctx, _, _ = ready_family
    result = run(ctx, 'tax.turning_long_term', days=1)
    assert not result.figures
    assert TEXTS['tax.turning_long_term.none']['en'][0].format(date=day(ctx.today + timedelta(days=1), 'en')) in result.missing


def test_holdings_are_one_sorted_row_per_family_fund(sample_family):
    result = run(sample_family, 'portfolio.holdings')
    assert len(result.rows['holdings']) == 1
    assert result.rows['holdings'][0]['value'].value == Decimal('240')
    assert values(result)['fund_count'] == Decimal('1')
    assert not any(f.key == 'holding_value' for f in result.figures)


def test_movers_have_one_family_row_and_since(sample_family):
    result = run(sample_family, 'portfolio.movers')
    assert len(result.rows['funds']) == 1
    assert result.rows['funds'][0]['change'].value == Decimal('20')
    assert values(result)['since'] == date(2026, 12, 28)
    assert not any(f.key == 'mover_change' for f in result.figures)


def test_change_sentence_keeps_the_absolute_drop_in_the_result(sample_family):
    from app.models.reference import NavHistory
    from app.services.mira.compose import result_sentences
    sample_family.db.get(NavHistory, (sample_family.db.query(Scheme).first().id, sample_family.today)).nav = Decimal('9')
    sample_family.db.flush()
    result = run(sample_family, 'portfolio.change_explained')
    assert values(result)['total_change'] == Decimal('-40')
    assert values(result)['change_magnitude'] == Decimal('40')
    assert '−₹' not in result_sentences(result, 'en')[0]


def test_no_sips_does_not_claim_all_arrived(sample_family):
    result = run(sample_family, 'sips.missed', period='2026-12')
    assert any('no running SIP' in text for text in result.missing)


def test_partial_month_does_not_claim_all_arrived(sample_family):
    folio = add_sip(sample_family, months=(11, 12))
    folio.last_seen_as_of = date(2026, 12, 20)
    sample_family.db.flush()
    result = run(sample_family, 'sips.missed', period='2026-12')
    assert any('can’t say yet' in text for text in result.missing)
    assert not any('Every SIP' in text for text in result.missing)


def test_stopped_stream_misses_are_counted_without_period(sample_family):
    add_sip(sample_family, months=(1, 2, 3))
    result = run(sample_family, 'sips.missed')
    assert values(result)['missed_count'] == Decimal('9')


@pytest.mark.parametrize('key,figure_key', [('history', 'sip_invested'), ('find_transaction', 'transaction_count')])
def test_paid_amount_is_used_for_history_and_search(sample_family, key, figure_key):
    add_sip(sample_family, amount='4999.75', stamp='0.25')
    result = run(sample_family, 'sips.' + key, **({'amount': '5000'} if key == 'find_transaction' else {}))
    assert values(result)[figure_key] == Decimal('10000' if key == 'history' else '2')
    assert all(row['amount'].value == Decimal('5000') for row in next(iter(result.rows.values())))
    if key == 'find_transaction':
        assert all(row['type'].value != 'purchase_sip' for row in result.rows['transactions'])


def test_payout_without_period_includes_older_months(sample_family):
    original = sample_family.db.query(Transaction).first()
    sample_family.db.add(Transaction(folio_id=original.folio_id, import_id=original.import_id,
        type=TransactionType.DIVIDEND_PAYOUT, date=date(2026, 11, 1), amount=Decimal('17.25'),
        units=Decimal('0'), nav=Decimal('0')))
    sample_family.db.flush()
    assert values(run(sample_family, 'sips.payouts'))['payout_total'] == Decimal('17.25')


@pytest.mark.parametrize('period', ['2026-11', '2025-25'])
@pytest.mark.parametrize('key', ['gains_this_year', 'allowance_left', 'lots', 'turning_long_term', 'report', 'sale_what_if'])
def test_invalid_tax_year_is_not_found(sample_family, period, key):
    with pytest.raises(MiraError, match='not_found'):
        run(sample_family, 'tax.' + key, period=period,
            member_id=sample_family.member_ids[0], fund=sample_family.db.query(Scheme).first().id, amount='20')


def test_tax_lot_rows_include_fund_name(sample_family):
    result = run(sample_family, 'tax.lots')
    assert all(row['name'].value == 'Invented Trial Fund' for row in result.rows['lots'])


def test_sale_receive_excludes_purchase_stamp_duty(sample_family, monkeypatch):
    import app.services.mira.skills.tax as pack
    page = SimpleNamespace(costs=SimpleNamespace(sale_value='100', exit_load='1', stt='0.1',
        tax_total='2', stamp_duty='0.05', reinvestable='96.85'), withheld=None, blocked=[],
        needs_input=[], unavailable_funds=[], warnings=[], surcharge_notice=None,
        settings_used=SimpleNamespace(rates_as_on=sample_family.today))
    monkeypatch.setattr(pack, 'run_whatif', lambda *a: page)
    result = run(sample_family, 'tax.sale_what_if', member_id=sample_family.member_ids[0],
        fund=sample_family.db.query(Scheme).first().id, amount='100')
    assert values(result)['receive'] == Decimal('96.9')


def test_sale_withheld_keeps_page_reason(sample_family, monkeypatch):
    import app.services.mira.skills.tax as pack
    page = SimpleNamespace(costs=None, withheld=SimpleNamespace(reason='slab_missing', text='Set the tax slab first.'),
        blocked=[], needs_input=[], unavailable_funds=[], warnings=[], surcharge_notice=None)
    monkeypatch.setattr(pack, 'run_whatif', lambda *a: page)
    result = run(sample_family, 'tax.sale_what_if', member_id=sample_family.member_ids[0],
        fund=sample_family.db.query(Scheme).first().id, amount='100')
    assert not result.figures
    assert 'Set the tax slab first.' in result.missing


def test_fund_facts_uses_reference_identity_without_committing(sample_family, monkeypatch):
    def forbidden():
        pytest.fail('A skill committed data')
    monkeypatch.setattr(sample_family.db, 'commit', forbidden)
    result = run(sample_family, 'fund.facts', fund=sample_family.db.query(Scheme).first().id)
    assert values(result)['fund'] == 'Invented Trial Fund'
    assert values(result)['category'] == 'Equity'


def test_fund_cost_for_unheld_fund_uses_stored_ter(sample_family):
    from app.models.reference import SchemeTer
    ctx = sample_family
    fund = Scheme(name='Invented Unheld Fund', amc_name='Invented AMC', sebi_category='Equity')
    ctx.db.add(fund)
    ctx.db.flush()
    ctx.db.add(SchemeTer(scheme_id=fund.id, reference_period=date(2026, 11, 30), ter_value=Decimal('0.8')))
    ctx.db.flush()
    result = run(ctx, 'fund.costs', fund=fund.id)
    assert values(result)['expense'] == Decimal('0.8')
    assert 'annual_cost' not in values(result)


def test_fund_risk_is_plain_and_debt_holds_uses_bonds(sample_family, monkeypatch):
    import app.services.mira.skills.fund as pack
    from app.services.mira.compose import result_sentences
    fund = sample_family.db.query(Scheme).first()
    page = SimpleNamespace(kind='debt', holdings_as_of=sample_family.today, stock_count=0, top10=[],
        bond_top10=[SimpleNamespace(instrument_name='Invented Bond', percentage=Decimal('40'))])
    monkeypatch.setattr(pack, 'build_composition', lambda *a: page)
    result = run(sample_family, 'fund.holds', fund=fund.id)
    assert result.rows['holdings'][0]['name'].value == 'Invented Bond'
    assert 'mostly bonds' in result_sentences(result, 'en')[0]
    assert not any(f.key == 'stock_count' and f.value == 0 for f in result.figures)


@pytest.mark.parametrize('key', ['costs', 'manager', 'holds', 'changes'])
def test_missing_reference_data_does_not_blame_the_fund_house(sample_family, key):
    result = run(sample_family, 'fund.' + key, fund=sample_family.db.query(Scheme).first().id)
    assert result.missing
    assert not any('has not published' in text for text in result.missing)


def test_short_history_period_is_written_in_words(sample_family):
    fund = sample_family.db.query(Scheme).first()
    fund.amfi_code = 999001
    sample_family.db.flush()
    result = run(sample_family, 'fund.returns', fund=fund.id, period='3Y')
    assert any('3 years' in text for text in result.missing)


def test_fund_changes_uses_last_two_files(sample_family, monkeypatch):
    import app.services.explore.holdings_changes as page
    from app.services.explore.holdings_changes import Unavailable
    monkeypatch.setattr(page, 'holdings_changes', lambda *a, **kw: SimpleNamespace(
        comparison=SimpleNamespace(previous_month=date(2026, 10, 1)), disclosure_as_of=date(2026, 11, 30),
        rows=[SimpleNamespace(kind='new', name='Invented New Company'),
              SimpleNamespace(kind='exited', name='Invented Old Company'),
              SimpleNamespace(kind='unchanged', name='Invented Same Company')]))
    result = run(sample_family, 'fund.changes', fund=sample_family.db.query(Scheme).first().id)
    assert values(result)['change_count'] == Decimal('2')
    assert len(result.rows['changes']) == 2
    assert values(result)['since'] == date(2026, 10, 1)


def test_largest_overlap_uses_full_pairs_not_matrix(sample_family, monkeypatch):
    import app.services.mira.skills.overlap as pack
    def pair(a, b, share):
        return SimpleNamespace(fund_a=SimpleNamespace(scheme_name=a), fund_b=SimpleNamespace(scheme_name=b), overlap_pct=Decimal(share))
    async def page(*a):
        return SimpleNamespace(hide_headlines=False, matrix=[pair('Invented A', 'Invented B', '20')],
            pairs_above_low=[pair('Invented Z', 'Invented Y', '80'), pair('Invented A', 'Invented B', '20')],
            coverage=SimpleNamespace(covered_value_pct=Decimal('100')), holdings_as_of=sample_family.today)
    monkeypatch.setattr(pack, 'compute_overlap', page)
    result = run(sample_family, 'overlap.all_funds')
    assert values(result)['overlap_share'] == Decimal('80')


@pytest.mark.parametrize('reason', ['not_held', 'no_file'])
def test_pair_overlap_names_the_actual_missing_second_fund(ready_family, reason):
    from sqlalchemy import delete, select
    from app.models.reference import DisclosureBatch, SchemeHolding
    ctx, first, second = ready_family
    if reason == 'not_held':
        second = Scheme(name='Invented Absent Fund', amc_name='Invented AMC', sebi_category=first.sebi_category)
        ctx.db.add(second)
        ctx.db.flush()
    else:
        ids = select(DisclosureBatch.id).where(DisclosureBatch.scheme_id == second.id)
        ctx.db.execute(delete(SchemeHolding).where(SchemeHolding.batch_id.in_(ids)))
        ctx.db.execute(delete(DisclosureBatch).where(DisclosureBatch.scheme_id == second.id))
        ctx.db.flush()
    result = run(ctx, 'overlap.two_funds', fund=first.id, fund_b=second.id)
    assert not result.figures
    assert any(second.name in text for text in result.missing)
    assert all(first.name not in text for text in result.missing)


@pytest.mark.parametrize('key', ['all_funds', 'stock', 'sector'])
def test_no_holdings_files_do_not_become_zero_overlap(sample_family, key):
    result = run(sample_family, 'overlap.' + key)
    assert not result.figures
    assert any('no holdings file' in text for text in result.missing)
    assert not any('0.0%' in text for text in result.missing)


def test_stock_clear_part_matches_both_companies(sample_family, monkeypatch):
    import app.services.mira.skills.overlap as pack
    from app.models.enums import AssetType
    async def page(*a):
        return SimpleNamespace(hide_headlines=False, coverage=SimpleNamespace(covered_value_pct=Decimal('100')),
            holdings_as_of=sample_family.today, rows=[SimpleNamespace(instrument_name=name, isin=None,
                asset_type=AssetType.EQUITY_DOMESTIC, exposure_value=Decimal('20'), exposure_pct=Decimal('10'),
                contributing_funds=[1], sector_raw=None) for name in ['Invented Bank Limited', 'Invented Bank Services Ltd']])
    monkeypatch.setattr(pack, 'get_lookthrough_table', page)
    result = run(sample_family, 'overlap.stock', stock='Invented Bank')
    assert len(result.rows['stocks']) == 2


@pytest.mark.parametrize('key', ['allocation', 'benchmark_gap'])
def test_filtered_family_allocation_does_not_read_combined(sample_family, monkeypatch, key):
    import app.services.mira.skills.portfolio as pack
    ctx = sample_family
    third = HouseholdMember(user_id=ctx.user.id, name='Invented Child', relationship=Relationship.CHILD,
                            created_at=datetime.now(timezone.utc))
    ctx.db.add(third)
    ctx.db.flush()
    scoped = replace(ctx, member_ids=ctx.member_ids + [third.id])
    actual = pack.load_allocation
    async def adults(db, user_id, **kw):
        assert kw['scope'] == 'member', 'Combined sections include the child'
        return await actual(db, user_id, **kw)
    monkeypatch.setattr(pack, 'load_allocation', adults)
    def forbidden(*a, **kw):
        pytest.fail('Combined cap mix includes the child')
    monkeypatch.setattr(pack, 'load_cap_mix', forbidden)
    result = run(scoped, 'portfolio.' + key)
    if key == 'allocation':
        assert values(result)['allocation_total'] == Decimal('240')
    else:
        assert result.missing


@pytest.mark.parametrize('case', ['locked', 'too_much', 'pick_person'])
def test_exit_load_reports_the_actual_reason(sample_family, monkeypatch, case):
    import app.services.mira.skills.costs as pack
    from app.services.tax.whatif_lots import WhatIfInputError
    from app.services.tax.whatif_exit_load import ExitLoadRule
    monkeypatch.setattr(pack, 'exit_load_for', lambda *a: ExitLoadRule(Decimal('1'), 365))
    def select(*a, **kw):
        raise WhatIfInputError('sale_over_holding', usable_value=Decimal('0'))
    monkeypatch.setattr(pack, 'select_lots', select)
    kwargs = {} if case == 'pick_person' else {'member_id': sample_family.member_ids[0]}
    result = run(sample_family, 'costs.exit_load_today', fund=sample_family.db.query(Scheme).first().id,
                 amount='2000' if case == 'too_much' else '20', **kwargs)
    assert not result.figures
    expected = {'locked': 'locked', 'too_much': 'more than', 'pick_person': 'Whose units'}[case]
    assert any(expected in text for text in result.missing)


@pytest.mark.parametrize('key', ['fund.facts', 'fund.returns', 'fund.risk', 'fund.holds', 'fund.manager',
    'fund.costs', 'fund.changes', 'portfolio.allocation', 'portfolio.holdings', 'portfolio.movers',
    'portfolio.money_in_out', 'portfolio.benchmark_gap', 'sips.list', 'sips.missed', 'sips.history',
    'sips.find_transaction', 'sips.payouts', 'overlap.two_funds', 'overlap.all_funds',
    'overlap.stock', 'overlap.sector', 'costs.expense', 'costs.exit_load_today', 'tax.gains_this_year',
    'tax.allowance_left', 'tax.lots', 'tax.turning_long_term', 'tax.sale_what_if', 'tax.report',
    'portfolio.total_value', 'portfolio.change_explained', 'portfolio.returns'])
def test_every_skill_never_commits_or_fetches_missing_prices(sample_family, monkeypatch, key):
    from app.models.reference import NavHistory
    from app.services.mira.registry import all_skills
    from sqlalchemy import delete
    ctx = sample_family
    ctx.db.query(Scheme).first().amfi_code = 999001
    ctx.db.execute(delete(NavHistory))
    ctx.db.flush()
    def forbidden():
        pytest.fail('A skill committed data')
    monkeypatch.setattr(ctx.db, 'commit', forbidden)
    entry = next(s for s in all_skills() if s.key == key)
    inputs = {'member_id': ctx.member_ids[0]}
    for name, value in [('fund', ctx.db.query(Scheme).first().id), ('fund_b', ctx.db.query(Scheme).first().id), ('amount', '20')]:
        if name in entry.inputs.model_fields:
            inputs[name] = value
    result = run(ctx, key, **inputs)
    assert result.formula == key


@pytest.mark.parametrize('key', ['gains_this_year', 'report'])
def test_tax_unknown_slab_is_not_zero_tax(sample_family, monkeypatch, key):
    import app.services.mira.skills.tax as pack
    page = SimpleNamespace(estimated_tax=Decimal('0'), tax_year='2026-27', realised_st=Decimal('50'),
        realised_lt=Decimal('0'), slab_missing_names=['Invented Member 0'], warnings=['history incomplete'],
        parts=[SimpleNamespace(estimate=SimpleNamespace(surcharge_notice='not counted'))],
        partial=True, not_included=[], nav_date=None)
    monkeypatch.setattr(pack, '_report', lambda *a: page)
    result = run(sample_family, 'tax.' + key)
    assert 'estimated_tax' not in values(result)
    assert any('slab' in text for text in result.missing)
    assert any('Older purchases' in text for text in result.missing)
    assert any('surcharge' in text for text in result.missing)


def test_missing_blocks_have_missing_heading():
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    from app.services.mira.templates import say
    result = SkillResult((), {}, ('Not enough history.',), 'fund.returns', {}, None)
    blocks = compose(SimpleNamespace(), Understood('pattern', result.formula, Slots()), [result])
    assert blocks[0].title == say('missing.title', 'en')


def test_known_skill_missing_slots_records_failure_without_fallback(monkeypatch):
    import app.services.mira.compose as module
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    from app.services.mira.templates import say
    recorded = []
    monkeypatch.setattr(module, 'record_degraded', lambda *args: recorded.append(args))
    result = SkillResult((Figure('return_pct', Decimal('5'), 'pct', 'Invented Family', None, None),), {}, (), 'fund.returns', {}, None)
    blocks = module.compose(SimpleNamespace(), Understood('pattern', result.formula, Slots()), [result])
    assert recorded
    assert any(block.type == 'missing' for block in blocks)
    assert not any(block.plain == say('talk.fallback', 'en') for block in blocks)


@pytest.mark.parametrize('language', ['en', 'hi'])
def test_rows_are_rendered_as_rows_without_loose_values(sample_family, language):
    from app.services.mira.compose import compose
    from app.services.mira.resolve import Slots
    from app.services.mira.understand import Understood
    from app.services.mira.verify import verify
    result = run(replace(sample_family, language=language), 'portfolio.holdings')
    blocks = compose(SimpleNamespace(), Understood('pattern', result.formula, Slots(), language=language), [result])
    assert any(block.type == 'rows' and len(block.rows) == 1 for block in blocks)
    assert not any(block.type == 'figure' and block.value == '₹240' for block in blocks)
    assert not verify(blocks, [result])


@pytest.mark.parametrize('language', ['en', 'hi'])
@pytest.mark.parametrize('key,fields', [
    ('portfolio.allocation', {'largest': 'Equity', 'share': Decimal('75')}),
    ('portfolio.holdings', {'fund_count': Decimal('2'), 'largest': 'Invented Fund'}),
    ('portfolio.movers', {'fund': 'Invented Fund', 'mover_change': Decimal('20'), 'since': date(2026, 12, 28)}),
    ('portfolio.money_in_out', {'put_in': Decimal('100'), 'taken_out': Decimal('10'), 'since': date(2026, 1, 1)}),
    ('portfolio.benchmark_gap', {'gap': Decimal('2'), 'benchmark': 'Nifty 500', 'period': 'the last year'}),
    ('fund.facts', {'fund': 'Invented Fund', 'category': 'Equity', 'house': 'Invented AMC'}),
    ('fund.returns', {'fund': 'Invented Fund', 'return_pct': Decimal('12'), 'period': '3 years'}),
    ('fund.risk', {'fund': 'Invented Fund', 'fall': Decimal('-10'), 'period': '3 years'}),
    ('fund.holds', {'fund': 'Invented Fund', 'stock_count': Decimal('5'), 'largest': 'Invented Company', 'share': Decimal('12')}),
    ('fund.manager', {'fund': 'Invented Fund', 'manager': 'Invented Manager'}),
    ('fund.costs', {'fund': 'Invented Fund', 'expense': Decimal('1.2')}),
    ('fund.changes', {'fund': 'Invented Fund', 'change_count': Decimal('2'), 'since': date(2026, 10, 31)}),
    ('sips.list', {'sip_count': Decimal('2'), 'sip_monthly': Decimal('5000')}),
    ('sips.missed', {'missed_count': Decimal('3')}),
    ('sips.history', {'installments': Decimal('3'), 'sip_invested': Decimal('15000')}),
    ('sips.find_transaction', {'transaction_count': Decimal('2')}),
    ('sips.payouts', {'payout_total': Decimal('50')}),
    ('overlap.two_funds', {'fund': 'Invented A', 'fund_b': 'Invented B', 'overlap_share': Decimal('30')}),
    ('overlap.all_funds', {'fund': 'Invented A', 'fund_b': 'Invented B', 'overlap_share': Decimal('30')}),
    ('overlap.sector', {'name': 'Invented Sector', 'sector_amount': Decimal('10'), 'sector_share': Decimal('5')}),
    ('overlap.stock', {'name': 'Invented Company', 'stock_amount': Decimal('10'), 'stock_share': Decimal('5'), 'fund_count': Decimal('2')}),
    ('costs.expense', {'annual_cost': Decimal('50'), 'expense': Decimal('1.2')}),
    ('costs.exit_load_today', {'fund': 'Invented Fund', 'sale_value': Decimal('100'), 'exit_load': Decimal('1')}),
    ('costs.regular_vs_direct', {'extra': Decimal('50')}),
    ('tax.gains_this_year', {'estimated_tax': Decimal('50'), 'year': '2026-27'}),
    ('tax.allowance_left', {'allowance_left': Decimal('75'), 'allowance_limit': Decimal('100'), 'year': '2026-27'}),
    ('tax.lots', {'lot_count': Decimal('2')}),
    ('tax.turning_long_term', {'lot_count': Decimal('2'), 'until': date(2027, 1, 28)}),
    ('tax.sale_what_if', {'sale_value': Decimal('100'), 'receive': Decimal('97'), 'tax': Decimal('2'), 'exit_load': Decimal('1')}),
    ('tax.report', {'year': '2026-27', 'realised_st': Decimal('50')}),
])
def test_each_a4_sentence_is_approved_and_verifiable(language, key, fields):
    from app.services.mira.compose import result_sentences
    from app.services.mira.schemas import SentenceBlock
    from app.services.mira.verify import verify
    units = {'since': 'date', 'until': 'date', 'share': 'pct', 'gap': 'pct', 'return_pct': 'pct',
        'fall': 'pct', 'expense': 'pct', 'overlap_share': 'pct', 'sector_share': 'pct', 'stock_share': 'pct'}
    figures = tuple(Figure(k, v, units.get(k, 'inr' if isinstance(v, Decimal) else 'text'), 'Invented Family', None, None)
                    for k, v in fields.items())
    result = SkillResult(figures, {}, (), key, {}, None)
    text = result_sentences(result, language)
    assert text, key
    assert not verify([SentenceBlock(type='sentence', text=t, plain=t.replace('**', '')) for t in text], [result])


def _plan_family(ctx, *, regular=True, regular_ter='1.50', direct_ter='0.50', direct_month=date(2026, 11, 1)):
    from app.models.enums import PlanType, SchemePlanType
    from app.models.reference import SchemeTer
    held = ctx.db.query(Scheme).first()
    held.amc_name, held.base_name = 'Invented AMC', 'Invented Trial Fund'
    held.plan_type = SchemePlanType.REGULAR if regular else SchemePlanType.DIRECT
    for folio in ctx.db.query(Folio).filter_by(scheme_id=held.id):
        folio.plan_type = PlanType.REGULAR if regular else PlanType.DIRECT
    direct = Scheme(name='Invented Trial Fund', base_name='Invented Trial Fund', amc_name='Invented AMC',
                    sebi_category=held.sebi_category, plan_type=SchemePlanType.DIRECT)
    ctx.db.add(direct)
    ctx.db.flush()
    ctx.db.add(SchemeTer(scheme_id=held.id, reference_period=date(2026, 11, 1), ter_value=Decimal(regular_ter)))
    if regular:
        ctx.db.add(SchemeTer(scheme_id=direct.id, reference_period=direct_month, ter_value=Decimal(direct_ter)))
    ctx.db.flush()


def test_regular_plans_cost_the_gap_to_their_direct_twin(sample_family):
    from app.services.mira.skills.shared import stored_holdings
    from app.services.mira.skills.base import MemberIn, scope_for
    ctx = sample_family
    _plan_family(ctx)
    held = sum(Decimal(row.current_value) for row in stored_holdings(ctx, scope_for(ctx, MemberIn(member_id=None))))
    result = run(ctx, 'costs.regular_vs_direct')
    assert values(result)['extra'] == (held / 100).quantize(Decimal('0.01'))


@pytest.mark.parametrize('kwargs', [{'direct_month': date(2026, 9, 1)}, {'direct_ter': '1.50'}])
def test_regular_plan_without_an_honest_gap_is_missing_not_zero(sample_family, kwargs):
    ctx = sample_family
    _plan_family(ctx, **kwargs)
    result = run(ctx, 'costs.regular_vs_direct')
    assert 'extra' not in values(result) and result.missing


def test_all_direct_plans_say_so(sample_family):
    from app.services.mira.compose import result_sentences
    _plan_family(sample_family, regular=False)
    result = run(sample_family, 'costs.regular_vs_direct')
    assert any('direct plans' in text for text in result_sentences(result, 'en'))


def test_no_missed_sip_is_said_plainly_and_not_as_no_sip(sample_family):
    ctx = sample_family
    add_sip(ctx, months=(10, 11, 12))
    texts = ' '.join(run(ctx, 'sips.missed').missing)
    assert 'missed so far' in texts and 'no running SIP' not in texts


def test_a_sold_out_folio_neither_blocks_nor_adds_misses(sample_family):
    ctx = sample_family
    add_sip(ctx, months=(10, 11, 12))
    held = ctx.db.query(Folio).first()
    scheme = Scheme(name='Invented Sold Fund', amc_name='Invented AMC', sebi_category='Other')
    ctx.db.add(scheme)
    ctx.db.flush()
    sold = Folio(household_member_id=held.household_member_id, scheme_id=scheme.id, folio_number='SOLD-1',
                 folio_key='SOLD1', plan_type=held.plan_type)
    ctx.db.add(sold)
    ctx.db.flush()
    source = ctx.db.query(Transaction).first().import_id
    for month in (1, 2, 3):
        ctx.db.add(Transaction(folio_id=sold.id, import_id=source, type=TransactionType.PURCHASE_SIP,
                               date=date(2024, month, 5), amount=Decimal('50'), units=Decimal('5'), nav=Decimal('10')))
    ctx.db.add(Transaction(folio_id=sold.id, import_id=source, type=TransactionType.REDEMPTION,
                           date=date(2024, 3, 31), amount=Decimal('150'), units=Decimal('15'), nav=Decimal('10')))
    ctx.db.flush()
    whole = run(ctx, 'sips.missed')
    assert 'missed_count' not in values(whole) and 'missed so far' in ' '.join(whole.missing)
