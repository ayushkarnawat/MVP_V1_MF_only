"""Coverage is per member and source; missing folios compare like with like."""

import uuid
from dataclasses import asdict
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.enums import ImportStatus, SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.import_.coverage import (coverage_for_member, latest_statement_end, last_route,
    missing_folios, rebuild_coverage, record_sightings, source_of, update_coverage)


@pytest.fixture
def context(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), phone_number="+919000000106", created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=now)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Fund", amc_name="Alpha Mutual Fund", sebi_category="Equity")
    db_session.add_all([member, scheme])
    db_session.flush()
    folios = [Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number=f"100{i}/1")
              for i in (1, 2)]
    db_session.add_all(folios)
    db_session.commit()
    return member, folios


def saved_import(db, context, end, source=SourceCasType.CAMS, *, indices=(0,), row_date=date(2026, 5, 1)):
    member, folios = context
    record = Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED,
        source_cas_type=source, statement_to_date=end, uploaded_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
        confirmed_at=datetime(2026, 12, 1, tzinfo=timezone.utc), raw_parser_output={"folios": [
            {"folio": folios[i].folio_number, "schemes": [{"scheme": "Alpha Fund"}]} for i in indices]})
    db.add(record)
    db.flush()
    for i in indices if row_date is not None else ():
        transaction = db.query(Transaction).filter_by(folio_id=folios[i].id, date=row_date).first()
        if transaction is None:
            transaction = Transaction(id=uuid.uuid4(), folio_id=folios[i].id, import_id=record.id,
                date=row_date, type=TransactionType.PURCHASE, amount=Decimal("500"), units=Decimal("10"), nav=Decimal("50"))
            db.add(transaction)
            db.flush()
        db.add(TransactionImport(transaction_id=transaction.id, transaction_date=transaction.date, import_id=record.id))
    db.flush()
    return record


def test_coverage_moves_to_the_latest_end_and_preserves_contract(db_session, context):
    member, _ = context
    newer = saved_import(db_session, context, date(2026, 11, 30))
    update_coverage(db_session, member.id, newer)
    older = saved_import(db_session, context, date(2026, 10, 31), row_date=date(2026, 4, 1))
    update_coverage(db_session, member.id, older)
    view, = coverage_for_member(db_session, member.id)
    assert asdict(view) == {"source": "cas", "first_date": date(2026, 4, 1), "covered_to": date(2026, 11, 30),
                           "last_import_id": newer.id, "folios_seen": 1}
    assert latest_statement_end(db_session, member.id) == date(2026, 11, 30)


def test_mixed_sources_and_unreadable_end_fallback(db_session, context):
    member, _ = context
    update_coverage(db_session, member.id, saved_import(db_session, context, date(2026, 10, 31)))
    update_coverage(db_session, member.id, saved_import(db_session, context, None, SourceCasType.MFCENTRAL))
    views = coverage_for_member(db_session, member.id)
    assert [view.source for view in views] == ["cas", "mfcentral"]
    assert views[1].covered_to == date(2026, 12, 1) and last_route(db_session, member.id) == "mfcentral"
    assert source_of(Import(source_cas_type=None)) is None
    assert source_of(Import(source_cas_type=SourceCasType.KFINTECH)) == "cas"


def test_update_preserves_a_later_stored_coverage_and_earlier_first_date(db_session, context):
    from app.models.member_coverage import MemberCoverage

    member, _ = context
    record = saved_import(db_session, context, date(2026, 10, 31))
    db_session.add(MemberCoverage(member_id=member.id, source="cas", first_date=date(2026, 4, 1),
        covered_to=date(2026, 11, 30), last_import_id=record.id, folios_seen=1))
    db_session.flush()
    update_coverage(db_session, member.id, record)
    view, = coverage_for_member(db_session, member.id)
    assert view.first_date == date(2026, 4, 1) and view.covered_to == date(2026, 11, 30)


def test_rebuild_after_deleting_newest_import_goes_back(db_session, context):
    from app.models.member_coverage import MemberCoverage, FolioSighting

    member, folios = context
    older = saved_import(db_session, context, date(2026, 10, 31))
    newer = saved_import(db_session, context, date(2026, 11, 30))
    update_coverage(db_session, member.id, newer)
    record_sightings(db_session, newer, [folios[0].id])
    db_session.query(MemberCoverage).delete()
    db_session.query(FolioSighting).delete()
    db_session.query(TransactionImport).filter_by(import_id=newer.id).delete()
    db_session.delete(newer)
    db_session.flush()
    rebuild_coverage(db_session, member.id)
    view, = coverage_for_member(db_session, member.id)
    assert view.covered_to == date(2026, 10, 31) and view.last_import_id == older.id
    assert folios[0].last_seen_as_of == date(2026, 10, 31)


def test_missing_folios_compare_like_with_like_and_are_not_deleted(db_session, context):
    member, folios = context
    old = saved_import(db_session, context, date(2026, 10, 31), indices=(0, 1))
    update_coverage(db_session, member.id, old)
    record_sightings(db_session, old, [folio.id for folio in folios])
    pull = saved_import(db_session, context, date(2026, 11, 28), SourceCasType.MFCENTRAL)
    update_coverage(db_session, member.id, pull)
    record_sightings(db_session, pull, [folios[0].id])
    assert missing_folios(db_session, member.id, source="mfcentral") == []
    assert missing_folios(db_session, member.id, source="cas") == []
    newer = saved_import(db_session, context, date(2026, 11, 30))
    update_coverage(db_session, member.id, newer)
    record_sightings(db_session, newer, [folios[0].id])
    missing, = missing_folios(db_session, member.id, source="cas")
    assert (missing.folio_id, missing.last_seen_as_of, missing.seen_by) == (folios[1].id, date(2026, 10, 31), ["cas"])
    assert db_session.query(Folio).count() == 2 and db_session.query(Transaction).count() == 2
    assert folios[1].last_seen_source == "cams"


def test_zero_transaction_statement_is_seen_and_older_sighting_does_not_regress(db_session, context):
    member, folios = context
    newer = saved_import(db_session, context, date(2026, 11, 30), row_date=None)
    update_coverage(db_session, member.id, newer)
    record_sightings(db_session, newer, [folios[0].id])
    older = saved_import(db_session, context, date(2026, 10, 31), row_date=None)
    record_sightings(db_session, older, [folios[0].id])
    view, = coverage_for_member(db_session, member.id)
    assert view.first_date is None and view.folios_seen == 1
    assert folios[0].last_seen_as_of == date(2026, 11, 30)


def test_latest_end_falls_back_without_coverage_and_ignores_failed_imports(db_session, context):
    member, _ = context
    saved_import(db_session, context, date(2026, 10, 31))
    failed = saved_import(db_session, context, date(2026, 11, 30))
    failed.status = ImportStatus.FAILED
    db_session.flush()
    assert latest_statement_end(db_session, member.id) == date(2026, 10, 31)
    assert coverage_for_member(db_session, member.id) == []


def test_zero_row_confirm_updates_coverage(db_session, tmp_path, monkeypatch):
    from app.services.import_ import file_storage
    from tests.services.import_.source_layer.builders import cas_statement, make_member, upload

    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    member = make_member(db_session)
    for end in (date(2026, 10, 31), date(2026, 11, 30)):
        result = upload(db_session, member, cas_statement(start=date(2026, 4, 1), end=end, rows=[(date(2026, 5, 1), "10")]))
    assert result.added == 0
    assert coverage_for_member(db_session, member.id)[0].covered_to == date(2026, 11, 30)


@pytest.mark.parametrize("source", list(SourceCasType))
def test_deletion_rebuild_preserves_missing_folio_registrar(db_session, context, source):
    from app.services.folio_health.missing import missing_folios as health_missing
    from app.services.import_.deletion import delete_import

    member, folios = context
    older = saved_import(db_session, context, date(2026, 9, 30), source, indices=(0, 1))
    latest = saved_import(db_session, context, date(2026, 10, 31), source)
    removed = saved_import(db_session, context, date(2026, 11, 30), source)
    db_session.commit()
    delete_import(db_session, member.user_id, removed.id, "person")
    result = health_missing(db_session, member.id)
    assert [row.folio_id for row in result] == [folios[1].id]
    assert folios[1].last_seen_source == source.value
    assert folios[1].last_seen_import_id == older.id
    assert result[0].newer_import_id == latest.id
