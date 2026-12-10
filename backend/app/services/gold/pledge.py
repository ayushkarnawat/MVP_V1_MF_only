"""Record a gold loan and its first balance without disposing of the holding."""
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import AssetLiability
from app.services.assets.liabilities import BalanceIn, add_balance
from app.services.gold.sale import active_gold


def pledge(db: Session, holding_id: UUID, *, amount: Decimal | None = None, on: date,
           lender: str | None = None) -> AssetLiability:
    balance = BalanceIn(as_on=on, outstanding=amount) if amount is not None else None
    if balance is not None and balance.outstanding <= 0:
        raise ValueError('Loan amount must be positive')
    with db.begin_nested():
        asset, detail = active_gold(db, holding_id)
        if detail.pledged:
            raise ValueError('Gold holding is already pledged')
        if asset.acquired_on is not None and on < asset.acquired_on:
            raise ValueError('Pledge cannot precede acquisition')
        loan = AssetLiability(asset_id=holding_id, kind='gold_loan', lender=lender,
                              original_amount=balance.outstanding if balance else None, start_date=on)
        db.add(loan)
        db.flush()
        if balance is not None:
            add_balance(db, loan.id, balance)
        detail.pledged = True
        db.flush()
    return loan


def set_pledged(db: Session, holding_id: UUID, *, pledged: bool, on: date) -> None:
    with db.begin_nested():
        _, detail = active_gold(db, holding_id)
        if pledged:
            if not detail.pledged:
                pledge(db, holding_id, on=on)
            return
        loans = list(db.scalars(select(AssetLiability).where(
            AssetLiability.asset_id == holding_id, AssetLiability.kind == 'gold_loan',
            AssetLiability.closed_on.is_(None)).with_for_update()))
        if any(loan.start_date is not None and on < loan.start_date for loan in loans):
            raise ValueError('Unpledge cannot precede the loan')
        for loan in loans:
            loan.closed_on = on
        detail.pledged = False
        db.flush()
