"""Ownership projections use percentages at input and fractions at output."""
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetOwner


@dataclass(frozen=True)
class Ownership:
    owners: Sequence[AssetOwner]


@dataclass(frozen=True)
class LoanOwnership:
    borrower_share_pct: Decimal | None = None

    def __post_init__(self) -> None:
        share = self.borrower_share_pct
        if share is not None and (not isinstance(share, Decimal) or not share.is_finite()
                                  or not Decimal(0) <= share <= Decimal(100)):
            raise ValueError('Borrower share must be a Decimal percentage from 0 to 100')


def load(db: Session, asset: Asset) -> Ownership:
    return Ownership(tuple(db.scalars(select(AssetOwner).where(AssetOwner.asset_id == asset.id))))


def family_share(asset: Ownership) -> Decimal:
    return sum((row.share_pct for row in asset.owners if row.household_member_id is not None), Decimal(0)) / 100


def loan_share(asset: Ownership, liability: LoanOwnership) -> Decimal:
    return (liability.borrower_share_pct / 100 if liability.borrower_share_pct is not None
            else family_share(asset))


def net_value(asset: Ownership, value: Decimal,
              loans: Sequence[tuple[Decimal, LoanOwnership]]) -> Decimal:
    return value * family_share(asset) - sum(
        (balance * loan_share(asset, liability) for balance, liability in loans), Decimal(0))


def selected_loan_share(asset: Ownership, liability: LoanOwnership,
                        member_ids: Sequence[UUID]) -> Decimal:
    selected = sum((o.share_pct for o in asset.owners if o.household_member_id in member_ids), Decimal(0)) / 100
    family = family_share(asset)
    return loan_share(asset, liability) * selected / family if family else Decimal(0)
