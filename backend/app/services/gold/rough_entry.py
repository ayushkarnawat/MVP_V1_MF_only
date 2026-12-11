"""Repeatable refinement prompts; rough grams are fine grams, never gross grams."""
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability, AssetOwner, AssetValuation, GoldDetail
from app.models.user import HouseholdMember


@dataclass(frozen=True)
class RoughPrompt:
    asset_id: UUID
    fine_grams: Decimal
    text: str


class RefinementRequired(ValueError):
    def __init__(self, pending: tuple[RoughPrompt, ...]):
        self.prompts = pending
        super().__init__('Rough entry refinement needs an answer')


def _rows(db: Session, *, user_id: UUID, member_id: UUID):
    member = db.scalar(select(HouseholdMember).where(HouseholdMember.id == member_id,
        HouseholdMember.user_id == user_id).with_for_update())
    if member is None:
        raise ValueError('Member not found')
    return db.execute(select(Asset, GoldDetail).join(GoldDetail, GoldDetail.asset_id == Asset.id)
        .join(AssetOwner, AssetOwner.asset_id == Asset.id).where(Asset.user_id == user_id,
            Asset.asset_class == 'gold', Asset.entry_precision == 'rough', Asset.status == 'active',
            AssetOwner.household_member_id == member_id).order_by(Asset.id).with_for_update()).all()


def prompts(db: Session, *, user_id: UUID, member_id: UUID) -> tuple[RoughPrompt, ...]:
    return tuple(RoughPrompt(asset.id, detail.fine_weight_g,
        f'Is this part of your rough entry of about {format(detail.fine_weight_g.normalize(), "f")} g?')
        for asset, detail in _rows(db, user_id=user_id, member_id=member_id))


def refine(db: Session, *, user_id: UUID, member_id: UUID, fine_grams: Decimal,
           part_of_rough: bool | None) -> None:
    if not isinstance(fine_grams, Decimal) or not fine_grams.is_finite() or fine_grams <= 0:
        raise ValueError('Fine grams must be a positive Decimal')
    if part_of_rough is not None and not isinstance(part_of_rough, bool):
        raise ValueError('Refinement answer must be yes or no')
    pending = prompts(db, user_id=user_id, member_id=member_id)
    if pending and part_of_rough is None:
        raise RefinementRequired(pending)
    if not part_of_rough:
        return
    # Idempotence rule: an answer is new only while rough grams remain to take it from. A replay of an
    # already-applied answer finds nothing left (no-op) or too little (422), so it can never consume or
    # delete a further rough entry; grams above the total rough grams are always refused.
    rows = _rows(db, user_id=user_id, member_id=member_id)
    if not rows:
        return
    if fine_grams > sum((detail.fine_weight_g for _, detail in rows), Decimal('0')):
        raise ValueError('Fine grams exceed the rough gold on record')
    remaining = fine_grams
    for asset, detail in rows:
        consumed = min(remaining, detail.fine_weight_g)
        detail.fine_weight_g -= consumed
        remaining -= consumed
        if detail.fine_weight_g == 0:
            has_history = (db.scalar(select(AssetValuation.id).where(
                AssetValuation.asset_id == asset.id).limit(1)) is not None
                or db.scalar(select(AssetLiability.id).where(
                    AssetLiability.asset_id == asset.id).limit(1)) is not None)
            if has_history:
                asset.status = 'past'
                detail.gross_weight_g = Decimal('0')
            else:
                db.query(AssetOwner).filter_by(asset_id=asset.id).delete(synchronize_session='fetch')
                db.delete(detail)
                db.flush()
                db.delete(asset)
        if remaining == 0:
            break
    db.flush()
