from datetime import date, datetime, timezone
from decimal import Decimal as D
import importlib.util
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.models.enums import TransactionType as T, ImportStatus
from app.models.user import User, HouseholdMember
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme, NavHistory
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.tax.lots import build_lots, realised_sales, income_lines, exemption_used_this_year
from app.services.tax.grandfather import grandfather_nav, missing_grandfather_navs
from app.services.tax.rules import rule_for
from app.services.tax.classes import TaxClass


@pytest.fixture
def book(db_session):
    db = db_session
    user = User(phone_number='+919000000101', created_at=datetime.now(timezone.utc))
    db.add(user); db.flush()
    member = HouseholdMember(user_id=user.id, name='Invented Person', created_at=datetime.now(timezone.utc))
    scheme = Scheme(amfi_code='123456', name='Alpha', amc_name='Alpha AMC', sebi_category='Equity Scheme - Flexi Cap')
    db.add_all([member, scheme]); db.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='SYN-101')
    imports = [Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, source_tab=source,
                      uploaded_at=datetime.now(timezone.utc)) for source in ('cas', 'mfcentral')]
    db.add_all([folio, *imports]); db.flush()
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('lot_test_seed', path)
    seed = importlib.util.module_from_spec(spec); spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection())); seed.upgrade()

    def add(kind, on, units, nav='0', amount=None, *, links=(0,), description=None):
        txn = Transaction(id=uuid4(), folio_id=folio.id, import_id=imports[links[0]].id,
                          type=kind, date=date.fromisoformat(on), units=D(units), nav=D(nav),
                          amount=D(amount) if amount is not None else D(units) * D(nav),
                          raw_description=description)
        db.add(txn); db.flush()
        for i in links:
            db.add(TransactionImport(transaction_id=txn.id, transaction_date=txn.date, import_id=imports[i].id))
        db.flush()
        return txn
    return db, member, scheme, folio, imports, add


@pytest.mark.parametrize('links', [(0,), (1,), (0, 1)])
def test_lots_same_cas_mfc_mixed(book, links):
    db, member, scheme, folio, imports, add = book
    add(T.PURCHASE, '2024-04-01', '100', '100', links=links)
    add(T.PURCHASE_SIP, '2025-04-01', '100', '120', links=links)
    add(T.PURCHASE, '2027-01-01', '10', '140')
    lots = build_lots(db, member_id=member.id, as_of=date(2026, 12, 1))
    assert [(l.purchase_date, l.units, l.cost, l.term) for l in lots] == [
        (date(2024, 4, 1), D('100'), D('10000'), 'long'),
        (date(2025, 4, 1), D('100'), D('12000'), 'long')]
    assert set(lots[0].source_import_ids) == {imports[i].id for i in links}
    assert lots[0].rule_version == 'v2026.1'
    assert lots[0].long_term_on == date(2025, 4, 2)
    assert build_lots(db, member_id=uuid4(), as_of=date(2026, 12, 1)) == []
    assert build_lots(db, member_id=member.id, scheme_id=uuid4(), as_of=date(2026, 12, 1)) == []


def test_opening_cost_unknown_and_replaced_history(book):
    db, member, scheme, folio, imports, add = book
    opening = add(T.OPENING_BALANCE, '2024-04-01', '100', '90')
    add(T.REDEMPTION, '2026-09-01', '40', '150')
    lot = build_lots(db, member_id=member.id, as_of=date(2026, 12, 1))[0]
    assert (lot.purchase_date, lot.cost, lot.cost_known, lot.term) == (None, D('5400'), False, 'unknown')
    sale = realised_sales(db, member_ids=[member.id], from_date=date(2026, 4, 1), to_date=date(2026, 12, 1))[0]
    assert sale.parts[0].gain is None
    db.delete(opening); db.flush()
    add(T.PURCHASE, '2019-05-06', '100', '90', links=(1,))
    assert build_lots(db, member_id=member.id, as_of=date(2026, 12, 1))[0].purchase_date == date(2019, 5, 6)


def test_realised_income_and_exemption(book):
    db, member, scheme, folio, imports, add = book
    add(T.PURCHASE, '2024-04-01', '100', '100')
    add(T.PURCHASE, '2025-04-01', '100', '120')
    sold = add(T.REDEMPTION, '2026-06-02', '150', '130')
    add(T.DIVIDEND_PAYOUT, '2026-07-01', '0', amount='800')
    add(T.TDS, '2026-07-01', '0', amount='80')
    sales = realised_sales(db, member_ids=[member.id], from_date=date(2026, 6, 2), to_date=date(2026, 6, 2))
    assert len(sales) == 1 and sales[0].sale_txn_id == sold.id
    assert [p.gain for p in sales[0].parts] == [D('3000'), D('500')]
    assert sales[0].stt == D('0.19500')
    assert exemption_used_this_year(db, member.id, date(2026, 12, 1)) == D('3500')
    assert [(l.kind, l.amount) for l in income_lines(db, member_ids=[member.id], from_date=date(2026, 7, 1), to_date=date(2026, 7, 1))] == [('idcw_payout', D('800')), ('tds', D('80'))]
    assert realised_sales(db, member_ids=[], from_date=date(2026, 4, 1), to_date=date(2026, 12, 1)) == []


def test_old_sales_consume_fifo_without_requesting_unsupported_rules(book):
    db, member, scheme, folio, imports, add = book
    add(T.PURCHASE, '2020-04-01', '100', '100')
    add(T.REDEMPTION, '2025-06-01', '40', '150')
    add(T.REDEMPTION, '2026-06-01', '10', '150')
    assert build_lots(db, member_id=member.id, as_of=date(2026, 12, 1))[0].units == D('50')
    sales = realised_sales(db, member_ids=[member.id], from_date=date(2026, 4, 1), to_date=date(2026, 12, 1))
    assert len(sales) == 1 and sales[0].parts[0].gain == D('500')


def test_gift_does_not_invent_donor_cost_or_date(book):
    db, member, scheme, folio, imports, add = book
    add(T.GIFT_IN, '2025-01-01', '100', '100')
    lot = build_lots(db, member_id=member.id, as_of=date(2026, 12, 1))[0]
    assert (lot.cost_known, lot.purchase_date, lot.term) == (False, None, 'unknown')


def test_grandfather_nav_window_and_missing(book):
    db, member, scheme, folio, imports, add = book
    add(T.PURCHASE, '2017-01-01', '100', '150')
    rule = rule_for(db, TaxClass.EQUITY_ORIENTED, date(2026, 12, 1))
    assert missing_grandfather_navs(db) == [scheme.id]
    db.add(NavHistory(scheme_id=scheme.id, date=date(2018, 1, 23), nav=D('160'))); db.flush()
    assert grandfather_nav(db, scheme.id, rule) is None
    db.add(NavHistory(scheme_id=scheme.id, date=date(2018, 1, 24), nav=D('170'))); db.flush()
    assert grandfather_nav(db, scheme.id, rule) == D('170')
    db.add(NavHistory(scheme_id=scheme.id, date=date(2018, 1, 31), nav=D('180')))
    db.add(NavHistory(scheme_id=scheme.id, date=date(2018, 2, 1), nav=D('999'))); db.flush()
    assert grandfather_nav(db, scheme.id, rule) == D('180')
    assert missing_grandfather_navs(db) == []
    assert build_lots(db, member_id=member.id, as_of=date(2026, 12, 1))[0].grandfathered_cost == D('18000')


def test_merger_across_schemes_survives_scheme_filter(book):
    db, member, scheme, folio, imports, add = book
    other = Scheme(amfi_code='123457', name='Beacon', amc_name='Alpha AMC', sebi_category='Equity Scheme - Flexi Cap')
    db.add(other); db.flush()
    dest = Folio(household_member_id=member.id, scheme_id=other.id, folio_number='SYN-102')
    db.add(dest); db.flush()
    add(T.PURCHASE, '2022-04-01', '100', '100')
    add(T.SWITCH_OUT, '2026-06-01', '100', '150', description='merger')
    incoming = Transaction(folio_id=dest.id, import_id=imports[0].id, type=T.SWITCH_IN,
                           date=date(2026, 6, 1), units=D('80'), nav=D('187.5'), amount=D('15000'), raw_description='merger')
    db.add(incoming); db.flush()
    lot = build_lots(db, member_id=member.id, scheme_id=other.id, as_of=date(2026, 12, 1))[0]
    assert (lot.units, lot.cost, lot.purchase_date) == (D('80'), D('10000'), date(2022, 4, 1))
    assert realised_sales(db, member_ids=[member.id], from_date=date(2026, 4, 1), to_date=date(2026, 12, 1)) == []


@pytest.mark.parametrize('same_scheme', [True, False])
def test_grandfather_value_carries_original_units_and_scheme(book, same_scheme):
    db, member, scheme, folio, imports, add = book
    other = scheme
    dest = folio
    if not same_scheme:
        other = Scheme(name='Merged', amc_name='Alpha AMC', sebi_category=scheme.sebi_category)
        db.add(other); db.flush()
        dest = Folio(household_member_id=member.id, scheme_id=other.id, folio_number='SYN-GF')
        db.add(dest); db.flush()
        db.add(NavHistory(scheme_id=other.id, date=date(2018, 1, 31), nav=D('999')))
    db.add(NavHistory(scheme_id=scheme.id, date=date(2018, 1, 31), nav=D('150')))
    add(T.PURCHASE, '2017-01-01', '100', '100')
    add(T.SWITCH_OUT, '2020-06-01', '100', '200', description='face value merger')
    db.add(Transaction(folio_id=dest.id, import_id=imports[0].id, date=date(2020, 6, 1),
        type=T.SWITCH_IN, units=D('200'), nav=D('100'), amount=D('20000'), raw_description='face value merger'))
    db.flush()
    lot = build_lots(db, member_id=member.id, scheme_id=other.id, as_of=date(2026, 5, 1))[0]
    assert lot.grandfathered_cost == D('15000')
    db.add(Transaction(folio_id=dest.id, import_id=imports[0].id, date=date(2026, 6, 1),
        type=T.REDEMPTION, units=D('50'), nav=D('120'), amount=D('6000')))
    db.flush()
    part = realised_sales(db, member_ids=[member.id], from_date=date(2026, 4, 1), to_date=date(2026, 12, 1))[0].parts[0]
    assert (part.grandfathered_value, part.gain) == (D('3750'), D('2250'))
    assert build_lots(db, member_id=member.id, scheme_id=other.id, as_of=date(2026, 12, 1))[0].grandfathered_cost == D('11250')


def test_check_grandfather_script_fetch_is_explicit(book, monkeypatch):
    from scripts import check_grandfather_navs
    db, member, scheme, folio, imports, add = book
    add(T.PURCHASE, '2017-01-01', '100', '150')
    called = []

    async def warm(session, schemes, *, fresh_ids):
        called.append(([s.id for s in schemes], fresh_ids))
        session.add(NavHistory(scheme_id=scheme.id, date=date(2018, 1, 31), nav=D('180')))
        session.flush()
        return 1, 0

    monkeypatch.setattr(check_grandfather_navs, 'warm_nav_history', warm)
    assert check_grandfather_navs.run(db, fetch=False) == [scheme.id]
    assert not called
    assert check_grandfather_navs.run(db, fetch=True) == []
    assert called == [([scheme.id], set())]
