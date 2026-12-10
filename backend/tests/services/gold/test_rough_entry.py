from decimal import Decimal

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
