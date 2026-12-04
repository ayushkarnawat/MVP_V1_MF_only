import json
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from uuid import uuid4

import pytest

from app.models.enums import ImportStatus, PlanType, TransactionType as T
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.dashboard.holdings import _process_folio_lots
from app.services.dashboard.schemas import HoldingRow
from app.services.dashboard.xirr import calculate_dashboard_xirr, portfolio_cash_flows, portfolio_xirr
from app.services.import_.confirm_people import _write_tds
from app.services.import_.parser import NormalizedTransaction, parse_cas_pdf_bytes
from app.services.tax.lots import build_lots

DAY = date(2026, 7, 1)
END = date(2026, 12, 1)
FOLIO = uuid4()
SYNTHETIC = Path(__file__).resolve().parents[4] / 'Docs/CAS Files/synthetic'


def txn(kind, amount, *, on=DAY, folio=FOLIO, units='0', nav='0'):
    return Transaction(id=uuid4(), folio_id=folio, type=kind, date=on,
                       amount=D(amount), units=D(units), nav=D(nav))


def test_payout_plus_tds_is_gross_inflow():
    flows = portfolio_cash_flows([txn(T.TDS, '80'), txn(T.DIVIDEND_PAYOUT, '800')],
                                 D('0'), price_date=END)
    assert flows == [(DAY, D('880')), (END, D('0'))]


def test_tds_row_does_not_change_units(db_session):
    db, member, folio, imports = book(db_session)
    purchase = txn(T.PURCHASE, '1000', units='100', nav='10', folio=folio.id)
    tds = txn(T.TDS, '80', folio=folio.id)
    for row in (purchase, tds):
        row.import_id = imports[0].id
        db.add(row)
    db.flush()
    assert _process_folio_lots([purchase, tds]) == (D('100'), D('1000'), D('0'))
    lots = build_lots(db, member_id=member.id, as_of=END)
    assert [(lot.units, lot.cost) for lot in lots] == [(D('100'), D('1000'))]


def test_payout_without_tds_unchanged():
    assert portfolio_cash_flows([txn(T.DIVIDEND_PAYOUT, '800')], D('0'), price_date=END) == [
        (DAY, D('800')), (END, D('0'))]


def book(db):
    now = datetime(2026, 12, 1, tzinfo=timezone.utc)
    user = User(phone_number='+919000000681', created_at=now)
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Invented Investor', created_at=now)
    scheme = Scheme(name='Unifund Corporate Bond Fund', amc_name='Unifund', sebi_category='Debt')
    db.add_all([member, scheme])
    db.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='SYN-TDS')
    imports = [Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                      source_tab=source, uploaded_at=now) for source in ('cas', 'mfcentral')]
    db.add_all([folio, *imports])
    db.flush()
    return db, member, folio, imports


def test_tds_once_across_routes(db_session):
    db, member, folio, imports = book(db_session)
    norm = NormalizedTransaction(folio=folio.folio_number, amc='Unifund',
        scheme_name='Unifund Corporate Bond Fund', isin=None, amfi=None, scheme_type=None,
        txn_date=DAY, txn_type=T.DIVIDEND_PAYOUT, description='IDCW', amount=D('800'),
        units=D('0'), nav=D('0'), tds=D('80'))
    payout = txn(T.DIVIDEND_PAYOUT, '800', folio=folio.id)
    purchase = txn(T.PURCHASE, '1000', on=date(2025, 7, 1), folio=folio.id, units='100', nav='10')
    for row in (payout, purchase):
        row.import_id = imports[0].id
        db.add(row)
    db.flush()
    _write_tds(db, folio, norm, imports[0])
    _write_tds(db, folio, replace(norm, route='mfcentral', external_ref='synthetic-ref'), imports[1])
    db.flush()
    assert db.query(Transaction).filter_by(type=T.TDS).count() == 1
    rows = db.query(Transaction).order_by(Transaction.date).all()
    assert sum((amount for _, amount in portfolio_cash_flows(rows, D('0'), price_date=DAY)
                if amount > 0), D('0')) == D('880')
    holding = HoldingRow(scheme_id=str(folio.scheme_id), scheme_name='Unifund Corporate Bond Fund',
        amc_name='Unifund', household_member_id=str(member.id), household_member_name=member.name,
        plan_type=PlanType.DIRECT, units_held='100', average_nav='10', current_nav='0',
        current_nav_date=END, amount_invested='1000', current_value='0', current_profit_total='-1000',
        realized_gain='0', unrealized_gain='-1000', today_gain='0')
    result = calculate_dashboard_xirr(db, [member.id], [holding])
    assert D(result.current_holdings_since_purchase) == D('-0.12')
    assert D(result.lifetime_since_purchase) == D('-0.12')
    assert D(result.lifetime_xirr) == pytest.approx(
        portfolio_xirr(rows, D('0'), price_date=END), abs=D('0.000001'))


def test_xirr_known_answer_with_tds():
    rows = [txn(T.PURCHASE, '1000', on=date(2025, 7, 1)),
            txn(T.DIVIDEND_PAYOUT, '800'), txn(T.TDS, '80')]
    assert portfolio_xirr(rows, D('220'), price_date=DAY) == pytest.approx(D('0.1'), abs=D('0.000001'))


def test_tds_matches_only_its_folio_and_date_and_is_added_once():
    rows = [txn(T.TDS, '80'), txn(T.TDS, '900', folio=uuid4()),
            txn(T.TDS, '700', on=date(2026, 6, 30)),
            txn(T.DIVIDEND_PAYOUT, '500'), txn(T.DIVIDEND_PAYOUT, '300')]
    assert portfolio_cash_flows(rows, D('0'), price_date=END) == [
        (DAY, D('580')), (DAY, D('300')), (END, D('0'))]


def test_d3_fixture_net_payouts_plus_tds_match_truth():
    truth = json.loads((SYNTHETIC / 'truth.json').read_text(encoding='utf-8'))
    expected = truth['d3_idcw_tds_1yr.pdf']['expected']['expected_gross_inflows']
    parsed = parse_cas_pdf_bytes((SYNTHETIC / 'pdfs/debt/d3_idcw_tds_1yr.pdf').read_bytes(), 'MF@123')
    rows = [txn(row.txn_type, str(row.amount), on=row.txn_date) for row in parsed.transactions]
    for answer in expected:
        day = date.fromisoformat(answer['date'])
        payout = next(row for row in rows if row.date == day and row.type == T.DIVIDEND_PAYOUT)
        assert payout.amount == D(answer['net'])
    flows = portfolio_cash_flows(rows, D('0'), price_date=END)
    assert flows[:-1] == [(date.fromisoformat(row['date']), D(row['gross'])) for row in expected]
