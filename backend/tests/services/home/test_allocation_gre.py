import asyncio
from datetime import datetime, timezone
from decimal import Decimal as D
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from app.services.home import allocation
from app.services.dashboard.instrument_allocation import compute_instrument_allocation
from app.services.dashboard.xirr import DashboardXirrSummary
from app.services.networth.aggregator import ClassTotal, NetWorth


def test_instrument_view_moves_gold_funds_out_of_mutual_funds_only():
    rows = [SimpleNamespace(nav_unavailable=False, current_value='300', amount_invested='200',
        sebi_category='Other Scheme - Gold ETF', scheme_name='Test Gold ETF'),
        SimpleNamespace(nav_unavailable=False, current_value='700', amount_invested='600',
        sebi_category='Hybrid Scheme - Multi Asset Allocation', scheme_name='Test Multi Asset')]
    before = [(r.current_value, r.amount_invested) for r in rows]
    result = compute_instrument_allocation(rows, DashboardXirrSummary(lifetime_xirr='0.1', current_holdings_xirr=None))
    mf, gold = result[0], next(r for r in result if r.label == 'Gold')
    assert (mf.current_value, gold.current_value) == (D('700'), D('300'))
    assert (mf.invested, gold.invested) == (D('600'), D('200'))
    assert (mf.percentage, gold.percentage) == (D('70'), D('30'))
    assert mf.xirr is None and gold.xirr is None
    assert [(r.current_value, r.amount_invested) for r in rows] == before


def test_real_estate_label_no_longer_counts_invits():
    from app.services.home.schemas import ClassRowOut
    result = allocation.build_allocation(total_value=D('100'), mix=None,
        buckets={'real_estate': D('100')}, members=None)
    payload = [ClassRowOut.model_validate(r, from_attributes=True).model_dump(mode='json') for r in result.classes]
    assert next(r['label'] for r in payload if r['key'] == 'real_estate') == 'Real Estate (property and REITs)'
    assert allocation.bucket_class('InvIT', 'Test InvIT') == 'others'
    assert allocation.bucket_class('REIT', 'Test REIT') == 'real_estate'


def test_home_loader_merges_modules_after_reading_stored_mix(monkeypatch):
    uid, mid = uuid4(), uuid4()
    base = allocation.build_allocation(total_value=D('1000'), mix=None,
        buckets={'equity': D('700'), 'gold': D('300')}, members=None)
    monkeypatch.setattr(allocation, '_load_mf_allocation', AsyncMock(return_value=base))
    merged = NetWorth(classes={'equity': ClassTotal(gross_value=D('700'), net_value=D('700')),
        'gold': ClassTotal(gross_value=D('500'), net_value=D('500')),
        'real_estate': ClassTotal(gross_value=D('1000'), liability_value=D('1100'), net_value=D('-100'))},
        has_assets=True, tracked_wealth=D('1100'), by_source={'gold': {'manual': D('200'), 'gold_inside_other_funds': D('300')}},
        footnotes=['includes 1 rough entry'], rough_entry_count=1,
        member_values={mid: D('2200')})
    monkeypatch.setattr('app.services.networth.aggregator.compute_networth', AsyncMock(return_value=merged))
    result = asyncio.run(allocation.load_allocation(object(), uid, scope='aggregate',
        household_member_ids=[mid], members=[(mid, 'Test investor'), (uuid4(), 'Second investor')]))
    assert result.total_value == D('2200')
    assert result.tracked_wealth == D('1100')
    assert result.by_source == merged.by_source
    # Net property total rides next to the gross classes[].value; the gross row is untouched.
    assert result.real_estate_net == D('-100')
    assert next(r for r in result.classes if r.key == 'real_estate').value == D('1000')
    assert result.members[0].value == D('2200') and result.members[0].percentage == D('100')
    assert result.footnotes == tuple(merged.footnotes)
    assert next(r for r in result.classes if r.key == 'gold').value == D('500')
    assert next(r for r in base.classes if r.key == 'gold').value == D('300')


def test_home_allocation_additive_fields_serialize_as_decimal_strings():
    from app.services.home.schemas import AllocationResponse
    fields = AllocationResponse.model_fields
    assert 'by_source' in fields and 'tracked_wealth' in fields and 'rough_entry_count' in fields
    assert fields['by_source'].is_required() is False
    response = AllocationResponse(scope='aggregate', member_id=None, nav_as_of=None,
        partial=False, missing_funds=[], computed_at=datetime.now(timezone.utc),
        source='dashboard_buckets', approximate=False, total_value=D('300'), classes=[],
        covered_pct=None, mix_as_of=None, members=None, tracked_wealth=D('250'),
        by_source={'gold': {'manual': D('300')}})
    payload = response.model_dump(mode='json')
    assert payload['tracked_wealth'] == '250'
    assert payload['by_source']['gold']['manual'] == '300'
    response.total_value = D('300.1234')
    assert response.model_dump(mode='json')['total_value'] == '300.1234'


def test_reit_name_markers_and_invits():
    for name in ('Test REIT', 'Test Real Estate Investment Trust', 'Test Real Estate Trust', 'Nexus Select Trust'):
        assert allocation.bucket_class('', name) == 'real_estate'
    assert allocation.bucket_class('', 'Test Infrastructure Investment Trust') == 'others'


def test_instrument_no_gold_keeps_base_xirr_and_percentages_reconcile():
    summary = DashboardXirrSummary(lifetime_xirr='0.1', current_holdings_xirr=None)
    def row(name, amount):
        return SimpleNamespace(nav_unavailable=False, current_value=amount, amount_invested=amount,
            sebi_category='', scheme_name=name)
    result = compute_instrument_allocation([row('Equity Fund', '3')], summary)
    assert result[0].xirr == '0.1'
    assert result[0].percentage == D('100.00')
    result = compute_instrument_allocation([row('Equity Fund', '1'), row('Gold Fund', '31')], summary)
    assert sum(r.percentage for r in result if r.status == 'live') == D('100.00')


def test_no_assets_preserves_the_mf_allocation(monkeypatch):
    uid, mid = uuid4(), uuid4()
    base = allocation.build_allocation(total_value=D('100'), mix=None,
        buckets={'gold': D('100')}, members=None)
    monkeypatch.setattr(allocation, '_load_mf_allocation', AsyncMock(return_value=base))
    lookup = AsyncMock(return_value=NetWorth(classes={}, tracked_wealth=D('100'),
        by_source={'gold': {'mf_folios': D('100')}}, footnotes=[]))
    monkeypatch.setattr('app.services.networth.aggregator.compute_networth', lookup)
    result = asyncio.run(allocation.load_allocation(object(), uid, scope='member',
        household_member_ids=[mid], members=[]))
    assert result.classes is base.classes
    assert result.members is base.members
    assert result.total_value == base.total_value
    assert result.tracked_wealth is None
    assert result.by_source == {'gold': {'mf_folios': D('100')}}
    assert lookup.await_args.kwargs['trusted_members'] is True


def test_home_route_rounds_money_and_omits_module_fields_without_assets(monkeypatch):
    from dataclasses import replace
    from app.api import home
    uid, mid = uuid4(), uuid4()
    now = datetime.now(timezone.utc)
    ctx = SimpleNamespace(scope='member', member_ids=[mid], members=[])
    monkeypatch.setattr(home, 'resolve_scope', lambda *args: ctx)
    monkeypatch.setattr(home, '_inputs', AsyncMock(return_value=object()))
    monkeypatch.setattr(home, '_envelope', lambda *args: dict(scope='member', member_id=str(mid),
        nav_as_of=None, partial=False, missing_funds=[], computed_at=now))
    base = allocation.build_allocation(total_value=D('100'), mix=None,
        buckets={'gold': D('100')}, members=None)
    for has_assets in (False, True):
        value = D('100.005') if has_assets else D('100')
        merged = replace(base, total_value=value,
            tracked_wealth=value if has_assets else None,
            by_source={'gold': {'manual': value}}, real_estate_net=D('50.005') if has_assets else None,
            classes=tuple(replace(r, value=value) if r.key == 'gold' else r for r in base.classes))
        monkeypatch.setattr(home, 'load_allocation', AsyncMock(return_value=merged))
        response = asyncio.run(home._allocation(object(), SimpleNamespace(id=uid), mid, now))
        payload = response.model_dump(mode='json', exclude_unset=True)
        assert payload['total_value'] == ('100.01' if has_assets else '100.00')
        assert next(r['value'] for r in payload['classes'] if r['key'] == 'gold') == payload['total_value']
        if has_assets:
            assert payload['tracked_wealth'] == payload['by_source']['gold']['manual'] == '100.01'
            assert payload['real_estate_net'] == '50.01'
        else:
            assert 'tracked_wealth' not in payload and 'by_source' not in payload and 'real_estate_net' not in payload
