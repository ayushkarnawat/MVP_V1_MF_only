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
