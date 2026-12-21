"""One unknown-cost rough physical holding, with no invented purchase flow."""
from decimal import Decimal, InvalidOperation
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.assets import Asset, GoldDetail
from app.services.assets.owners import OwnerShare, set_owners
from app.services.gold.rough_entry import prompts

MAX_GRAMS = Decimal('1000000')  # well inside Numeric(18, 4)
CHIPS = frozenset({1, 2, 5, 8, 10, 20, 50, 100})
BANDS = {'Under 50 g': '25', '50 to 100 g': '75', '100 to 250 g': '175',
         '250 to 500 g': '375', '500 g+': '600'}


def capture(db: Session, *, user_id: UUID, member_id: UUID, grams: Decimal | str) -> Asset:
    message = 'Fine grams must be positive, up to four decimal places and at most 1,000,000 g'
    try:
        amount = Decimal(BANDS.get(grams, grams)) if isinstance(grams, str) else grams
        # Quantize raises InvalidOperation for huge values such as 1E+30, so it stays inside the try.
        valid = (isinstance(amount, Decimal) and amount.is_finite() and 0 < amount <= MAX_GRAMS
                 and amount == amount.quantize(Decimal('0.0001')))
    except InvalidOperation as exc:
        raise ValueError(message) from exc
    if not valid:
        raise ValueError(message)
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
