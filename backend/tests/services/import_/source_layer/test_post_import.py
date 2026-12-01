"""T9/T11/T13 integration; transaction success is independent of detail updates."""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.enums import ImportStatus, SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.transaction import Transaction
from app.services.import_ import post_import


def test_detail_savepoint_rolls_back_a_partial_fact_write_without_losing_coverage(db_session, monkeypatch, caplog):
    from app.models.reference import Scheme
    from app.models.user import HouseholdMember, User
    from app.services.import_ import facts, coverage
    from app.services.import_.parser import ParsedScheme

    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), phone_number="+919000000108", created_at=now)
    db_session.add(user)
    db_session.flush()
    person = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=now)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Fund", amc_name="Alpha Mutual Fund", sebi_category="Equity")
    db_session.add_all([person, scheme])
    db_session.flush()
    folio = Folio(id=uuid.uuid4(), household_member_id=person.id, scheme_id=scheme.id, folio_number="1001/1")
    record = Import(id=uuid.uuid4(), household_member_id=person.id, status=ImportStatus.CONFIRMED,
                    source_cas_type=SourceCasType.CAMS, uploaded_at=now, confirmed_at=now,
                    statement_to_date=date(2026, 10, 31))
    db_session.add_all([folio, record])
    db_session.flush()
    parsed = ParsedScheme(name=scheme.name, isin=None, amfi=None, scheme_type=None,
        folio=folio.folio_number, amc=scheme.amc_name, transaction_count=0,
        facts={"kyc": facts.FactDraft("kyc", "ok", "known", None)})
    original = facts.write_fact

    def fail_after_write(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("invented sensitive value")
    monkeypatch.setattr(facts, "write_fact", fail_after_write)
    warnings = post_import.run(db_session, member=person, import_rec=record, parsed_schemes=[parsed],
        folios_by_key={parsed.key: folio}, statement_to=record.statement_to_date, source="cas_cams")
    db_session.commit()
    assert warnings == [post_import.DETAILS_WARNING]
    assert coverage.coverage_for_member(db_session, person.id)[0].covered_to == date(2026, 10, 31)
    assert folio.last_seen_as_of == date(2026, 10, 31)
    assert facts.read_facts(db_session, [folio.id]) == {folio.id: {}}
    assert folio.units_check == "not_checked"
    assert "RuntimeError" in caplog.text and "invented sensitive value" not in caplog.text


def statement(*, end=date(2026, 10, 31), close="10", kyc=None):
    from app.services.import_.facts import FactDraft
    from tests.services.import_.source_layer.builders import cas_statement

    result = cas_statement(start=date(2026, 4, 1), end=end, rows=[(date(2026, 5, 1), "10")], close_units=close)
    if kyc is not None:
        result.schemes[0].facts = {"kyc": FactDraft("kyc", kyc, "known", None)}
    return result


@pytest.fixture
def member(db_session, tmp_path, monkeypatch):
    from app.services.import_ import file_storage
    from tests.services.import_.source_layer.builders import make_member

    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    return make_member(db_session)


def test_units_difference_does_not_block_confirmation(db_session, member):
    from tests.services.import_.source_layer.builders import upload

    result = upload(db_session, member, statement(close="10.012"))
    assert result.added == 1
    assert db_session.query(Folio).one().units_check == "differs"


def test_gap_check_runs_after_every_import(db_session, member):
    from tests.services.import_.source_layer.builders import upload

    result = statement(close="0")
    result.file_type = "MFCENTRAL"
    result.transactions[0].txn_type = TransactionType.REDEMPTION
    assert upload(db_session, member, result).added == 1
    assert db_session.query(Folio).one().has_coverage_gap is True


def test_failing_facts_write_does_not_undo_import(db_session, member, monkeypatch):
    from app.services.import_ import facts, coverage
    from tests.services.import_.source_layer.builders import upload

    def fail(*args, **kwargs):
        raise RuntimeError("invented failure")
    monkeypatch.setattr(facts, "write_fact", fail)
    result = upload(db_session, member, statement(kyc="ok"))
    assert result.added == 1 and db_session.query(Transaction).count() == 1
    assert coverage.coverage_for_member(db_session, member.id)[0].covered_to == date(2026, 10, 31)
    assert "We couldn't update folio details for this statement. Your transactions were saved." in result.warnings
    assert db_session.query(Folio).one().units_check == "not_checked"
    assert facts.read_facts(db_session, [db_session.query(Folio).one().id])[db_session.query(Folio).one().id] == {}


def test_coverage_failure_fails_confirm_and_writes_nothing(db_session, member, monkeypatch):
    from app.services.import_ import coverage
    from tests.services.import_.source_layer.builders import upload

    def fail(*args, **kwargs):
        raise RuntimeError("invented failure")
    monkeypatch.setattr(coverage, "update_coverage", fail)
    with pytest.raises(RuntimeError):
        upload(db_session, member, statement())
    assert db_session.query(Transaction).count() == 0
    assert db_session.query(Import).filter_by(status=ImportStatus.CONFIRMED).count() == 0


def test_deleting_cas_after_pull_keeps_rows_and_rebuilds_coverage(db_session, member):
    from app.services.import_.coverage import coverage_for_member
    from app.services.import_.deletion import delete_import
    from tests.services.import_.source_layer.builders import upload

    first = upload(db_session, member, statement())
    pull = statement(end=date(2026, 11, 30))
    pull.file_type = "MFCENTRAL"
    upload(db_session, member, pull)
    result = delete_import(db_session, member.user_id, uuid.UUID(first.import_id), "person")
    assert result.deleted_transactions_count == 0 and db_session.query(Transaction).count() == 1
    assert [row.source for row in coverage_for_member(db_session, member.id)] == ["mfcentral"]
    assert db_session.query(Folio).one().units_check == "match"


def test_deleting_newer_import_rolls_back_facts(db_session, member):
    from app.services.import_.deletion import delete_import
    from app.services.import_.facts import read_facts
    from tests.services.import_.source_layer.builders import upload

    upload(db_session, member, statement(kyc="ok"))
    later = upload(db_session, member, statement(end=date(2026, 11, 30), kyc="not_ok"))
    delete_import(db_session, member.user_id, uuid.UUID(later.import_id), "person")
    folio = db_session.query(Folio).one()
    assert read_facts(db_session, [folio.id])[folio.id]["kyc"].value == "ok"
    assert folio.last_seen_as_of == date(2026, 10, 31)


def test_deleting_last_import_cleans_source_foreign_keys(db_session, member):
    from app.services.import_.deletion import delete_import
    from app.services.import_.coverage import coverage_for_member
    from tests.services.import_.source_layer.builders import upload

    result = upload(db_session, member, statement(close="10.012", kyc="ok"))
    delete_import(db_session, member.user_id, uuid.UUID(result.import_id), "person")
    assert db_session.query(Folio).count() == 0
    assert coverage_for_member(db_session, member.id) == []
