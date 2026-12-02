"""Backfill previews do not write, and applying twice is a no-op."""

import uuid
import copy
from dataclasses import asdict
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import event, select

from app.models.enums import ImportStatus, SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.folio_fact import FolioFact, FolioFactHistory
from app.models.imports import Import
from app.models.member_coverage import MemberCoverage, FolioSighting
from app.models.reference import Scheme
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.import_.facts import read_facts
from scripts.backfill_source_layer import main


@pytest.fixture
def member(db_session):
    now = datetime(2026, 11, 1, tzinfo=timezone.utc)
    user = User(id=uuid.uuid4(), phone_number="+919000000114", created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=now)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Fund", isin="INF900A01010", amfi_code="900001",
                    amc_name="Alpha Mutual Fund", sebi_category="Equity")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1")
    record = Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED,
        source_cas_type=SourceCasType.CAMS, uploaded_at=now, confirmed_at=now, statement_to_date=date(2026, 10, 31),
        raw_parser_output={"investor_info": {"email": "rahul@example.com"}, "folios": [{
            "folio": "1001/1", "KYC": "OK", "schemes": [{"scheme": "Alpha Fund", "isin": "INF900A01010",
                "amfi": "900001", "nominees": ["Priya"], "rta": "CAMS", "open": "0", "close": "10"}]}]})
    db_session.add_all([folio, record])
    db_session.flush()
    transaction = Transaction(id=uuid.uuid4(), folio_id=folio.id, import_id=record.id, date=date(2026, 5, 1),
        type=TransactionType.PURCHASE, units=Decimal("10"), amount=Decimal("500"), nav=Decimal("50"))
    db_session.add(transaction)
    db_session.flush()
    db_session.add(TransactionImport(transaction_id=transaction.id, transaction_date=transaction.date, import_id=record.id))
    db_session.commit()
    return member, folio


def snapshot(db):
    return {model.__tablename__: list(db.execute(select(model.__table__)).all()) for model in (
        MemberCoverage, FolioSighting, FolioFact, FolioFactHistory, SourceDifference, Folio, Transaction, Import)}


def test_backfill_is_a_dry_run_by_default(db_session, member):
    before = snapshot(db_session)
    writes = []

    def record_write(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().split()[0].upper() in {"INSERT", "UPDATE", "DELETE", "CREATE", "DROP", "ALTER"}:
            writes.append(statement.split()[0])
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", record_write)
    try:
        report = main(db_session)
    finally:
        event.remove(engine, "before_cursor_execute", record_write)
    assert report.members == 1 and report.facts > 0
    assert snapshot(db_session) == before and writes == []
    assert "Rahul" not in repr(report)


def test_backfill_fills_coverage_sightings_and_facts_for_an_existing_member(db_session, member):
    person, folio = member
    report = main(db_session, dry_run=False)
    assert report.members == 1 and report.coverage == 1 and report.sightings == 1 and report.units_checks == 1
    assert db_session.get(MemberCoverage, (person.id, "cas")).covered_to == date(2026, 10, 31)
    assert db_session.get(FolioSighting, (folio.id, "cas")).as_of == date(2026, 10, 31)
    values = read_facts(db_session, [folio.id])[folio.id]
    assert values["kyc"].value == "ok" and values["nominee"].value["names"] == ["Priya"]
    assert folio.units_check == "match"


def test_backfill_twice_changes_nothing(db_session, member):
    main(db_session, dry_run=False)
    db_session.commit()
    before = snapshot(db_session)
    report = main(db_session, dry_run=False)
    assert all(count == 0 for count in asdict(report).values())
    assert snapshot(db_session) == before


def test_same_day_mixed_source_backfill_is_idempotent(db_session, member):
    person, folio = member
    cas = db_session.query(Import).one()
    pull = Import(id=uuid.uuid4(), household_member_id=person.id, status=ImportStatus.CONFIRMED,
        source_cas_type=SourceCasType.MFCENTRAL, uploaded_at=datetime(2026, 10, 31, tzinfo=timezone.utc),
        confirmed_at=datetime(2026, 10, 31, tzinfo=timezone.utc), statement_to_date=cas.statement_to_date,
        raw_parser_output=copy.deepcopy(cas.raw_parser_output))
    db_session.add(pull)
    db_session.flush()
    transaction = db_session.query(Transaction).one()
    db_session.add(TransactionImport(transaction_id=transaction.id, transaction_date=transaction.date, import_id=pull.id))
    db_session.commit()
    main(db_session, dry_run=False)
    db_session.commit()
    before = snapshot(db_session)
    assert folio.last_seen_source == "cams"
    assert folio.last_seen_import_id == cas.id
    assert main(db_session, dry_run=False).members == 0
    assert snapshot(db_session) == before


def test_backfill_known_beats_same_date_unknown_from_richer_source(db_session, member):
    from app.services.import_.facts import write_fact

    person, folio = member
    record = db_session.query(Import).one()
    main(db_session, dry_run=False)
    stored = db_session.query(FolioFact).filter_by(folio_id=folio.id, fact="kyc").one()
    db_session.delete(stored)
    db_session.flush()
    write_fact(db_session, folio_id=folio.id, fact="kyc", value=None, state="unknown",
               reason="not_in_source", source="mfcentral_detailed", as_of=date(2026, 10, 31), import_id=record.id)
    assert main(db_session).facts == 1
    assert main(db_session, dry_run=False).facts == 1
    assert read_facts(db_session, [folio.id])[folio.id]["kyc"].value == "ok"
