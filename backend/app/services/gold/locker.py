"""Physical piece writer shared by single-add and atomic locker-list saves."""
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.models.assets import Asset, GoldDetail
from app.services.assets.cash_flows import Money, Quantity, add_flow
from app.services.assets.owners import OwnerShare, set_owners
from app.services.gold.cost_basis import purchase_flow
from app.services.gold import rough_entry
from app.services.settings import get_setting


class PieceIn(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)
    member_id: UUID
    name: str = Field(min_length=1)
    gross_weight_g: Quantity
    purity_code: Literal['24k', '22k', '18k', '14k'] = '22k'
    form: Literal['jewellery', 'coin', 'bar'] = 'jewellery'
    item_preset: str | None = None
    held_in: Literal['locker_home', 'bank_locker'] = 'locker_home'
    acquired_on: date | None = None
    acquired_on_precision: Literal['day', 'month', 'year'] = 'day'
    cost_basis_kind: Literal['purchase', 'estimated_from_rate', 'gift_or_inheritance', 'unknown'] = 'unknown'
    amount: Money | None = None


def save_bulk(db: Session, *, user_id: UUID, pieces: Sequence[PieceIn],
              refinement: Mapping[UUID, bool] | None = None) -> list[Asset]:
    if not pieces:
        raise ValueError('Add at least one piece')
    totals: dict[UUID, Decimal] = {}
    resolved: list[tuple[PieceIn, Decimal]] = []
    with db.begin_nested():
        for member in sorted({p.member_id for p in pieces}, key=str):
            pending = rough_entry.prompts(db, user_id=user_id, member_id=member)
            answer = (refinement or {}).get(member)
            if pending and not isinstance(answer, bool):
                raise rough_entry.RefinementRequired(pending)
        for piece in pieces:
            defaults = {'24k': Decimal('1'), '22k': Decimal('0.916'),
                        '18k': Decimal('0.750'), '14k': Decimal('0.585')}
            factor = defaults[piece.purity_code] if piece.purity_code == '24k' else get_setting(
                db, 'gold.purity_factor.' + piece.purity_code, defaults[piece.purity_code], on=piece.acquired_on)
            fine = piece.gross_weight_g * factor
            if not Decimal('0') < factor <= Decimal('1'):
                raise ValueError('Invalid purity factor')
            resolved.append((piece, fine))
            totals[piece.member_id] = totals.get(piece.member_id, Decimal('0')) + fine
        assets = []
        for piece, fine in resolved:
            asset = Asset(user_id=user_id, asset_class='gold', subtype='physical', name=piece.name,
                status='active', acquired_on=piece.acquired_on, acquired_on_precision=piece.acquired_on_precision,
                cost_basis_kind=piece.cost_basis_kind, entry_precision='exact', source='manual')
            db.add(asset)
            db.flush()
            db.add(GoldDetail(asset_id=asset.id, gold_type='physical', form=piece.form,
                purity_code=piece.purity_code, gross_weight_g=piece.gross_weight_g,
                fine_weight_g=fine, held_in=piece.held_in, item_preset=piece.item_preset))
            set_owners(db, asset.id, [OwnerShare(piece.member_id, None, Decimal('100'))])
            if piece.cost_basis_kind != 'unknown':
                if piece.acquired_on is None:
                    raise ValueError('A date is required for a known cost')
                if piece.cost_basis_kind == 'estimated_from_rate':
                    from app.services.gold.estimate_cost import save
                    save(db, asset.id)
                else:
                    if piece.amount is None:
                        raise ValueError('A purchase or receipt amount is required')
                    add_flow(db, asset.id, purchase_flow(kind=piece.cost_basis_kind, on=piece.acquired_on,
                        quantity=piece.gross_weight_g, amount=piece.amount))
            assets.append(asset)
        for member, fine in totals.items():
            rough_entry.refine(db, user_id=user_id, member_id=member, fine_grams=fine,
                               part_of_rough=(refinement or {}).get(member))
    return assets
