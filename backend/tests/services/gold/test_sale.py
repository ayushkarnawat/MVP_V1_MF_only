from datetime import date
from decimal import Decimal as D

import pytest
from sqlalchemy import select

from app.models.assets import Asset, AssetCashFlow
from app.services.assets.cash_flows import FlowIn, add_flow
from app.services.gold import sale


def test_sale_uses_fifo_lots(db_session, gold):
    asset, _, first = gold
    second = add_flow(db_session, asset.id, FlowIn(flow_date=date(2021, 1, 1), kind='purchase',
                                                 quantity=D('5'), amount=D('25000')))
    result = sale.sell(db_session, asset.id, quantity=D('12'), amount=D('90000'), on=date(2022, 1, 1))
    assert [(u.lot_id, u.quantity) for u in result.uses] == [(first.id, D('10')), (second.id, D('2'))]
    assert (result.flow.kind, result.flow.quantity, asset.status) == ('sale', D('12'), 'active')
    with pytest.raises(ValueError):
        sale.sell(db_session, asset.id, quantity=D('4'), amount=D('1'), on=date(2022, 2, 1))
    last = sale.sell(db_session, asset.id, quantity=D('3'), amount=D('20000'), on=date(2022, 2, 1))
    assert [(u.lot_id, u.quantity) for u in last.uses] == [(second.id, D('3'))]
    assert asset.status == 'past'


def test_past_holdings_kept_even_if_sale_action_disabled(db_session, gold):
    asset, _, _ = gold
    sale.sell(db_session, asset.id, quantity=D('10'), amount=D('80000'), on=date(2022, 1, 1))
    with pytest.raises(ValueError, match='disabled'):
        sale.sell(db_session, asset.id, quantity=D('1'), amount=D('1'), on=date(2022, 2, 1), enabled=False)
    assert db_session.get(Asset, asset.id).status == 'past'
    assert len(list(db_session.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id)))) == 2


def test_same_day_purchase_is_available_before_disposals(db_session, gold):
    asset, _, purchase = gold
    sale.sell(db_session, asset.id, quantity=D('2'), amount=D('8000'), on=asset.acquired_on)
    result = sale.sell(db_session, asset.id, quantity=D('8'), amount=D('32000'), on=date(2020, 1, 2))
    assert [(u.lot_id, u.quantity) for u in result.uses] == [(purchase.id, D('8'))]
    assert asset.status == 'past'


@pytest.mark.parametrize('precision', ['exact', 'rough'])
@pytest.mark.parametrize('kind', ['sale', 'exchange_out', 'redemption'])
def test_costless_disposal_replays_synthetic_quantity(db_session, gold, precision, kind):
    from app.services.gold.holdings_reader import quantity
    asset, detail, purchase = gold
    db_session.delete(purchase)
    asset.cost_basis_kind = 'unknown'
    asset.entry_precision = precision
    if precision == 'rough':
        detail.gross_weight_g = None
        detail.fine_weight_g = D('10')
    db_session.flush()
    first = sale.dispose(db_session, asset.id, FlowIn(flow_date=date(2022, 1, 1),
        kind=kind, quantity=D('4'), amount=D('30000')))
    assert first.flow.kind == kind and asset.status == 'active'
    assert sum((lot.quantity for lot in sale.remaining_lots(db_session, asset.id, date(2022, 1, 2))), D('0')) == D('6')
    assert quantity(detail, [first.flow]) == D('6')
    with pytest.raises(ValueError, match='exceeds'):
        sale.dispose(db_session, asset.id, FlowIn(flow_date=date(2022, 1, 2),
            kind=kind, quantity=D('7'), amount=D('1')))
    sale.dispose(db_session, asset.id, FlowIn(flow_date=date(2022, 1, 2),
        kind=kind, quantity=D('6'), amount=D('45000')))
    assert asset.status == 'past'
    assert quantity(detail, list(db_session.scalars(select(AssetCashFlow).where(
        AssetCashFlow.asset_id == asset.id)))) == 0


def test_costless_disposal_before_acquisition_is_rejected(db_session, gold):
    asset, _, purchase = gold
    db_session.delete(purchase)
    asset.cost_basis_kind = 'unknown'
    db_session.flush()
    with pytest.raises(ValueError, match='exceeds'):
        sale.sell(db_session, asset.id, quantity=D('1'), amount=D('1'), on=date(2019, 1, 1))


@pytest.mark.parametrize('precision', ['exact', 'rough'])
def test_exchange_costless_piece_creates_new_piece_without_old_gain(db_session, gold, precision):
    from app.services.gold.exchange import NewPiece, exchange
    from app.services.gold.fine_grams import GoldHolding
    from app.services.metals.provider import RateQuote
    asset, _, purchase = gold
    db_session.delete(purchase)
    asset.cost_basis_kind = 'unknown'
    asset.entry_precision = precision
    db_session.flush()
    on = date(2022, 1, 1)
    holding = GoldHolding(id=asset.id, gold_type='physical', quantity=D('10'),
        cost_basis_kind='unknown', entry_precision=precision,
        quote=RateQuote(D('8000'), on, 'etf_nav_derived', 'Gold price', False, 0))
    result = exchange(db_session, holding, quantity=D('10'), on=on, credit=D('80000'),
        piece=NewPiece(name='New coin', quantity='8', purity_code='24k', form='coin'))
    assert asset.status == 'past' and result.asset.status == 'active'
    assert result.outflow.kind == 'exchange_out' and result.inflow.kind == 'exchange_in'
    assert result.outflow.amount == result.inflow.amount == D('80000')
    assert result.asset.cost_basis_kind == 'purchase'
