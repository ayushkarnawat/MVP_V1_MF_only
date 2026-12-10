from decimal import Decimal

from sqlalchemy import select

from app.models.assets import AssetCashFlow, GoldDetail
from app.services.gold.quick_capture import capture


def test_quick_capture_500g_plus_is_600g(g6b_family):
    db, user, member = g6b_family
    asset = capture(db, user_id=user, member_id=member, grams='500 g+')
    assert db.get(GoldDetail, asset.id).fine_weight_g == Decimal('600')
    assert (asset.source, asset.entry_precision, asset.cost_basis_kind) == ('quick_capture', 'rough', 'unknown')
    assert not list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id)))


def test_malformed_band_is_a_value_error(g6b_family):
    import pytest
    from app.models.assets import Asset
    db, user, member = g6b_family
    with pytest.raises(ValueError, match='Fine grams'):
        capture(db, user_id=user, member_id=member, grams='not a weight band')
    assert db.scalar(select(Asset.id)) is None
