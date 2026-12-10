"""One exchange credit funds the new physical piece, with unchanged ownership."""
from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, AssetOwner, GoldDetail
from app.services.assets.cash_flows import FlowIn, Quantity, add_flow
from app.services.assets.lots import LotUse
from app.services.assets.owners import OwnerShare, set_owners
from app.services.gold import cost_basis, fine_grams
from app.services.gold.fine_grams import GoldHolding
from app.services.gold.sale import active_gold, dispose
from app.services.metals.quality import MetalsConfig
from app.services.settings import get_setting


class NewPiece(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

    name: str
    quantity: Quantity
    purity_code: Literal['24k', '22k', '18k', '14k']
    form: Literal['jewellery', 'coin', 'bar', 'mixed']
    held_in: Literal['locker_home', 'bank_locker'] = 'locker_home'


@dataclass(frozen=True)
class ExchangeResult:
    asset: Asset
    outflow: AssetCashFlow
    inflow: AssetCashFlow
    uses: tuple[LotUse, ...]


def exchange(db: Session, holding: GoldHolding, *, quantity: Decimal, on: date,
             piece: NewPiece, credit: Decimal | None = None) -> ExchangeResult:
    # A savepoint keeps both sides together even if the caller catches a validation error.
    with db.begin_nested():
        old, detail = active_gold(db, holding.id)
        if detail.gold_type != 'physical' or holding.gold_type != 'physical':
            raise ValueError('Exchange requires physical gold')
        if credit is None and holding.quote.as_of != on:
            raise ValueError('Exchange requires the rate on the exchange date')
        grams = fine_grams.of(replace(holding, quantity=quantity))
        amount = (grams * holding.quote.price_per_g).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP) if credit is None else credit  # money is paise (FlowIn allows two decimals)
        out = FlowIn(flow_date=on, kind='exchange_out', quantity=quantity, amount=amount)
        incoming = cost_basis.purchase_flow(kind='purchase', on=on, quantity=piece.quantity,
                                           amount=amount).model_copy(update={'kind': 'exchange_in'})
        shares = [OwnerShare(o.household_member_id, o.external_label, o.share_pct)
                  for o in db.scalars(select(AssetOwner).where(AssetOwner.asset_id == old.id))]
        result = dispose(db, old.id, out)
        new = Asset(user_id=old.user_id, asset_class='gold', subtype='physical', name=piece.name,
                    status='active', acquired_on=on, acquired_on_precision='day',
                    cost_basis_kind='purchase', entry_precision='exact', source='manual')
        db.add(new)
        db.flush()
        # The shared fine-grams function owns purity multiplication.
        cfg = MetalsConfig.from_settings(lambda key, default: get_setting(db, key, default))
        purity = cfg.purity_factor(piece.purity_code)
        resolved = replace(holding, id=new.id, quantity=piece.quantity, purity_factor=purity)
        db.add(GoldDetail(asset_id=new.id, gold_type='physical', form=piece.form,
                          purity_code=piece.purity_code, held_in=piece.held_in,
                          gross_weight_g=piece.quantity, fine_weight_g=fine_grams.of(resolved)))
        db.flush()
        if shares:
            set_owners(db, new.id, shares)
        inflow = add_flow(db, new.id, incoming)
    return ExchangeResult(new, result.flow, inflow, result.uses)
