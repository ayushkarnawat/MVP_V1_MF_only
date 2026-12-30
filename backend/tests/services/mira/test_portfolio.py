import asyncio
from dataclasses import replace
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from app.models.enums import Relationship
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.registry import all_skills
from test_trial_skills import family


@pytest.fixture
def sample_family(family, monkeypatch):
    # Block the transport, including accidental new network paths in page services.
    import socket
    connect = socket.socket.connect
    def local_only(sock, address):
        if isinstance(address, tuple) and address[0] in ('127.0.0.1', '::1'):
            return connect(sock, address)
        pytest.fail('Network is forbidden')
    monkeypatch.setattr(socket.socket, 'connect', local_only)
    def no_dns(*args, **kwargs):
        pytest.fail('Network is forbidden')
    monkeypatch.setattr(socket, 'getaddrinfo', no_dns)
    return family[0]


def run(ctx, key, **values):
    entry = next((s for s in all_skills() if s.key == key), None)
    assert entry is not None, f'Missing skill: {key}'
    return entry.execute(ctx, entry.inputs(**values))


def values(result):
    return {f.key: f.value for f in result.figures}


AGREEMENT = [('allocation', 'allocation_total'), ('holdings', 'holding_value'),
             ('movers', 'mover_change'), ('money_in_out', 'put_in'), ('benchmark_gap', 'gap')]


@pytest.mark.parametrize('key,headline', AGREEMENT)
def test_same_number_as_the_page(sample_family, key, headline):
    from app.services.home.allocation import load_allocation
    from app.services.home.context import load_home_inputs
    from app.services.home.wealth import build_wealth_series
    from app.services.mira.skills.base import MemberIn, scope_for
    from app.services.analytics.investment_withdrawal import compute_investment_withdrawal
    from app.services.dashboard.holdings import compute_holdings
    from app.models.enums import BenchmarkIndex
    ctx = sample_family
    scope = scope_for(ctx, MemberIn())
    if key == 'allocation':
        page = asyncio.run(load_allocation(ctx.db, ctx.user.id, scope=scope.scope,
            household_member_ids=scope.member_ids, members=[(m, ctx.db.get(HouseholdMember, m).name) for m in scope.member_ids], on=ctx.today))
        expected = page.total_value
    elif key == 'holdings':
        page = asyncio.run(compute_holdings(ctx.db, ctx.member_ids, allow_stale_today=True, stored_only=True))
        expected = sum((Decimal(row.current_value) for row in page), Decimal('0'))
    elif key == 'money_in_out':
        page = asyncio.run(compute_investment_withdrawal(ctx.db, ctx.member_ids, stored_only=True))
        expected = Decimal(page.total_invested)
    else:
        inputs = asyncio.run(load_home_inputs(ctx.db, scope, ctx.today, nav_start=date(2025, 12, 1)))
        if key == 'movers':
            expected = max(inputs.movers.funds, key=lambda row: abs(row.change)).change
        else:
            page = build_wealth_series(ctx.db, scope, inputs, today=ctx.today, period='1Y', benchmark=BenchmarkIndex.NIFTY_500)
            result = run(ctx, 'portfolio.benchmark_gap')
            assert page.benchmark is None or not page.benchmark.available
            assert not result.figures and result.missing
            return
    result = run(ctx, 'portfolio.' + key)
    if key == 'holdings':
        assert result.rows['holdings'][0]['value'].value == expected
    elif key == 'movers':
        assert result.rows['funds'][0]['change'].value == expected
    else:
        assert values(result)[headline] == expected


def test_missing_text_for_each_pack(sample_family):
    ctx = replace(sample_family, member_ids=[])
    result = run(ctx, 'portfolio.holdings')
    assert not result.figures and result.missing


@pytest.mark.parametrize('key,_', AGREEMENT)
def test_member_outside_scope_is_not_found(sample_family, key, _):
    with pytest.raises(MiraError, match='not_found'):
        run(sample_family, 'portfolio.' + key, member_id=uuid4())


def test_children_are_excluded_and_explicit_child_has_reason(sample_family):
    ctx = sample_family
    child = ctx.db.get(HouseholdMember, ctx.member_ids[1])
    child.relationship = Relationship.CHILD
    ctx.db.flush()
    assert values(run(ctx, 'portfolio.money_in_out'))['put_in'] == Decimal('100')
    with pytest.raises(MiraError) as caught:
        run(ctx, 'portfolio.holdings', member_id=child.id)
    assert caught.value.code == 'not_found' and caught.value.reason == 'guard.child'


def test_one_person_owner_is_not_family(sample_family):
    ctx = sample_family
    result = run(ctx, 'portfolio.holdings', member_id=ctx.member_ids[1])
    assert {f.owner for f in result.figures} == {'Invented Member 1'}


def test_cash_flow_period_does_not_include_older_money(sample_family):
    result = run(sample_family, 'portfolio.money_in_out', period='2026-11')
    assert not result.figures and result.missing


def test_fallback_is_recorded_without_private_data(sample_family, monkeypatch):
    import app.services.mira.skills.portfolio as pack
    recorded = []
    monkeypatch.setattr(pack, 'record_degraded', lambda *args: recorded.append(args))
    run(replace(sample_family, member_ids=[]), 'portfolio.holdings')
    assert recorded == [('mira', 'data_unavailable', 'portfolio.holdings', 'Some requested data unavailable')]


A4_IMPLEMENTED = {
    'portfolio': ['allocation', 'holdings', 'movers', 'money_in_out', 'benchmark_gap'],
    'fund': ['facts', 'returns', 'risk', 'holds', 'manager', 'costs'],
    'sips': ['list', 'missed', 'history', 'find_transaction', 'payouts'],
    'overlap': ['two_funds', 'all_funds', 'sector', 'stock'],
    'costs': ['expense', 'exit_load_today'],
    'tax': ['gains_this_year', 'allowance_left', 'lots', 'turning_long_term', 'sale_what_if', 'report'],
}


@pytest.mark.parametrize('key', [f'{pack}.{key}' for pack, keys in A4_IMPLEMENTED.items() for key in keys])
@pytest.mark.parametrize('child', [False, True])
def test_every_pack_checks_members_before_reading_data(sample_family, key, child):
    ctx = sample_family
    member_id = uuid4()
    if child:
        member_id = ctx.member_ids[1]
        ctx.db.get(HouseholdMember, member_id).relationship = Relationship.CHILD
        ctx.db.flush()
    entry = next(s for s in all_skills() if s.key == key)
    fields = entry.inputs.model_fields
    args = {'member_id': member_id}
    for field, value in [('fund', ctx.db.query(Scheme).first().id), ('fund_b', ctx.db.query(Scheme).first().id), ('amount', '20')]:
        if field in fields:
            args[field] = value
    with pytest.raises(MiraError, match='not_found') as caught:
        run(ctx, key, **args)
    if child:
        assert caught.value.reason == 'guard.child'
