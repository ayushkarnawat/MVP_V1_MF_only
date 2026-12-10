from decimal import Decimal

import pytest

from app.models.assets import Asset, GoldDetail
from app.services.gold.quick_capture import capture
from app.services.gold.rough_entry import prompts, refine

D = Decimal


def test_rough_entry_refinement_yes_reduces_rough_by_fine_grams(g6b_family):
    db, user, member = g6b_family
    asset = capture(db, user_id=user, member_id=member, grams=D('175'))
    refine(db, user_id=user, member_id=member, fine_grams=D('54.96'), part_of_rough=True)
    assert db.get(GoldDetail, asset.id).fine_weight_g == D('120.04')
    refine(db, user_id=user, member_id=member, fine_grams=D('120.04'), part_of_rough=True)
    assert db.get(Asset, asset.id) is None


def test_refinement_no_leaves_rough_untouched(g6b_family):
    db, user, member = g6b_family
    asset = capture(db, user_id=user, member_id=member, grams=D('175'))
    refine(db, user_id=user, member_id=member, fine_grams=D('54.96'), part_of_rough=False)
    assert db.get(GoldDetail, asset.id).fine_weight_g == D('175')


def test_refinement_asked_on_every_add_while_rough_exists(g6b_family):
    db, user, member = g6b_family
    capture(db, user_id=user, member_id=member, grams=D('175'))
    for answer in (False, True):
        assert prompts(db, user_id=user, member_id=member)[0].text == 'Is this part of your rough entry of about 175 g?'
        refine(db, user_id=user, member_id=member, fine_grams=D('54.96'), part_of_rough=answer)
    assert prompts(db, user_id=user, member_id=member)[0].fine_grams == D('120.04')


@pytest.mark.parametrize('history', ['valuation', 'liability'])
def test_zero_refinement_retains_history_and_closes_rough_entry(g6b_family, history):
    from datetime import date
    from app.models.assets import AssetLiability, AssetOwner, AssetValuation, LiabilityBalance
    from app.services.gold.holdings_reader import quantity
    from sqlalchemy import select
    db, user, member = g6b_family
    asset = capture(db, user_id=user, member_id=member, grams=D('175'))
    if history == 'valuation':
        row = AssetValuation(asset_id=asset.id, as_of=date(2026, 1, 1), value=D('10000'),
                             source='manual_override')
    else:
        row = AssetLiability(asset_id=asset.id, kind='gold_loan', original_amount=D('1000'),
                             closed_on=date(2026, 1, 2))
    db.add(row)
    db.flush()
    if history == 'liability':
        balance = LiabilityBalance(liability_id=row.id, as_on=date(2026, 1, 1),
                                   outstanding=D('1000'), source='manual')
        db.add(balance)
        db.flush()
    refine(db, user_id=user, member_id=member, fine_grams=D('175'), part_of_rough=True)
    db.expire_all()
    kept = db.get(Asset, asset.id)
    assert kept is not None and kept.status == 'past'
    detail = db.get(GoldDetail, asset.id)
    assert quantity(detail, []) == D('0')
    assert db.get(type(row), row.id) is not None
    assert db.scalar(select(AssetOwner.id).where(AssetOwner.asset_id == asset.id)) is not None
    if history == 'liability':
        assert db.get(LiabilityBalance, balance.id).outstanding == D('1000')
    assert prompts(db, user_id=user, member_id=member) == ()
