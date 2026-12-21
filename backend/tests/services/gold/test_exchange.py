from datetime import date
from decimal import Decimal as D

import pytest
from sqlalchemy import select

from app.models.assets import Asset, AssetCashFlow, AssetOwner, GoldDetail
from app.services.assets.owners import OwnerShare, set_owners
from app.services.gold import exchange
from app.services.gold.fine_grams import GoldHolding
from app.services.metals.provider import RateQuote


def exchange_piece(db, gold, credit=None, quantity=D('10')):
    asset, detail, _ = gold
    quote = RateQuote(D('8000'), date(2022, 1, 1), 'admin_manual', 'Test', False, 0)
    holding = GoldHolding(asset.id, 'physical', D('10'), quote, purity_factor=D('0.916'))
    detail.purity_code = '22k'
    detail.fine_weight_g = D('9.16')
    return exchange.exchange(db, holding, quantity=quantity, on=quote.as_of, credit=credit,
                             piece=exchange.NewPiece(name='New test coin', quantity=D('4'),
                                                     purity_code='24k', form='coin'))


def test_exchange_writes_one_credit_amount_both_sides_and_creates_new_piece(db_session, gold, family):
    asset, _, _ = gold
    _, members, _ = family
    set_owners(db_session, asset.id, [OwnerShare(members[0].id, None, D('60')),
                                     OwnerShare(None, 'Outside test owner', D('40'))])
    result = exchange_piece(db_session, gold, credit=D('70000'))
    assert (result.outflow.kind, result.inflow.kind) == ('exchange_out', 'exchange_in')
    assert result.outflow.amount == result.inflow.amount == D('70000')
    assert result.outflow.quantity == D('10') and result.inflow.quantity == D('4')
    assert asset.status == 'past'
    new = db_session.get(Asset, result.inflow.asset_id)
    assert new.id != asset.id and new.status == 'active'
    assert db_session.get(GoldDetail, new.id).gross_weight_g == D('4')
    owners = list(db_session.scalars(select(AssetOwner).where(AssetOwner.asset_id == new.id)))
    assert {(o.household_member_id, o.external_label, o.share_pct) for o in owners} == {
        (members[0].id, None, D('60')), (None, 'Outside test owner', D('40'))}


def test_exchange_default_credit_is_fine_grams_times_rate(db_session, gold):
    result = exchange_piece(db_session, gold, quantity=D('5'))
    assert result.outflow.amount == result.inflow.amount == D('36640')
    assert gold[0].status == 'active'
    assert [(u.lot_id, u.quantity) for u in result.uses] == [(gold[2].id, D('5'))]


def test_exchange_rolls_back_both_sides_if_new_flow_fails(db_session, gold, monkeypatch):
    asset, _, _ = gold

    def fail(*args, **kwargs):
        raise ValueError('New flow rejected')

    monkeypatch.setattr(exchange, 'add_flow', fail)
    with pytest.raises(ValueError, match='New flow rejected'):
        exchange_piece(db_session, gold, credit=D('70000'))
    assert db_session.get(Asset, asset.id).status == 'active'
    assert len(list(db_session.scalars(select(Asset)))) == 1
    assert len(list(db_session.scalars(select(AssetCashFlow)))) == 1


def test_default_credit_fractional_rate_rounds_both_sides_to_paise(db_session, gold):
    asset, detail, lot = gold
    lot.quantity = detail.gross_weight_g = D('10.5')
    detail.purity_code = '22k'
    detail.fine_weight_g = D('9.618')
    db_session.flush()
    quote = RateQuote(D('7123.456'), date(2022, 1, 1), 'admin_manual', 'Test', False, 0)
    holding = GoldHolding(asset.id, 'physical', D('10.5'), quote, purity_factor=D('0.916'))
    result = exchange.exchange(db_session, holding, quantity=D('10.5'), on=quote.as_of,
        piece=exchange.NewPiece(name='New test coin', quantity=D('4'), purity_code='24k', form='coin'))
    assert result.outflow.amount == result.inflow.amount == D('68513.40')
    assert asset.status == 'past'
