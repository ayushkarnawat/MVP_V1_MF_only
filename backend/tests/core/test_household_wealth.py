import asyncio
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.home.allocation import build_allocation, MemberValue
from app.services.home.context import HomeInputs, ScopeContext
from app.services.home.movers import FundInput, compute_movers
from app.services.home.schemas import MemberOut
from app.services.home.series import build_value_series
from app.services.dashboard.instrument_allocation import compute_instrument_allocation
from app.services.dashboard.xirr import DashboardXirrSummary

ON = date(2026, 12, 15)


@pytest.fixture
def wealth_inputs():
    mid, empty = uuid4(), uuid4()
    ctx = ScopeContext('aggregate', None, (mid, empty), (
        MemberOut(id=str(mid), name='Test investor', has_data=True),
        MemberOut(id=str(empty), name='Test empty investor', has_data=False)), None)
    base = build_allocation(total_value=D('33959272'), mix=None,
        buckets={'equity': D('10480872'), 'gold': D('478400'), 'real_estate': D('23000000')},
        members=[MemberValue(mid, 'Test investor', D('33959272')),
                 MemberValue(empty, 'Test empty investor', D('0'))])
    base = replace(base, real_estate_net=D('18000000'), tracked_wealth=D('28959272'))
    fund = FundInput(uuid4(), 'Test fund', 'Equity', [(date(2026, 12, 1), D('10'))],
                     [(date(2026, 12, 14), D('100')), (ON, D('110'))])
    movers = compute_movers([fund], ON, 'fund')
    inputs = HomeInputs((), (fund,), movers, build_value_series({}, {}, []), ON, False, ())
    return ctx, base, inputs


def _wealth(db, monkeypatch, wealth_inputs):
    from app.services.dashboard import household_wealth as service
    ctx, base, inputs = wealth_inputs
    monkeypatch.setattr(service, 'load_allocation', AsyncMock(return_value=base))
    monkeypatch.setattr(service, 'load_home_inputs', AsyncMock(return_value=inputs))
    return asyncio.run(service.household_wealth(db, uuid4(), ctx, on=ON))


def test_total_is_sum_of_classes(db_session, monkeypatch, wealth_inputs):
    result = _wealth(db_session, monkeypatch, wealth_inputs)
    assert [c.value_rupees for c in result.classes] == [10480872, 478400, 18000000]
    assert result.total_rupees == 28959272 == sum(c.value_rupees for c in result.classes)


def test_shares_one_decimal_and_match_donut(db_session, monkeypatch, wealth_inputs):
    result = _wealth(db_session, monkeypatch, wealth_inputs)
    buckets = compute_instrument_allocation([], DashboardXirrSummary(None, None),
                                           wealth=result, allocation=wealth_inputs[1])
    assert [c.share_pct for c in result.classes] == [36.2, 1.6, 62.2]  # largest remainder: shares sum to exactly 100.0
    for label, percentage in zip(('Mutual Funds', 'Gold', 'Real Estate'), (D('36.2'), D('1.6'), D('62.2'))):
        row = next(b for b in buckets if b.label == label)
        assert row.percentage == percentage


def test_zero_value_duplicate_member_excluded(db_session, monkeypatch, wealth_inputs):
    from app.api import home
    from app.models.user import User, HouseholdMember
    ctx, base, inputs = wealth_inputs
    user = User(phone_number='test-duplicate-wealth', created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.flush()
    db_session.add_all([
        HouseholdMember(id=ctx.member_ids[0], user_id=user.id, name='Test investor',
            created_at=datetime.now(timezone.utc), pan_lookup_hash='synthetic-wealth-pan'),
        HouseholdMember(id=ctx.member_ids[1], user_id=user.id, name='Test duplicate investor',
            created_at=datetime.now(timezone.utc), detected_pan_hash='synthetic-wealth-pan',
            detected_pan_encrypted='synthetic-ciphertext'),
    ])
    db_session.flush()
    monkeypatch.setattr(home, 'resolve_scope', lambda *args: ctx)
    monkeypatch.setattr(home, '_inputs', AsyncMock(return_value=inputs))
    monkeypatch.setattr(home, 'load_allocation', AsyncMock(return_value=base))
    monkeypatch.setattr(home, '_display_name', lambda *args: 'Test')
    response = asyncio.run(home._summary(db_session, user, None,
                                        datetime(2026, 12, 15, tzinfo=timezone.utc)))
    assert [m.id for m in response.members] == [str(ctx.member_ids[0])]


def test_untracked_lists_only_missing_classes(db_session, monkeypatch, wealth_inputs):
    result = _wealth(db_session, monkeypatch, wealth_inputs)
    assert result.untracked == ['direct_stocks', 'fds_bonds', 'us_stocks']


def test_empty_home_preserves_existing_member_list(db_session, monkeypatch, wealth_inputs):
    from app.api import home
    ctx, _, inputs = wealth_inputs
    base = build_allocation(total_value=D('0.00'), mix=None, buckets=None,
        members=[MemberValue(mid, member.name, D('0.00')) for mid, member in zip(ctx.member_ids, ctx.members)])
    monkeypatch.setattr(home, 'resolve_scope', lambda *args: ctx)
    monkeypatch.setattr(home, '_inputs', AsyncMock(return_value=inputs))
    monkeypatch.setattr(home, 'load_allocation', AsyncMock(return_value=base))
    monkeypatch.setattr(home, '_display_name', lambda *args: 'Test')
    response = asyncio.run(home._summary(db_session, SimpleNamespace(id=uuid4()), None,
                                        datetime(2026, 12, 15, tzinfo=timezone.utc)))
    assert [member.id for member in response.members] == [str(mid) for mid in ctx.member_ids]


def test_market_change_basis_is_market_priced_assets(db_session, monkeypatch, wealth_inputs):
    result = _wealth(db_session, monkeypatch, wealth_inputs)
    assert result.market_change.model_dump() == dict(amount_rupees=100, pct=10, basis='market_priced_assets')


def test_investments_total_equals_home_total(db_session, monkeypatch, wealth_inputs):
    result = _wealth(db_session, monkeypatch, wealth_inputs)
    buckets = compute_instrument_allocation([], DashboardXirrSummary(None, None),
                                           wealth=result, allocation=wealth_inputs[1])
    assert sum((b.current_value for b in buckets if b.status == 'live'), D('0')) == D('28959272')


def test_fund_exposure_stays_with_mutual_funds(db_session, monkeypatch, wealth_inputs):
    ctx, base, inputs = wealth_inputs
    base = replace(base, by_source={
        'gold': {'mf_folios': D('378400'), 'gold_inside_other_funds': D('100000')},
        'real_estate': {'mutual_funds': D('500000'), 'manual': D('17500000')},
    })
    result = _wealth(db_session, monkeypatch, (ctx, base, inputs))
    assert [c.value_rupees for c in result.classes] == [11080872, 378400, 17500000]
    assert result.total_rupees == 28959272


def test_negative_real_estate_net_share_is_zero_and_shares_stay_in_range(db_session, monkeypatch, wealth_inputs):
    ctx, base, inputs = wealth_inputs
    base = replace(base, real_estate_net=D('-1000000'))
    result = _wealth(db_session, monkeypatch, (ctx, base, inputs))
    assert result.total_rupees == 9959272
    assert [c.value_rupees for c in result.classes] == [10480872, 478400, -1000000]
    assert [c.share_pct for c in result.classes] == [95.6, 4.4, 0.0]
    assert all(0 <= c.share_pct <= 100 for c in result.classes)


@pytest.mark.parametrize('property_net', ['-10959272', '-12000000'])
def test_zero_total_has_zero_shares(db_session, monkeypatch, wealth_inputs, property_net):
    ctx, base, inputs = wealth_inputs
    base = replace(base, real_estate_net=D(property_net))
    result = _wealth(db_session, monkeypatch, (ctx, base, inputs))
    assert result.total_rupees <= 0
    assert [c.share_pct for c in result.classes] == [0.0, 0.0, 0.0]


def test_run_coro_sync_works_inside_a_running_loop():
    from app.services.dashboard import household_wealth as service

    async def value():
        await asyncio.sleep(0)
        return 42

    async def nested():
        return service.run_coro_sync(value())

    assert asyncio.run(nested()) == 42

