"""H-G4 acceptance cases GP-1 through GP-12; Claude runs RED/GREEN."""
import asyncio
import json
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.assets import AssetCashFlow
from app.models.enums import AssetType
from app.models.metals import MetalRate
from app.services.assets.xirr_adapter import to_cashflows
from app.services.gold import allocation, benchmark, cost_basis, fine_grams, mf_gold, performance, valuation
from app.services.gold.fine_grams import GoldHolding
from app.services.metals.provider import RateQuote

D = Decimal
ON = date(2026, 9, 30)
QUOTE = RateQuote(D('15500'), ON, 'etf_nav_derived', 'Gold price', False, 0)


def holding(**kwargs):
    defaults = dict(id=uuid4(), gold_type='sgb', quantity=D('10'), quote=QUOTE,
                    acquired_on=date(2020, 1, 1))
    defaults.update(kwargs)
    return GoldHolding(**defaults)


def flow(amount='100000', day=date(2020, 1, 1), kind='purchase', **kwargs):
    return AssetCashFlow(id=uuid4(), flow_date=day, kind=kind, amount=D(amount),
                         charges=kwargs.pop('charges', D('0')), source='manual', **kwargs)


def test_fine_grams_per_type():
    assert fine_grams.of(holding()) == D('10')
    assert fine_grams.of(holding(gold_type='etf', quantity=D('6000'), nav=D('136.40'))) == D('52.8')
    assert fine_grams.of(holding(gold_type='fund', quantity=D('100'), nav=D('48.60'))) == D('4860') / D('15500')
    assert fine_grams.of(holding(gold_type='physical', quantity=D('60'), purity_factor=D('0.916'))) == D('54.960')
    with pytest.raises(TypeError):
        holding(quantity=1.5)


@pytest.mark.parametrize('kind,precision,expected', [
    ('purchase', 'exact', ('the amount', True, True, None)),
    ('estimated_from_rate', 'exact', ('the amount', True, True, 'Estimated')),
    ('gift_or_inheritance', 'exact', ('Value when received', True, True, 'since received')),
    ('unknown', 'exact', ('–', False, False, 'Add what you paid, or let us estimate it')),
    ('purchase', 'rough', ('–', False, False, 'Rough')),
])
def test_visibility_table(kind, precision, expected):
    result = cost_basis.visibility(kind, precision)
    assert (result.invested_label, result.show_return, result.show_xirr, result.chip) == expected


def test_xirr_hidden_under_one_year():
    recent = holding(acquired_on=ON-timedelta(days=364), flows=(flow(day=ON-timedelta(days=364)),))
    assert performance.holding_performance(recent, ON).xirr is None
    old = replace(recent, acquired_on=ON-timedelta(days=365), flows=(flow(day=ON-timedelta(days=365)),))
    assert performance.holding_performance(old, ON).xirr is not None


def test_rough_175g_excluded_from_family_performance_and_total_value_includes_it():
    purchased = holding(flows=(flow(),))
    rough = holding(gold_type='physical', quantity=D('175'), entry_precision='rough')
    result = performance.family_performance([purchased, rough], ON)
    assert result.total_value == D('2867500')
    assert result.performance_value == D('155000')
    assert result.invested == D('100000')
    assert result.gain == D('55000')
    assert result.excluded_count == 1
    assert result.excluded_value == D('2712500')
    assert result.xirr == performance.family_performance([purchased], ON).xirr


def test_gift_and_unknown_excluded_xirr_still_solves():
    purchased = holding(flows=(flow(), flow('1000', ON, 'income')))
    gift = holding(cost_basis_kind='gift_or_inheritance', flows=(flow('50000', is_estimate=True),))
    unknown = holding(cost_basis_kind='unknown')
    result = performance.family_performance([purchased, gift, unknown], ON)
    assert result.excluded_count == 2
    assert result.excluded_value == D('310000')
    assert result.xirr == performance.family_performance([purchased], ON).xirr
    assert result.gain == D('56000')
    assert performance.holding_performance(gift, ON).xirr is not None


def test_footnote_text_names_count_and_rupees():
    assert performance.exclusion_footnote(2, D('2600000')) == 'Returns exclude 2 holdings without a cost (₹26 L)'
    assert performance.exclusion_footnote(1, D('125000')) == 'Returns exclude 1 holding without a cost (₹1.25 L)'
    assert performance.exclusion_footnote(0, D('0')) is None


def test_estimated_cost_is_a_purchase_flow_with_is_estimate_true():
    entry = cost_basis.purchase_flow(kind='estimated_from_rate', on=date(2020, 1, 1),
                                     quantity=D('10'), amount=D('50000'))
    assert entry.kind == 'purchase' and entry.is_estimate
    assert entry.source == 'estimate' and entry.amount == D('50000')
    assert to_cashflows([AssetCashFlow(**entry.model_dump())], None) == [(date(2020, 1, 1), D('-50000'))]


def test_gift_flow_is_one_purchase_at_market_value_on_date_received():
    entry = cost_basis.purchase_flow(kind='gift_or_inheritance', on=date(2020, 1, 1),
                                     quantity=D('10'), amount=D('60000'))
    assert entry.kind == 'purchase' and entry.is_estimate
    assert entry.item_label == 'Value when received'
    assert entry.flow_date == date(2020, 1, 1) and entry.amount == D('60000')
    assert len(to_cashflows([AssetCashFlow(**entry.model_dump())], None)) == 1


def test_family_xirr_golden_20_72():
    fixture = json.loads((Path(__file__).parents[2] / 'fixtures/gre/gold_family_x.json').read_text())
    holdings = []
    for item in fixture['holdings']:
        flows = tuple(flow(str(abs(D(row['amount']))), date.fromisoformat(row['date']), row['kind'])
                      for row in item['cash_flows'] if row['kind'] != 'terminal')
        holdings.append(holding(gold_type=item['type'], quantity=D(item['quantity']),
                                nav=D(item['current_unit_price']) if 'current_unit_price' in item else None,
                                purity_factor=D(item.get('purity_factor', '1')), flows=flows,
                                acquired_on=min(f.flow_date for f in flows)))
    result = performance.family_performance(holdings, ON)
    assert (result.xirr * 100).quantize(D('0.01')) == D(fixture['expected']['xirr_percent'])
    assert result.invested == D(fixture['expected']['invested'])
    assert result.total_value.quantize(D('1')) == D(fixture['expected']['value'])
    assert sum((fine_grams.of(h) for h in holdings), D('0')).quantize(D('0.01')) == D('258.07')


def test_benchmark_card_cagr_matches_pdf_formula():
    engine = create_engine('sqlite://')
    MetalRate.__table__.create(engine)
    with Session(engine) as db:
        for year, price in [(2016, '2500'), (2021, '5000'), (2023, '7500'), (2025, '10000'), (2026, '15500')]:
            db.add(MetalRate(rate_date=date(year, 9, 30), metal='gold', purity_code='24k',
                             method='etf_nav_derived', price_per_g=D(price), inputs_count=3, spread_pct=D('0')))
        # Wrong purity, future rates and another method must not affect the derived benchmark.
        db.add(MetalRate(rate_date=ON, metal='gold', purity_code='22k', method='etf_nav_derived',
                         price_per_g=D('1'), inputs_count=3, spread_pct=D('0')))
        db.add(MetalRate(rate_date=ON, metal='gold', purity_code='24k', method='admin_manual',
                         price_per_g=D('1'), inputs_count=3, spread_pct=D('0')))
        db.add(MetalRate(rate_date=ON+timedelta(days=1), metal='gold', purity_code='24k', method='etf_nav_derived',
                         price_per_g=D('1'), inputs_count=3, spread_pct=D('0')))
        db.flush()
        result = benchmark.gold_returns(db, ON)
        for years, past in [(1, '10000'), (3, '7500'), (5, '5000'), (10, '2500')]:
            assert result[f'{years}Y'] == ((D('15500')/D(past))**(D('1')/years)-1)*100
        assert benchmark.gold_returns(db, date(2010, 1, 1)) == {}
    engine.dispose()


def test_allocation_by_type_sums_to_total():
    holdings = [holding(), holding(gold_type='etf', nav=D('136.40')),
                holding(gold_type='fund', nav=D('48.60')),
                holding(gold_type='physical', quantity=D('175'), entry_precision='rough')]
    result = allocation.by_type(holdings, ON)
    assert sum((r.value for r in result), D('0')) == performance.family_performance(holdings, ON).total_value
    assert sum((r.share for r in result), D('0')) == D('1')
    assert {r.gold_type for r in result} == {'sgb', 'etf', 'fund', 'physical'}


def test_mf_look_through_reads_gold_silver_rows_once(monkeypatch):
    sid, batch, member = uuid4(), uuid4(), uuid4()
    reader = AsyncMock(return_value=SimpleNamespace(
        nav_dates={sid: ON}, values={sid: D('10000')}, selected={sid: SimpleNamespace(id=batch)},
        raw_rows=[SimpleNamespace(batch_id=batch, asset_type=AssetType.GOLD_SILVER, pct_to_nav=D('80')),
                  SimpleNamespace(batch_id=batch, asset_type=AssetType.GOLD_SILVER, pct_to_nav=D('10')),
                  SimpleNamespace(batch_id=batch, asset_type=AssetType.DEBT, pct_to_nav=D('10'))]))
    monkeypatch.setattr(mf_gold, 'get_disclosure_scope', reader)
    db = SimpleNamespace()
    assert asyncio.run(mf_gold.look_through(db, [member, member], ON)) == D('9000')
    reader.assert_awaited_once_with(db, [member])
    # No module asset or mf_link query is made in this reader.
    with pytest.raises(ValueError, match='historical'):
        asyncio.run(mf_gold.look_through(db, [member], ON-timedelta(days=1)))


def test_stale_quote_marks_holding_without_dropping_total():
    stale = holding(quote=replace(QUOTE, stale_business_days=4))
    assert valuation.view(stale, stale.quote, ON).status == 'stale'
    assert valuation.view(stale, QUOTE, ON).status == 'current'
    assert performance.family_performance([stale], ON).stale_holdings == (stale.id,)
    assert valuation.value(stale, stale.quote, ON) == D('155000')


def test_future_and_past_values_do_not_inflate_active_total():
    future = holding(acquired_on=ON+timedelta(days=1))
    past = holding(status='past', flows=(flow(), flow('120000', ON, 'sale')))
    result = performance.family_performance([future, past], ON)
    assert result.total_value == 0 and result.gain == D('20000')
    assert result.xirr is not None
    assert allocation.by_type([future, past], ON) == ()


def test_receipt_flow_values_the_gift_at_the_receipt_date():
    received = date(2020, 1, 1)
    quote = replace(QUOTE, price_per_g=D('6000'), as_of=received)
    gift = holding(cost_basis_kind='gift_or_inheritance', acquired_on=received)
    entry = cost_basis.receipt_flow(gift, quote, received)
    assert entry.amount == D('60000') and entry.is_estimate
    assert entry.item_label == 'Value when received' and entry.kind == 'purchase'
    with pytest.raises(ValueError, match='after'):
        cost_basis.receipt_flow(gift, QUOTE, received)


def test_cost_visibility_keeps_the_required_return_qualifiers():
    assert cost_basis.visibility('estimated_from_rate', 'exact').return_label == 'based on estimated cost'
    assert cost_basis.visibility('gift_or_inheritance', 'exact').return_label == 'since received'


@pytest.mark.parametrize('days,status', [(91, 'stale'), (89, 'current')])
def test_manual_override_age_flags_status_without_changing_value(days, status):
    pinned = holding(override_on=ON-timedelta(days=days), override_value=D('123456.78'))
    result = valuation.view(pinned, QUOTE, ON)
    assert result.status == status
    assert result.as_of == pinned.override_on
    assert result.value == valuation.value(pinned, QUOTE, ON) == D('123456.78')


@pytest.mark.parametrize('kind', ['sale', 'redemption', 'exchange_out'])
def test_full_disposal_keeps_realised_gain_and_source_xirr(kind):
    bought = flow('100000', quantity=D('10'))
    sold = flow('120000', ON, kind, quantity=D('10'))
    past = holding(status='past', quantity=D('0'), flows=(bought, sold))
    result = performance.family_performance([past], ON)
    from app.services.analytics.xirr import xirr
    assert result.total_value == 0 and result.gain == D('20000')
    assert result.xirr == xirr(to_cashflows([bought, sold], None))
    assert performance.cost_totals(past.flows) == (D('0'), D('20000'))


def test_partial_fifo_invested_and_realised_gain_include_costs_and_charges():
    flows = (flow('40000', quantity=D('10'), charges=D('100')),
        flow('2000', date(2020, 2, 1), 'capital_cost'),
        flow('1000', date(2020, 3, 1), 'charge'),
        flow('30000', date(2021, 1, 1), quantity=D('5')),
        flow('60000', ON, 'sale', quantity=D('12'), charges=D('500')))
    # First 10 units cost 43,100; next 2 cost 12,000; 3 units remain.
    assert performance.cost_totals(flows) == (D('18000'), D('4400'))


@pytest.mark.parametrize('kind,precision', [('unknown', 'exact'), ('unknown', 'rough')])
def test_costless_disposal_has_no_holding_gain_or_returns(kind, precision):
    past = holding(status='past', quantity=D('0'), cost_basis_kind=kind,
        entry_precision=precision, flows=(flow('120000', ON, 'sale', quantity=D('10')),))
    result = performance.family_performance([past], ON)
    assert result.xirr is None and result.excluded_count == 1
    assert not cost_basis.visibility(kind, precision).show_return
