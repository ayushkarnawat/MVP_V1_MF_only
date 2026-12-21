from datetime import date
from decimal import Decimal as D

import pytest

from app.models.assets import AssetLiability
from app.services.assets.liabilities import latest_balance
from app.services.gold import pledge


def test_pledge_creates_gold_loan_liability_and_flags_holding(db_session, gold):
    asset, detail, _ = gold
    loan = pledge.pledge(db_session, asset.id, amount=D('25000'), on=date(2022, 1, 1), lender='Test lender')
    assert db_session.get(AssetLiability, loan.id).kind == 'gold_loan'
    assert loan.original_amount == D('25000') and loan.asset_id == asset.id
    assert latest_balance(db_session, loan.id).outstanding == D('25000')
    assert detail.pledged is True and asset.status == 'active'
    with pytest.raises(ValueError, match='pledged'):
        pledge.pledge(db_session, asset.id, amount=D('1'), on=date(2022, 1, 1))


def test_patch_style_pledge_keeps_unknown_amount_and_is_idempotent(db_session, gold):
    from sqlalchemy import select
    from app.models.assets import LiabilityBalance
    asset, detail, _ = gold
    day = date(2022, 1, 1)
    pledge.set_pledged(db_session, asset.id, pledged=True, on=day)
    pledge.set_pledged(db_session, asset.id, pledged=True, on=day)
    loans = list(db_session.scalars(select(AssetLiability).where(AssetLiability.asset_id == asset.id)))
    assert len(loans) == 1 and detail.pledged is True
    assert loans[0].original_amount is None
    assert db_session.scalar(select(LiabilityBalance.id)) is None
    pledge.set_pledged(db_session, asset.id, pledged=False, on=date(2022, 1, 2))
    assert loans[0].closed_on == date(2022, 1, 2) and detail.pledged is False


def test_unpledge_closes_existing_loan_and_preserves_balance_history(db_session, gold):
    asset, detail, _ = gold
    loan = pledge.pledge(db_session, asset.id, amount=D('25000'), on=date(2022, 1, 1))
    balance = latest_balance(db_session, loan.id)
    pledge.set_pledged(db_session, asset.id, pledged=False, on=date(2022, 2, 1))
    db_session.expire_all()
    assert db_session.get(AssetLiability, loan.id).closed_on == date(2022, 2, 1)
    assert latest_balance(db_session, loan.id).id == balance.id
    assert balance.outstanding == D('25000') and detail.pledged is False
