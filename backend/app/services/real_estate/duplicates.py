"""Potential duplicates scoped to selected family members; never merge automatically."""
from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetOwner, AssetValuation, PropertyDetail


def find(db: Session, member_ids: Sequence[UUID], pin: str, type_: str,
         price: Decimal, *, adding_member_ids: Sequence[UUID] | None = None) -> list[UUID]:
    if not isinstance(price, Decimal) or not price.is_finite() or price <= 0:
        raise ValueError('Price must be a positive Decimal')
    members = set(member_ids)
    if len(members) < 2:
        return []
    adding = set(adding_member_ids or ())
    if not adding.issubset(members):
        raise ValueError('Adding members must be in the selected family')
    candidate_ids = db.scalars(select(Asset.id).join(PropertyDetail, PropertyDetail.asset_id == Asset.id)
        .join(AssetOwner, AssetOwner.asset_id == Asset.id).where(
            Asset.asset_class == 'real_estate', Asset.status == 'active',
            PropertyDetail.pin == pin, PropertyDetail.type == type_,
            AssetOwner.household_member_id.in_(members - adding)).distinct().order_by(Asset.id)).all()
    result = []
    for asset_id in candidate_ids:
        purchase = db.scalar(select(AssetValuation.value).where(AssetValuation.asset_id == asset_id,
            AssetValuation.source == 'purchase').order_by(AssetValuation.as_of.desc(),
            AssetValuation.created_at.desc(), AssetValuation.id.desc()).limit(1))
        if purchase is not None and price * Decimal('0.9') <= purchase <= price * Decimal('1.1'):
            result.append(asset_id)
    return result
