"""Facts-only statements retain their own dated support."""

import uuid
from datetime import date

import pytest

from app.models.folio import Folio
from app.models.imports import Import
from app.models.folio_fact import FolioFactHistory
from app.models.transaction import Transaction
from app.services.import_ import file_storage
from app.services.import_.confirm_people import AlreadyImportedError
from app.services.import_.coverage import coverage_for_member, latest_statement_end
from app.services.import_.facts import FactDraft, fact_history, read_facts, rollback_import_facts
from tests.services.import_.source_layer.builders import as_route, cas_statement, make_member, upload


@pytest.fixture(autouse=True)
def storage(tmp_path, monkeypatch):
    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)


def statement(end, facts):
    result = cas_statement(start=date(2026, 4, 1), end=end,
                           rows=[(date(2026, 5, 1), "10", "10")])
    result.schemes[0].facts = {key: FactDraft(key, value, "known", None) for key, value in facts.items()}
    return result


@pytest.mark.parametrize("registered", [True, False])
def test_newer_mfc_then_older_cas_saves_names_with_cas_provenance(db_session, registered):
    me = make_member(db_session)
    newer = date(2026, 11, 30)
    older = date(2026, 10, 31)
    first = upload(db_session, me, as_route(statement(newer, {
        "nominee": {"registered": registered, "names": None}}), "mfcentral"))
    second = upload(db_session, me, statement(older, {
        "nominee": {"registered": True, "names": ["Priya"]}}))
    assert (second.added, second.skipped) == (0, 1)
    rec = db_session.get(Import, uuid.UUID(second.import_id))
    assert rec.statement_to_date == older
    folio = db_session.query(Folio).one()
    current = read_facts(db_session, [folio.id])[folio.id]["nominee"]
    assert (current.value, current.as_of, current.source, current.import_id) == (
        {"registered": registered, "names": None}, newer, "mfcentral_detailed", uuid.UUID(first.import_id))
    names, = fact_history(db_session, folio.id, "nominee")
    assert (names.value, names.as_of, names.source, names.import_id) == (
        {"registered": True, "names": ["Priya"]}, older, "cas_cams", rec.id)
    stored = db_session.query(FolioFactHistory).one()
    assert stored.value == {"registered": True}
    assert stored.value_encrypted and "Priya" not in stored.value_encrypted
    assert latest_statement_end(db_session, me.id) == newer
    assert max(row.covered_to for row in coverage_for_member(db_session, me.id)) == newer
    assert folio.last_seen_as_of == newer
    assert db_session.query(Transaction).count() == 1
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, statement(older, {"nominee": {"registered": True, "names": ["Priya"]}}))
    rollback_import_facts(db_session, [rec.id])
    assert fact_history(db_session, folio.id, "nominee") == []
    assert read_facts(db_session, [folio.id])[folio.id]["nominee"] == current


def test_older_cas_can_add_missing_facts_but_empty_repeat_is_refused(db_session):
    me = make_member(db_session)
    upload(db_session, me, statement(date(2026, 11, 30), {}))
    second = upload(db_session, me, statement(date(2026, 10, 31), {"kyc": "ok"}))
    assert second.added == 0
    folio = db_session.query(Folio).one()
    value = read_facts(db_session, [folio.id])[folio.id]["kyc"]
    assert (value.value, value.as_of, value.import_id) == ("ok", date(2026, 10, 31), uuid.UUID(second.import_id))
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, statement(date(2026, 10, 31), {"kyc": "ok"}))


def test_same_date_cas_richer_nominee_fact_is_accepted(db_session):
    me = make_member(db_session)
    day = date(2026, 11, 30)
    upload(db_session, me, as_route(statement(day, {
        "nominee": {"registered": True, "names": None}}), "mfcentral"))
    result = upload(db_session, me, statement(day, {
        "nominee": {"registered": True, "names": ["Priya"]}}))
    folio = db_session.query(Folio).one()
    current = read_facts(db_session, [folio.id])[folio.id]["nominee"]
    assert (result.added, current.value, current.import_id) == (
        0, {"registered": True, "names": ["Priya"]}, uuid.UUID(result.import_id))


def test_older_conflicting_status_alone_is_still_refused(db_session):
    me = make_member(db_session)
    upload(db_session, me, statement(date(2026, 11, 30), {"kyc": "ok"}))
    with pytest.raises(AlreadyImportedError):
        upload(db_session, me, statement(date(2026, 10, 31), {"kyc": "not_ok"}))
