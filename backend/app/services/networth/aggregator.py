"""Module-only net worth; allocation uses gross values, totals use net values."""
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability, AssetOwner
from app.services.assets import liabilities, owners, valuations
from app.services.networth.classify import class_of


class ClassTotal(BaseModel):
    gross_value: Decimal = Decimal('0')
    liability_value: Decimal = Decimal('0')
    net_value: Decimal = Decimal('0')
    allocation_share: Decimal = Decimal('0')


class NetWorth(BaseModel):
    classes: dict[str, ClassTotal]
    tracked_wealth: Decimal
    by_source: dict[str, dict[str, Decimal]]
    footnotes: list[str]


def compute_networth(db: Session, member_ids: Sequence[UUID], on: date) -> NetWorth:
    classes = {key: ClassTotal() for key in ('gold', 'real_estate')}
    by_source: dict[str, dict[str, Decimal]] = {key: {} for key in classes}
    footnotes: set[str] = set()
    selected_assets = select(AssetOwner.asset_id).where(AssetOwner.household_member_id.in_(member_ids))
    holdings = db.scalars(select(Asset).where(
        Asset.id.in_(selected_assets), Asset.status == 'active',
        or_(Asset.acquired_on.is_(None), Asset.acquired_on <= on),
        # MF look-through is merged in H-X1; module links must never count twice.
        ~((Asset.asset_class == 'gold') & (Asset.source == 'mf_link')),
    ))
    for asset in holdings:
        valuation = valuations.latest(db, asset.id, on)
        if valuation is None:
            footnotes.add('missing_valuations')
            continue
        fraction = owners.selected_share(db, asset.id, member_ids) / Decimal('100')
        gross = valuation.value * fraction
        debt = Decimal('0')
        loans = db.scalars(select(AssetLiability).where(
            AssetLiability.asset_id == asset.id,
            or_(AssetLiability.start_date.is_(None), AssetLiability.start_date <= on),
            or_(AssetLiability.closed_on.is_(None), AssetLiability.closed_on > on),
        ))
        for loan in loans:
            balance = liabilities.latest_balance(db, loan.id, on)
            if balance is None:
                footnotes.add('missing_loan_balances')
            else:
                debt += balance.outstanding * fraction
        key = class_of(asset)
        total = classes.setdefault(key, ClassTotal())
        total.gross_value += gross
        total.liability_value += debt
        total.net_value += gross - debt
        sources = by_source.setdefault(key, {})
        sources[asset.source] = sources.get(asset.source, Decimal('0')) + gross - debt
        if asset.entry_precision == 'rough':
            footnotes.add('rough_entries')
    gross_total = sum((total.gross_value for total in classes.values()), Decimal('0'))
    if gross_total > 0:
        for total in classes.values():
            total.allocation_share = total.gross_value / gross_total
    return NetWorth(
        classes=classes,
        tracked_wealth=sum((total.net_value for total in classes.values()), Decimal('0')),
        by_source=by_source,
        footnotes=sorted(footnotes),
    )
