"""Record a gold loan and its first balance without disposing of the holding."""
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.assets import AssetLiability
from app.services.assets.liabilities import BalanceIn, add_balance
from app.services.gold.sale import active_gold


def pledge(db: Session, holding_id: UUID, *, amount: Decimal, on: date,
           lender: str | None = None) -> AssetLiability:
    balance = BalanceIn(as_on=on, outstanding=amount)
    if balance.outstanding <= 0:
        raise ValueError('Loan amount must be positive')
    with db.begin_nested():
        asset, detail = active_gold(db, holding_id)
        if detail.pledged:
            raise ValueError('Gold holding is already pledged')
        if asset.acquired_on is not None and on < asset.acquired_on:
            raise ValueError('Pledge cannot precede acquisition')
        loan = AssetLiability(asset_id=holding_id, kind='gold_loan', lender=lender,
                              original_amount=balance.outstanding, start_date=on)
        db.add(loan)
        db.flush()
        add_balance(db, loan.id, balance)
        detail.pledged = True
        db.flush()
    return loan
