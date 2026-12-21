"""Atomic ownership replacement; shares are percentages of the whole asset."""
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetOwner
from app.models.user import HouseholdMember


@dataclass(frozen=True)
class OwnerShare:
    member_id: UUID | None
    external_label: str | None
    share_pct: Decimal


class ShareSumError(ValueError):
    pass


def set_owners(db: Session, asset_id: UUID, rows: list[OwnerShare]) -> None:
    if not rows or any(not isinstance(r.share_pct, Decimal) or not r.share_pct.is_finite()
                       or r.share_pct <= 0 or r.share_pct > 100
                       or r.share_pct != r.share_pct.quantize(Decimal('0.0001')) for r in rows):
        raise ShareSumError('Owner shares must be positive percentages with up to four decimal places')
    if sum((r.share_pct for r in rows), Decimal('0')) != Decimal('100'):
        raise ShareSumError('Owner shares must total 100')
    asset = db.scalar(select(Asset).where(Asset.id == asset_id).with_for_update())
    if asset is None:
        raise ValueError('Asset not found')
    member_ids = [r.member_id for r in rows if r.member_id is not None]
    if len(set(member_ids)) != len(member_ids):
        raise ValueError('A member can own only one share of an asset')
    if any(r.member_id is None and not (r.external_label or '').strip() for r in rows):
        raise ValueError('An outside owner needs a label')
    valid_ids = set(db.scalars(select(HouseholdMember.id).where(
        HouseholdMember.user_id == asset.user_id, HouseholdMember.id.in_(member_ids))))
    if valid_ids != set(member_ids):
        raise ValueError('Asset owners must belong to the same family')
    db.query(AssetOwner).filter_by(asset_id=asset_id).delete(synchronize_session='fetch')
    db.add_all([AssetOwner(asset_id=asset_id, household_member_id=r.member_id,
                           external_label=r.external_label, share_pct=r.share_pct) for r in rows])
    db.flush()


def family_share(db: Session, asset_id: UUID) -> Decimal:
    return db.scalar(select(func.sum(AssetOwner.share_pct)).where(
        AssetOwner.asset_id == asset_id, AssetOwner.household_member_id.is_not(None))) or Decimal('0')


def selected_share(db: Session, asset_id: UUID, member_ids: Sequence[UUID]) -> Decimal:
    """Percentage of the whole asset held by the selected members only."""
    return db.scalar(select(func.sum(AssetOwner.share_pct)).where(
        AssetOwner.asset_id == asset_id, AssetOwner.household_member_id.in_(member_ids))) or Decimal('0')
