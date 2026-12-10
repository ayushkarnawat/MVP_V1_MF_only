from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.assets import Asset, AssetCashFlow, GoldDetail
from app.services.gold.locker import PieceIn, save_bulk
from app.services.gold.quick_capture import capture
from app.services.gold.rough_entry import RefinementRequired

D = Decimal


def test_locker_bulk_saves_many_pieces(g6b_family):
    db, user, member = g6b_family
    rough = capture(db, user_id=user, member_id=member, grams=D('175'))
    pieces = [PieceIn(member_id=member, name='Test ring', gross_weight_g=D('60'), purity_code='22k'),
              PieceIn(member_id=member, name='Test coin', gross_weight_g=D('10'), purity_code='24k', form='coin')]
    with pytest.raises(RefinementRequired):
        save_bulk(db, user_id=user, pieces=pieces)
    assert len(list(db.scalars(select(Asset)))) == 1
    rows = save_bulk(db, user_id=user, pieces=pieces, refinement={member: True})
    assert len(rows) == 2
    assert db.get(GoldDetail, rough.id).fine_weight_g == D('110.04')
    assert not list(db.scalars(select(AssetCashFlow)))
    with pytest.raises(RefinementRequired):
        save_bulk(db, user_id=user, pieces=pieces)
    with pytest.raises(ValueError):
        save_bulk(db, user_id=user, pieces=[pieces[0], PieceIn(member_id=member, name='Missing purchase date', gross_weight_g=D('1'), cost_basis_kind='purchase', amount=D('1000'))], refinement={member: False})
    assert len(list(db.scalars(select(Asset)))) == 3
