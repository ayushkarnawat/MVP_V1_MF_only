from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest

from app.models.enums import ImportStatus, TransactionType as T
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.import_.confirm_people import _write_tds
from app.services.import_.new_funds import find_new_funds
from app.services.import_.parser import NormalizedTransaction, _normalize_cas_data
from tests.services.import_.source_layer.builders import make_member
from tests.services.import_.test_parser import _data, _scheme, _t


def test_cas_tds_line_becomes_row():
    result = _normalize_cas_data(_data(_scheme('Alpha', 'INF1', [
        _t('2026-05-05', 'TDS', '-80', None, None, 'TDS_TAX')], close='0')))
    assert [(t.txn_type, t.amount, t.units, t.nav) for t in result.transactions] == [
        (T.TDS, D('80.00'), D('0.000'), D('0.0000'))]
    assert not any('Skipped transaction' in warning for warning in result.parse_warnings)


@pytest.fixture
def book(db_session):
    db = db_session
    member = make_member(db)
    scheme = Scheme(amfi_code='900001', isin='INF1', name='Alpha', amc_name='Alpha AMC',
                    sebi_category='Equity Scheme - Flexi Cap Fund')
    db.add(scheme); db.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='1001/1')
    imports = [Import(household_member_id=member.id, status=ImportStatus.CONFIRMED,
                      source_tab=route, uploaded_at=datetime.now(timezone.utc)) for route in ('cas', 'mfcentral')]
    db.add_all([folio, *imports]); db.flush()
    norm = NormalizedTransaction(folio=folio.folio_number, amc=scheme.amc_name, scheme_name=scheme.name,
        isin=scheme.isin, amfi=scheme.amfi_code, scheme_type=None, txn_date=date(2026, 5, 5),
        txn_type=T.DIVIDEND_PAYOUT, description='IDCW', amount=D('800'), units=D('0'), nav=D('0'), tds=D('80'))
    return db, folio, imports, norm


@pytest.mark.parametrize('reverse', [False, True])
def test_tds_once_across_routes(book, reverse):
    db, folio, imports, norm = book
    first, second = imports[::-1] if reverse else imports
    _write_tds(db, folio, norm, first)
    _write_tds(db, folio, replace(norm, external_ref='mfc-ref', route='mfcentral'), second)
    _write_tds(db, folio, norm, second)
    db.flush()
    row = db.query(Transaction).one()
    assert (row.type, row.amount, row.units, row.nav) == (T.TDS, D('80'), D('0'), D('0'))
    assert {link.import_id for link in db.query(TransactionImport)} == {i.id for i in imports}
    assert find_new_funds(db, first.id, first.household_member_id) == []


def test_tds_missing_zero_and_explicit_row_are_not_duplicated(book):
    db, folio, imports, norm = book
    for value in (None, D('0')):
        _write_tds(db, folio, replace(norm, tds=value), imports[0])
    assert db.query(Transaction).count() == 0
    db.add(Transaction(folio_id=folio.id, import_id=imports[0].id, type=T.TDS,
        date=norm.txn_date, amount=D('80'), units=D('0'), nav=D('0')))
    db.flush()
    _write_tds(db, folio, norm, imports[0]); db.flush()
    assert db.query(Transaction).count() == db.query(TransactionImport).count() == 1


def test_backfill_idempotent_and_dry_run(book):
    from scripts import backfill_tds
    db, folio, imports, norm = book
    raw = {'folios': [{'folio': '1001 / 1', 'amc': norm.amc, 'schemes': [
        {'scheme': norm.scheme_name, 'isin': norm.isin, 'transactions': [
            {'date': '2026-05-05', 'type': 'TDS_TAX', 'amount': '-80', 'units': None, 'nav': None}]}]}]}
    for imp in imports:
        imp.raw_parser_output = raw
    db.flush()
    preview = backfill_tds.run(db, dry_run=True)
    assert (preview.imports_read, preview.rows_added, preview.rows_linked) == (2, 1, 1)
    assert db.query(Transaction).count() == db.query(TransactionImport).count() == 0
    assert [backfill_tds.run(db, dry_run=False).rows_added for _ in range(2)] == [1, 0]
    assert db.query(Transaction).one().amount == D('80')
    assert db.query(TransactionImport).count() == 2


@pytest.mark.parametrize('embedded_first', [False, True])
def test_confirm_explicit_and_embedded_tds_share_one_row(book, monkeypatch, embedded_first):
    from types import SimpleNamespace
    from app.services.import_ import confirm_people
    db, folio, imports, norm = book
    monkeypatch.setattr(confirm_people, '_folio_for', lambda *args, **kwargs: folio)
    explicit = replace(norm, txn_type=T.TDS, amount=D('80'), tds=None)
    rows = [norm, explicit] if embedded_first else [explicit, norm]
    member = SimpleNamespace(id=imports[0].household_member_id)
    scheme = SimpleNamespace(key=norm.key)
    confirm_people._write_person_rows(db, member, imports[0], [scheme], rows, {},
        previews={'alpha': None}, key_to_temp={norm.key: 'alpha'})
    db.flush()
    assert db.query(Transaction).filter_by(type=T.TDS).count() == 1
    assert db.query(Transaction).filter_by(type=T.DIVIDEND_PAYOUT).count() == 1
    assert db.query(TransactionImport).count() == 2


@pytest.mark.parametrize('mfc_first', [False, True])
def test_confirm_cas_and_mfc_link_the_same_tds(book, monkeypatch, mfc_first):
    from types import SimpleNamespace
    from app.services.import_ import confirm_people
    db, folio, imports, norm = book
    monkeypatch.setattr(confirm_people, '_folio_for', lambda *args, **kwargs: folio)
    explicit = replace(norm, txn_type=T.TDS, amount=D('80'), tds=None)
    member = SimpleNamespace(id=imports[0].household_member_id)
    scheme = SimpleNamespace(key=norm.key)
    routes = [(imports[0], explicit), (imports[1], replace(norm, route='mfcentral', external_ref='mfc-ref'))]
    for imp, row in routes[::-1] if mfc_first else routes:
        confirm_people._write_person_rows(db, member, imp, [scheme], [row], {},
            previews={'alpha': None}, key_to_temp={norm.key: 'alpha'})
    db.flush()
    tds = db.query(Transaction).filter_by(type=T.TDS).one()
    assert db.query(TransactionImport).filter_by(transaction_id=tds.id).count() == 2
