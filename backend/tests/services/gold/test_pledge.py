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
