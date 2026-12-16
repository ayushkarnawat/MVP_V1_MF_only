"""Resolve owned gold to the pure engine input, without mutating ORM rows.

Unpriced assets are absent from this priced-only reader. API callers retain them
as unavailable rows, rather than inventing a rate or a NAV for GoldHolding.
"""
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.sql.elements import ColumnElement
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetCashFlow, AssetOwner, AssetValuation, GoldDetail
from app.models.folio import Folio
from app.models.reference import NavHistory
from app.models.user import HouseholdMember
from app.services.gold.fine_grams import GoldHolding
from app.services.metals.provider import EtfDerivedProvider
from app.services.settings import get_setting

ZERO = Decimal('0')
PURITY = {'24k': Decimal('1'), '22k': Decimal('0.916'),
          '18k': Decimal('0.750'), '14k': Decimal('0.585')}


def not_mf_covered(member_ids: list[UUID]) -> ColumnElement[bool]:
    """Exclude a manual gold-fund asset whose scheme is held in an MF folio in scope.

    Read-time single-source rule: the MF value stays the only count, whichever of the
    manual entry or the CAS import came first (the create-time 409 covers the other order).
    """
    covered = (select(GoldDetail.asset_id).join(Folio, Folio.scheme_id == GoldDetail.scheme_id)
        .where(GoldDetail.gold_type == 'fund', Folio.household_member_id.in_(member_ids)))
    return Asset.id.not_in(covered)


def selected_assets(db: Session, user_id: UUID, member_ids: list[UUID], on: date
                    ) -> list[tuple[Asset, Decimal]]:
    shares = (select(AssetOwner.asset_id, func.sum(AssetOwner.share_pct).label('share'))
        .join(HouseholdMember, HouseholdMember.id == AssetOwner.household_member_id)
        .where(HouseholdMember.user_id == user_id, HouseholdMember.id.in_(member_ids))
        .group_by(AssetOwner.asset_id).subquery())
    return list(db.execute(select(Asset, shares.c.share).join(shares, shares.c.asset_id == Asset.id)
        .where(Asset.user_id == user_id, Asset.asset_class == 'gold',
               Asset.acquired_on.is_(None) | (Asset.acquired_on <= on),
               not_mf_covered(member_ids)).order_by(Asset.id)).all())


def quantity(detail: GoldDetail, flows: list[AssetCashFlow]) -> Decimal:
    buys = [f for f in flows if f.kind in {'purchase', 'exchange_in'} and f.quantity is not None]
    start = sum((f.quantity for f in buys), ZERO)
    if not buys and detail.gold_type == 'physical':
        start = detail.gross_weight_g if detail.gross_weight_g is not None else detail.fine_weight_g or ZERO
    sold = sum((f.quantity for f in flows if f.kind in {'sale','redemption','exchange_out'}
                and f.quantity is not None), ZERO)
    return max(ZERO, start - sold)


def purity_factor(db: Session, detail: GoldDetail, on: date) -> Decimal:
    if detail.gold_type != 'physical' or detail.purity_code is None:
        return Decimal('1')
    return Decimal(str(get_setting(db, 'gold.purity_factor.' + detail.purity_code,
                                   PURITY[detail.purity_code], on=on)))


def load_holdings(db: Session, user_id: UUID, member_ids: list[UUID], on: date) -> list[GoldHolding]:
    assets = selected_assets(db, user_id, member_ids, on)
    if not assets:
        return []
    quote = EtfDerivedProvider(db).rate('gold', '24k', on)
    if quote is None:
        return []
    result = []
    for asset, share in assets:
        detail = db.get(GoldDetail, asset.id)
        if detail is None:
            continue
        fraction = share / 100
        flows = list(db.scalars(select(AssetCashFlow).where(AssetCashFlow.asset_id == asset.id,
            AssetCashFlow.flow_date <= on).order_by(AssetCashFlow.flow_date, AssetCashFlow.id)))
        nav = None
        if detail.gold_type in {'etf','fund'}:
            nav = db.scalar(select(NavHistory.nav).where(NavHistory.scheme_id == detail.scheme_id,
                NavHistory.date <= on).order_by(NavHistory.date.desc()).limit(1))
            if nav is None or nav <= 0:
                continue
        override = db.scalar(select(AssetValuation).where(AssetValuation.asset_id == asset.id,
            AssetValuation.source.in_(['manual_override', 'jeweller_quote']), AssetValuation.as_of <= on)
            .order_by(AssetValuation.as_of.desc(), AssetValuation.created_at.desc(),
                      AssetValuation.id.desc()).limit(1))
        scaled = tuple(AssetCashFlow(id=f.id, asset_id=f.asset_id, flow_date=f.flow_date,
            kind=f.kind, amount=f.amount * fraction,
            quantity=f.quantity * fraction if f.quantity is not None else None,
            charges=f.charges * fraction if f.charges is not None else None,
            unit_price=f.unit_price, item_label=f.item_label, source=f.source,
            is_estimate=f.is_estimate, note=f.note) for f in flows)
        result.append(GoldHolding(id=asset.id, gold_type=detail.gold_type,
            quantity=quantity(detail, flows) * fraction, quote=quote, nav=nav,
            acquired_on=asset.acquired_on, purity_factor=purity_factor(db, detail, on),
            cost_basis_kind=asset.cost_basis_kind, entry_precision=asset.entry_precision,
            status=asset.status, source=asset.source, flows=scaled,
            override_value=override.value * fraction if override else None,
            override_on=override.as_of if override else None,
            stale_business_days=get_setting(db, 'gold.stale_business_days', 3, on=on)))
    return result
