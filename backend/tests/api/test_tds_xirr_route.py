from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import TransactionType
from app.models.folio import Folio
from app.models.transaction import Transaction
from app.services.dashboard.schemas import HoldingRow
from app.services.dashboard.xirr import calculate_dashboard_xirr, portfolio_cash_flows
from tests.api.debt_fixture import FIXED_NOW, SCHEME_IDS, build_debt_fixture, uid


def test_tds_changes_holdings_route_xirr_and_matches_service():
    runtime = build_debt_fixture()
    try:
        member_id = runtime.household.asha_id
        path = f'/household-members/{member_id}/holdings'
        with Session(runtime.base.engine) as db:
            tds = db.scalar(select(Transaction).where(Transaction.id == uid('debt-wire-tds')))
            payout = db.scalar(select(Transaction).where(Transaction.id == uid('debt-wire-dividend')))
            assert tds is not None and payout is not None
            assert tds.type == TransactionType.TDS
            assert payout.type == TransactionType.DIVIDEND_PAYOUT
            assert tds.folio_id == payout.folio_id and tds.date == payout.date
            assert db.get(Folio, tds.folio_id).scheme_id == SCHEME_IDS['liquid']
            assert portfolio_cash_flows([payout, tds], Decimal('0'), price_date=FIXED_NOW.date())[0] == (
                payout.date, Decimal('880'))

        gross_response = runtime.client.get(path)
        assert gross_response.status_code == 200
        gross = gross_response.json()
        holdings = [HoldingRow.model_validate(row) for row in gross['holdings']]
        with Session(runtime.base.engine) as db:
            expected = calculate_dashboard_xirr(db, [member_id], holdings)
            assert gross['lifetime_xirr'] == expected.lifetime_xirr
            assert gross['current_holdings_xirr'] == expected.current_holdings_xirr
            db.delete(db.scalar(select(Transaction).where(Transaction.id == uid('debt-wire-tds'))))
            db.commit()

        net_response = runtime.client.get(path)
        assert net_response.status_code == 200
        net = net_response.json()
        assert net['holdings'] == gross['holdings']
        with Session(runtime.base.engine) as db:
            expected = calculate_dashboard_xirr(db, [member_id], holdings)
            assert net['lifetime_xirr'] == expected.lifetime_xirr
            assert net['current_holdings_xirr'] == expected.current_holdings_xirr
        for key in ('lifetime_xirr', 'current_holdings_xirr'):
            assert gross[key] is not None and net[key] is not None
            assert Decimal(gross[key]) > Decimal(net[key])
    finally:
        runtime.close()
