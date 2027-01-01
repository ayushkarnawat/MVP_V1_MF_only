"""Second correction round: synthetic holdings and stored prices, no network."""
from datetime import date, timedelta
from decimal import Decimal as D
from types import SimpleNamespace as NS

import pytest
from sqlalchemy import event, select

from app.models.enums import SchemePlanType, TransactionType as T
from app.models.mira import MiraBriefing, MiraWorldEvent
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from test_money_map import money_family, offline, TODAY
from test_detective_recipes import falling
from test_briefing import away, saved, NOW
from test_family_clash import opposite
from test_7b import buy_case


def added_sip(ctx, folios, n=1):
    folio, imported = folios[-1]
    offset = len(list(ctx.db.scalars(select(Transaction).where(Transaction.folio_id == folio.id))))
    ctx.db.add_all(Transaction(folio_id=folio.id, import_id=imported.id, type=T.PURCHASE_SIP,
        date=TODAY, amount=D('5000'), units=D('50'), nav=D('100'), occurrence=i+1+offset) for i in range(n))
    ctx.db.flush()


@pytest.mark.parametrize('kind', ['clash', 'pending', 'prices'])
@pytest.mark.parametrize('shown', [True, False])
def test_stale_keeps_told_history(away, kind, shown):
    ctx, _, folios, module = away
    if kind == 'pending':
        ctx.db.scalar(select(MiraWorldEvent)).starts_at = NOW-timedelta(hours=1)
    row = saved(away)
    if kind == 'clash':
        row.facts_json = {**row.facts_json, 'clash': {'members': [str(m) for m in ctx.member_ids]}, 'sale_id': 'synthetic-sale'}
    if shown:
        row.shown_at = NOW
    facts, text = dict(row.facts_json), row.text_encrypted
    added_sip(ctx, folios)
    module.make_briefing(ctx.db, ctx.user, NOW-timedelta(days=2), NOW)
    assert row.text_encrypted == text
    assert row.facts_json.get('stale') is True
    assert module.current(ctx.db, ctx.user, NOW) is None
    assert not module.clash_waits(ctx.db, ctx.user, facts)
    assert module._clash_seen(ctx.db, ctx.user, facts) == (shown and kind == 'clash')
    if shown:
        assert not module._can_save(ctx.db, ctx.user, facts)
        if kind != 'clash':
            assert module._last_shown(ctx.db, ctx.user).id == row.id
    elif kind == 'pending':
        assert module._can_save(ctx.db, ctx.user, facts)


def count_queries(db, call):
    statements = []
    def capture(conn, cursor, sql, *args):
        statements.append(sql)
    event.listen(db.bind, 'before_cursor_execute', capture)
    try:
        call()
    finally:
        event.remove(db.bind, 'before_cursor_execute', capture)
    return statements


def test_current_aggregate_queries_do_not_grow(away):
    from sqlalchemy import delete
    from app.models.mira import MiraPreference
    ctx, _, folios, module = away
    row = saved(away)
    ctx.db.get(MiraPreference, ctx.user.id).last_seen_at = NOW
    counts = []
    payments = 2
    for target in (10, 5000):
        added_sip(ctx, folios, target-payments)
        payments = target
        for stored in (1, 30):
            ctx.db.execute(delete(MiraBriefing).where(MiraBriefing.id != row.id))
            row.facts_json = {**row.facts_json, 'stale': False, 'holdings_mark': {}}
            for i in range(stored-1):
                ctx.db.add(MiraBriefing(user_id=ctx.user.id, since=row.since,
                    until=row.until-timedelta(minutes=i+1), facts_json=dict(row.facts_json),
                    text_encrypted=row.text_encrypted))
            ctx.db.flush()
            queries = count_queries(ctx.db, lambda: module.current(ctx.db, ctx.user, NOW))
            counts.append(len(queries))
            tx_queries = [sql for sql in queries if 'JOIN transactions' in sql]
            assert len(tx_queries) == 1 and 'sum(' in tx_queries[0].lower()
    assert len(set(counts)) == 1


@pytest.mark.parametrize('field,delta', [('amount', D('0.01')), ('units', D('0.001')), ('nav', D('0.0001'))])
def test_aggregate_mark_sees_small_edits_and_deletion(away, field, delta):
    ctx, _, _, module = away
    mark = module.holdings_mark(ctx.db, ctx.user, ctx.member_ids)
    tx = ctx.db.scalar(select(Transaction).limit(1))
    setattr(tx, field, getattr(tx, field)+delta)
    ctx.db.flush()
    edited = module.holdings_mark(ctx.db, ctx.user, ctx.member_ids)
    assert edited != mark
    ctx.db.delete(tx); ctx.db.flush()
    assert module.holdings_mark(ctx.db, ctx.user, ctx.member_ids) != edited


@pytest.mark.parametrize('wealth', ['0', '10000000'])
def test_unknown_is_weighted_by_funds(money_family, monkeypatch, wealth):
    from app.services.mira import scope_money as module
    ctx, _, _ = money_family
    maps = [NS(total_value=D('10000')+D(wealth), excluded_share=D('28.1'), sectors=(),
               funds=(NS(key='fund', name='Invented Fund', kind='fund', amount=D('10000'), share_pct=D('100')),)),
            NS(total_value=D('20000'), excluded_share=D('50'), sectors=(),
               funds=(NS(key='other', name='Invented Other', kind='fund', amount=D('20000'), share_pct=D('100')),))]
    monkeypatch.setattr(module, 'build_map', lambda db, user, mid, on: maps[ctx.member_ids.index(mid)])
    result = module.scope_money(ctx, NS(member_ids=ctx.member_ids))
    assert result.total * result.unknown_pct / 100 == D('12810')


def test_buy_sector_limit_uses_fund_unknown_amount(buy_case, monkeypatch):
    from app.services.mira import scope_money as money_module
    ctx, fund, module = buy_case
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [('limit', 'No more than 30% in energy')])
    mapped = NS(total_value=D('10100000'), excluded_share=D('2.81'), sectors=(),
        funds=(NS(key='fund', name='Invented Fund', kind='fund', amount=D('100000'), share_pct=D('100')),))
    monkeypatch.setattr(money_module, 'build_map', lambda *a: mapped)
    monkeypatch.setattr(module, '_load_sector_weights_with_dates', lambda *a: {fund.id:(ctx.today, {'Power':D('1')})})
    _, counts = module.pick_three_with_counts(ctx, D('10000'))
    assert counts['limit_unknown'] == 0


@pytest.mark.parametrize('active', [True, False])
def test_growth_twin_prefers_active(money_family, active):
    from app.services.mira.growth import growth_twins
    ctx, funds, _ = money_family
    payout = funds[0]; payout.option_kind = 'idcw_payout'; payout.plan_type = SchemePlanType.DIRECT
    twins = [Scheme(name='Invented Twin', amc_name='Invented AMC', family_key=payout.family_key,
        sebi_category=payout.sebi_category, plan_type=SchemePlanType.DIRECT, option_kind='growth', is_active=is_active, amfi_code=code)
        for is_active, code in [(False, '700001'), (active, '700002')]]
    ctx.db.add_all(twins); ctx.db.flush()
    assert growth_twins(ctx.db, [payout])[payout.id].id == twins[int(active)].id


@pytest.mark.parametrize('twin', [True, False])
def test_check_later_idcw_uses_growth(money_family, twin):
    from app.services.mira.suggest_record import record_suggestion, check_later
    ctx, funds, _ = money_family
    payout = funds[0]; payout.option_kind = 'idcw_payout'; payout.plan_type = SchemePlanType.DIRECT
    start = TODAY-timedelta(days=40)
    row = record_suggestion(ctx.db, ctx.user.id, kind='stop', scheme_id=payout.id, amount=D('1000'),
        reasons=[], risks=[], created_at=NOW-timedelta(days=40))
    ctx.db.add(NavHistory(scheme_id=payout.id, date=start, nav=D('110')))
    if twin:
        growth = Scheme(name='Invented Growth Twin', amc_name='Invented AMC', family_key=payout.family_key,
            sebi_category=payout.sebi_category, plan_type=SchemePlanType.DIRECT, option_kind='growth')
        ctx.db.add(growth); ctx.db.flush()
        ctx.db.add_all([NavHistory(scheme_id=growth.id, date=start, nav=D('100')),
                       NavHistory(scheme_id=growth.id, date=TODAY, nav=D('110'))])
    ctx.db.flush()
    assert check_later(ctx.db, NOW) == int(twin)
    if twin:
        assert row.later_result_json['fund_return_pct'] == '10.00'
    else:
        assert not (row.later_result_json or {}).get('fund_return_pct')


def test_missing_twins_do_not_rank_above_real_finding(money_family, monkeypatch):
    from app.services.mira import worth_a_look as module
    from app.services.mira.scope_money import ScopeMoney
    ctx, funds, _ = money_family
    held = [funds[0]]
    for i in range(3):
        fund = Scheme(name=f'Invented Payout {i}', amc_name='Invented AMC', family_key=f'payout-{i}',
            plan_type=SchemePlanType.DIRECT, option_kind='idcw_payout', sebi_category=funds[0].sebi_category)
        ctx.db.add(fund); held.append(fund)
    ctx.db.flush()
    start = date(2023,12,29)
    ctx.db.add(NavHistory(scheme_id=funds[0].id, date=start, nav=D('100')))
    ctx.db.flush()
    monkeypatch.setattr(module, 'flag_enabled', lambda *a, **k: True)
    monkeypatch.setattr(module, 'stored_holdings', lambda *a: [NS(scheme_id=str(f.id), current_value=str(1000 if i == 0 else 10000), nav_unavailable=False) for i,f in enumerate(held)])
    monkeypatch.setattr(module, 'scope_money', lambda *a: ScopeMoney(D('31000'), {}, {}, D('0')))
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [])
    monkeypatch.setattr(module, '_first_held_purchase_dates', lambda *a: {f.id:start for f in held})
    monkeypatch.setattr(module, 'category_middle_return', lambda *a, **k: D('10'))
    async def overlap(*a): return NS(hide_headlines=True, pairs_above_low=[])
    monkeypatch.setattr(module, 'compute_overlap', overlap)
    result = module.worth_a_look(ctx)
    assert [r.key for r in result] == ['look.behind', 'error.figure_check']
    assert result[0].slots['fund'] == funds[0].name


def test_return_batch_limits_prices_and_preserves_results(money_family, monkeypatch):
    from app.services.mira import worth_a_look as module
    ctx, funds, _ = money_family
    start = date(2023,12,29)
    for fund in funds:
        fund.plan_type = SchemePlanType.DIRECT
        ctx.db.add(NavHistory(scheme_id=fund.id, date=start, nav=D('80')))
    debt = Scheme(name='Invented Unheld Debt', amc_name='Invented AMC', option_kind='growth',
        plan_type=SchemePlanType.DIRECT, sebi_category='Debt Scheme - Liquid Fund')
    unrelated = Scheme(name='Invented Unheld Equity', amc_name='Invented AMC', option_kind='growth',
        plan_type=SchemePlanType.DIRECT, sebi_category='Equity Scheme - Small Cap Fund')
    ctx.db.add_all([debt, unrelated]); ctx.db.flush()
    for fund in (debt, unrelated):
        ctx.db.add_all([NavHistory(scheme_id=fund.id, date=d, nav=D('999')) for d in (start, TODAY)])
    ctx.db.flush()
    schemes = list(ctx.db.scalars(select(Scheme)))
    old_navs = {d:module._latest_navs_on_or_before(ctx.db, [s.id for s in schemes], d) for d in (start,TODAY)}
    calls = []
    original = module._latest_navs_on_or_before
    def latest(db, ids, on):
        calls.append((set(ids), on))
        return original(db, ids, on)
    monkeypatch.setattr(module, '_latest_navs_on_or_before', latest)
    # The present public consumer supplies its held twins to the batch.
    monkeypatch.setattr(module, 'flag_enabled', lambda *a, **k: True)
    monkeypatch.setattr(module, 'stored_holdings', lambda *a: [NS(scheme_id=str(funds[0].id), current_value='1000', nav_unavailable=False)])
    from app.services.mira.scope_money import ScopeMoney
    monkeypatch.setattr(module, 'scope_money', lambda *a: ScopeMoney(D('1000'), {}, {}, D('0')))
    monkeypatch.setattr(module, 'confirmed_memory_texts', lambda *a: [])
    monkeypatch.setattr(module, '_first_held_purchase_dates', lambda *a: {funds[0].id:start})
    async def overlap(*a): return NS(hide_headlines=True, pairs_above_low=[])
    monkeypatch.setattr(module, 'compute_overlap', overlap)
    batches = []
    real_batch = module._return_batch
    def batch(*a, **k):
        value = real_batch(*a, **k); batches.append(value); return value
    monkeypatch.setattr(module, '_return_batch', batch)
    module.worth_a_look(ctx)
    assert len(calls) == 2
    assert all(ids == {funds[0].id} for ids, _ in calls)
    assert batches[0]['debt_history'] == []
    assert batches[0]['navs'] == {d:{funds[0].id:old_navs[d][funds[0].id]} for d in (start,TODAY)}


def test_make_reuses_one_holdings_aggregate(away):
    ctx, _, _, module = away
    saved(away)
    statements = count_queries(ctx.db, lambda: module.make_briefing(ctx.db, ctx.user, NOW-timedelta(days=2), NOW))
    assert len([sql for sql in statements if 'sum(' in sql.lower() and 'JOIN transactions' in sql]) == 1


def test_unavailable_later_twin_records_degraded(money_family, monkeypatch):
    from app.services.mira import suggest_record as module
    ctx, funds, _ = money_family
    funds[0].option_kind = 'idcw_payout'
    module.record_suggestion(ctx.db, ctx.user.id, kind='stop', scheme_id=funds[0].id,
        amount=D('1000'), reasons=[], risks=[], created_at=NOW-timedelta(days=40))
    records = []
    monkeypatch.setattr(module, 'record_degraded', lambda *args: records.append(args), raising=False)
    assert module.check_later(ctx.db, NOW) == 0
    assert records == [('mira', 'comparison_unavailable', 'suggest_record', 'Comparable Growth plan unavailable')]


def test_debt_batch_keeps_the_old_compounded_median(money_family):
    from app.services.mira import worth_a_look as module
    ctx, funds, _ = money_family
    start = date(2023,12,29)
    for fund in funds:
        fund.sebi_category = 'Debt Scheme - Short Duration Fund'
        fund.plan_type = SchemePlanType.DIRECT
    for fund in funds:
        ctx.db.add(NavHistory(scheme_id=fund.id, date=start, nav=D('80')))
    other = Scheme(name='Invented Unheld Liquid', amc_name='Invented AMC', option_kind='growth',
        plan_type=SchemePlanType.DIRECT, sebi_category='Debt Scheme - Liquid Fund')
    ctx.db.add(other); ctx.db.flush()
    ctx.db.add_all([NavHistory(scheme_id=other.id, date=d, nav=D('999')) for d in (start, TODAY)])
    ctx.db.flush()
    schemes = list(ctx.db.scalars(select(Scheme)))
    old = module.category_middle_return(ctx.db, funds[0], start, TODAY, years_held=D('3'))
    batch = module._return_batch(ctx.db, schemes, [start], TODAY, held=[funds[0]])
    assert {sid for sid, _, _ in batch['debt_history']} == {f.id for f in funds}
    assert module.category_middle_return(ctx.db, funds[0], start, TODAY, years_held=D('3'), batch=batch) == old


def test_price_table_600000_rows_and_1_5_40_dates(money_family):
    from sqlalchemy import insert
    from app.services.mira import worth_a_look as module
    ctx, funds, _ = money_family
    unrelated = Scheme(name='Invented Unheld Debt', amc_name='Invented AMC', option_kind='growth',
        plan_type=SchemePlanType.DIRECT, sebi_category='Debt Scheme - Liquid Fund')
    ctx.db.add(unrelated); ctx.db.flush()
    # All filler rows precede the test dates. The relevant fund already has its endpoints.
    origin = date(300,1,1)
    for begin in range(0,600000,10000):
        ctx.db.execute(insert(NavHistory.__table__), [dict(scheme_id=unrelated.id,
            date=origin+timedelta(days=i), nav=D('999')) for i in range(begin,begin+10000)])
    for n in (1,5,40):
        dates = [TODAY-timedelta(days=i) for i in range(n)]
        result = module._return_batch(ctx.db, [*funds, unrelated], dates, TODAY, held=[funds[0]])
        assert result['debt_history'] == []
        assert all(set(rows).issubset({funds[0].id}) for rows in result['navs'].values())
        assert result['navs'][TODAY][funds[0].id] == (TODAY, D('100'))


def test_look_answer_counts_only_real_findings(monkeypatch):
    from decimal import Decimal as D
    from types import SimpleNamespace
    from app.services.mira import advise
    from app.services.mira.worth_a_look import Look
    unchecked = Look('error.figure_check', {}, D(0))
    found = Look('look.none', {}, D(1))
    def answer(*looks):
        monkeypatch.setattr(advise, 'worth_a_look', lambda ctx: list(looks))
        return advise.look_answer(SimpleNamespace(language='en')).blocks
    sentence = advise.say('error.figure_check', 'en')
    one = answer(found, unchecked)
    assert one[0].text == advise.say('look.title_one', 'en')
    cards = next(block for block in one if block.type == 'rows')
    assert len(cards.rows) == 1 and cards.rows[0].label.startswith('1.')
    assert [block.text for block in one if getattr(block, 'text', None) == sentence] == [sentence]
    assert [getattr(block, 'text', None) for block in answer(unchecked)] == [sentence]


def test_a_new_clash_is_told_right_after_a_shown_popup(away):
    """The shown pop-up is stale after the import; its price date must not hold back another family clash."""
    from app.models.transaction import Transaction
    from app.models.enums import TransactionType
    ctx, funds, folios, module = away
    funds[1].family_key = funds[0].family_key
    row = saved(away)
    row.shown_at = NOW
    folio, imported = folios[0]
    ctx.db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=TransactionType.REDEMPTION, date=TODAY - timedelta(days=1),
                           amount=D('5000'), units=D('50'), nav=D('100'), occurrence=9))
    ctx.db.flush()
    made = module.make_briefing(ctx.db, ctx.user, NOW - timedelta(days=2), NOW)
    assert made and made.facts.get('clash')
    told = module.save_briefing(ctx.db, ctx.user, made)
    assert told is not None
    told.shown_at = NOW
    ctx.db.flush()
    again = module.make_briefing(ctx.db, ctx.user, NOW - timedelta(days=2), NOW)
    assert not (again and again.facts.get('clash'))


def test_rows_without_a_twin_do_not_block_the_queue(money_family, monkeypatch):
    from app.models.enums import SchemePlanType
    from app.models.reference import NavHistory
    from app.services.mira import suggest_record as module
    ctx, funds, _ = money_family
    monkeypatch.setattr(module, '_CHECK_LATER_LIMIT', 2)
    funds[0].option_kind, funds[1].option_kind = 'idcw_payout', 'growth'
    funds[0].plan_type = funds[1].plan_type = SchemePlanType.DIRECT
    def suggest(fund, amount, days):
        return module.record_suggestion(ctx.db, ctx.user.id, kind='stop', scheme_id=fund.id, amount=D(amount), reasons=[], risks=[],
                                        created_at=NOW - timedelta(days=days))
    first, second, growth = suggest(funds[0], '1000', 90), suggest(funds[0], '1001', 91), suggest(funds[1], '1000', 40)
    ctx.db.add(NavHistory(scheme_id=funds[1].id, date=TODAY - timedelta(days=40), nav=D('90')))
    ctx.db.flush()
    module.check_later(ctx.db, NOW)
    module.check_later(ctx.db, NOW + timedelta(days=31))
    assert 'checked_on' in (growth.later_result_json or {})
    assert set(first.later_result_json or {}) <= {'checked_on'} and set(second.later_result_json or {}) <= {'checked_on'}
