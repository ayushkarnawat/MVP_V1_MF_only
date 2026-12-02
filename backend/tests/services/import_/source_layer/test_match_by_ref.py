"""T2 and T3: stable IDs precede key matching and genuine twins survive."""

import copy
import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.import_ import file_storage
from app.services.import_.confirm_people import AlreadyImportedError
from app.models.enums import TransactionType
from tests.services.import_.source_layer.builders import cas_statement, make_member, upload
from tests.services.import_.source_layer.mfc_mock import mfc_result


@pytest.fixture(autouse=True)
def isolate_cas_file_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)


def payload():
    path = Path(__file__).resolve().parents[3] / "fixtures" / "mfcentral" / "detailed_alpha_oct.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_row_with_a_known_ref_matches_even_if_the_value_is_restated(db_session):
    me = make_member(db_session)
    first = payload()
    upload(db_session, me, mfc_result(first))
    again = copy.deepcopy(first)
    again["toDate"] = "2026-11-30"
    again["folios"][0]["schemes"][0]["transactions"][0]["trxnUnits"] = "10.001"
    result = upload(db_session, me, mfc_result(again))
    assert result.added == 0 and result.skipped == 1
    assert db_session.query(Transaction).one().units == Decimal("10.000")
    assert db_session.query(TransactionImport).count() == 2


def test_cas_row_gains_the_ref_when_an_mfc_row_matches_it_by_key(db_session):
    me = make_member(db_session)
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30),
                                       rows=[(date(2026, 5, 1), "10", "10")]))
    result = upload(db_session, me, mfc_result(payload()))
    assert result.added == 0 and result.skipped == 1
    saved = db_session.query(Transaction).one()
    assert saved.external_ref == "ALPHA|1001/1|U1"
    third = payload()
    third["toDate"] = "2026-11-30"
    third["folios"][0]["schemes"][0]["transactions"][0]["trxnUnits"] = "10.001"
    assert upload(db_session, me, mfc_result(third)).added == 0
    assert db_session.query(Transaction).count() == 1
    assert db_session.query(TransactionImport).count() == 3


def test_two_equal_sip_instalments_on_one_day_are_counted_not_merged(db_session):
    me = make_member(db_session)
    first = payload()
    scheme = first["folios"][0]["schemes"][0]
    scheme["transactions"][0]["trxnType"] = "purchase_sip"
    scheme["transactions"].append({**scheme["transactions"][0], "userTrxnNo": "U2"})
    scheme["closingBalance"] = "20.0008"
    assert upload(db_session, me, mfc_result(first)).added == 2
    assert sorted(t.occurrence for t in db_session.query(Transaction).all()) == [1, 2]
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, mfc_result(first))
    cas = cas_statement(start=date(2026, 4, 1), end=date(2026, 11, 30), rows=[
        (date(2026, 5, 1), "10", "10"), (date(2026, 5, 1), "10", "20"),
    ])
    for row in cas.transactions:
        row.txn_type = TransactionType.PURCHASE_SIP
    result = upload(db_session, me, cas)
    assert result.added == 0 and result.skipped == 2
    assert db_session.query(TransactionImport).count() == 4
    assert sorted(t.balance_units for t in db_session.query(Transaction).all()) == [Decimal("10"), Decimal("20")]


def test_same_ref_never_inserted_twice_in_one_folio(db_session):
    me = make_member(db_session)
    first = payload()
    rows = first["folios"][0]["schemes"][0]["transactions"]
    rows.append(copy.deepcopy(rows[0]))
    result = upload(db_session, me, mfc_result(first))
    assert result.added == 1 and result.skipped == 1
    assert db_session.query(Transaction).count() == 1
    assert db_session.query(TransactionImport).count() == 1


def test_a_different_non_null_ref_does_not_consume_a_saved_twin(db_session):
    me = make_member(db_session)
    first = payload()
    upload(db_session, me, mfc_result(first))
    second = copy.deepcopy(first)
    second["toDate"] = "2026-11-30"
    rows = second["folios"][0]["schemes"][0]["transactions"]
    rows.append({**rows[0], "userTrxnNo": "U2"})
    result = upload(db_session, me, mfc_result(second))
    assert result.added == 1 and result.skipped == 1
    saved = db_session.query(Transaction).all()
    assert sorted(t.occurrence for t in saved) == [1, 2]
    assert {t.external_ref for t in saved} == {"ALPHA|1001/1|U1", "ALPHA|1001/1|U2"}
