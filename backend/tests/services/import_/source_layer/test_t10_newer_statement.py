"""T10: quiet months advance coverage without duplicating transactions."""

import uuid
from datetime import date

import pytest

from app.models.imports import Import
from app.models.transaction import Transaction
from app.services.import_ import file_storage
from app.services.import_.confirm_people import AlreadyImportedError
from tests.services.import_.source_layer.builders import cas_statement, make_member, upload

ROWS = [(date(2026, 5, 1), "10", "10")]


@pytest.fixture(autouse=True)
def isolate_cas_file_storage(tmp_path, monkeypatch):
    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)


def test_newer_statement_with_nothing_new_confirms_with_zero_rows(db_session):
    me = make_member(db_session, "Rahul")
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))
    second = upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=ROWS))
    assert second.added == 0 and second.skipped == 1
    rec = db_session.get(Import, uuid.UUID(second.import_id))
    assert rec.statement_to_date == date(2026, 7, 31) and rec.new_transactions_count == 0
    from app.services.import_.coverage import latest_statement_end

    assert latest_statement_end(db_session, me.id) == date(2026, 7, 31)


def test_same_file_twice_is_still_already_imported(db_session):
    me = make_member(db_session, "Rahul")
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))


def test_an_older_end_date_is_already_imported(db_session):
    me = make_member(db_session, "Rahul")
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=ROWS))
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))


def test_unreadable_end_date_keeps_todays_refusal(db_session):
    me = make_member(db_session, "Rahul")
    first = cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS)
    first.statement_to = None
    upload(db_session, me, first)
    again = cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS)
    again.statement_to = None
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, again)


def test_zero_row_confirm_still_writes_no_transactions(db_session):
    me = make_member(db_session, "Rahul")
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=ROWS))
    upload(db_session, me, cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=ROWS))
    assert db_session.query(Transaction).count() == 1
