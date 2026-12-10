"""One unknown-cost rough physical holding, with no invented purchase flow."""
from decimal import Decimal, InvalidOperation
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.assets import Asset, GoldDetail
from app.services.assets.owners import OwnerShare, set_owners
from app.services.gold.rough_entry import prompts

CHIPS = frozenset({1, 2, 5, 8, 10, 20, 50, 100})
BANDS = {'Under 50 g': '25', '50 to 100 g': '75', '100 to 250 g': '175',
         '250 to 500 g': '375', '500 g+': '600'}


def capture(db: Session, *, user_id: UUID, member_id: UUID, grams: Decimal | str) -> Asset:
    try:
        amount = Decimal(BANDS.get(grams, grams)) if isinstance(grams, str) else grams
    except InvalidOperation as exc:
        raise ValueError('Fine grams must be positive with up to four decimal places') from exc
    if not isinstance(amount, Decimal) or not amount.is_finite() or amount <= 0 or amount != amount.quantize(Decimal('0.0001')):
        raise ValueError('Fine grams must be positive with up to four decimal places')
    with db.begin_nested():
        if prompts(db, user_id=user_id, member_id=member_id):
            raise ValueError('Refine the existing rough entry first')
        asset = Asset(user_id=user_id, asset_class='gold', subtype='physical', name='Rough gold',
            status='active', acquired_on_precision='year', cost_basis_kind='unknown',
            entry_precision='rough', source='quick_capture')
        db.add(asset)
        db.flush()
        db.add(GoldDetail(asset_id=asset.id, gold_type='physical', form='mixed',
                          fine_weight_g=amount, held_in='locker_home'))
        set_owners(db, asset.id, [OwnerShare(member_id, None, Decimal('100'))])
    return asset
