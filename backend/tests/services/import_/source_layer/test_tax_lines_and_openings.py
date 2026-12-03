"""T7/T8: enrich matched tax data without changing the opening rule."""

from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import TransactionOrigin, TransactionType
from app.models.folio import Folio
from app.models.transaction import Transaction
from app.services.import_ import confirm_people, file_storage
from tests.services.import_.source_layer.builders import cas_statement, make_member, upload


@pytest.fixture(autouse=True)
def isolate_cas_file_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)


def statement(end, *, route="cas", day=5):
    result = cas_statement(start=date(2026, 4, 1), end=end, rows=[(date(2026, 5, day), "10")])
    result.file_type = "MFCENTRAL" if route == "mfcentral" else "CAMS"
    result.transactions[0].route = route
    return result


@pytest.mark.parametrize("mode", ["count", "balance", "ref", "near"])
@pytest.mark.parametrize("route", ["cas", "mfcentral"])
def test_matched_row_gains_stamp_duty_from_either_route(db_session, mode, route):
    member = make_member(db_session)
    first = statement(date(2026, 6, 30))
    if mode == "ref":
        first.transactions[0].external_ref = "opaque-id"
    if mode == "balance":
        first.transactions[0].balance = Decimal("10")
    upload(db_session, member, first)
    later = statement(date(2026, 7, 31), route=route, day=6 if mode == "near" else 5)
    later.transactions[0].stamp_duty = Decimal("0.25")
    later.transactions[0].external_ref = "opaque-id" if mode == "ref" else None
    later.transactions[0].balance = Decimal("10") if mode == "balance" else None
    assert upload(db_session, member, later).added == 0
    assert db_session.query(Transaction).one().stamp_duty == Decimal("0.25")


@pytest.mark.parametrize("incoming", [None, Decimal("0.10")])
def test_matched_row_never_loses_stamp_duty(db_session, incoming):
    member = make_member(db_session)
    first = statement(date(2026, 6, 30))
    first.transactions[0].stamp_duty = Decimal("0.25")
    upload(db_session, member, first)
    later = statement(date(2026, 7, 31), route="mfcentral")
    later.transactions[0].stamp_duty = incoming
    upload(db_session, member, later)
    assert db_session.query(Transaction).one().stamp_duty == Decimal("0.25")


def test_embedded_tds_is_stored_as_a_separate_zero_unit_transaction(db_session):
    member = make_member(db_session)
    result = statement(date(2026, 6, 30), route="mfcentral")
    result.transactions[0].tds = Decimal("12.00")
    assert upload(db_session, member, result).added == 1
    purchase = db_session.query(Transaction).filter_by(type=TransactionType.PURCHASE).one()
    tds = db_session.query(Transaction).filter_by(type=TransactionType.TDS).one()
    assert (tds.amount, tds.units, tds.nav) == (Decimal("12.00"), Decimal("0.000"), Decimal("0.0000"))
    assert (tds.folio_id, tds.date, tds.import_id) == (purchase.folio_id, purchase.date, purchase.import_id)
    assert db_session.query(Transaction).count() == 2


def test_pull_start_date_makes_the_opening_lot_of_the_earlier_start(db_session):
    member = make_member(db_session)
    upload(db_session, member, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30),
                                           open_units="10", cost="500"))
    assert db_session.query(Transaction).filter_by(origin=TransactionOrigin.CAS_OPENING).count() == 1
    pull = cas_statement(start=date(2018, 1, 1), end=date(2026, 7, 31), rows=[(date(2019, 5, 1), "10")])
    pull.file_type = "MFCENTRAL"
    pull.transactions[0].route = "mfcentral"
    upload(db_session, member, pull)
    assert db_session.query(Transaction).filter_by(origin=TransactionOrigin.CAS_OPENING).count() == 0
    assert sum((txn.units for txn in db_session.query(Transaction)), Decimal("0")) == pull.schemes[0].close_units


def test_opening_lot_is_never_matched_to_a_real_row(db_session):
    member = make_member(db_session)
    upload(db_session, member, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30),
                                           open_units="10", cost="500"))
    folio = db_session.query(Folio).one()
    pull = cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=[(date(2026, 4, 1), "10")])
    pull.transactions[0].route = "mfcentral"
    match = confirm_people._match_rows(db_session, folio.id, pull.transactions, dry_run=True)
    assert len(match.inserts) == 1 and not match.matched


def test_orphan_stamp_duty_line_is_still_dropped_as_today():
    from app.services.import_.parser import _attach_stamp_duty

    rows = []
    _attach_stamp_duty(rows, [(date(2026, 5, 5), Decimal("0.25"))])
    assert rows == []
