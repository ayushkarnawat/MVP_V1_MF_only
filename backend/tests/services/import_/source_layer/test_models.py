"""Source layer persistence and compatibility with existing callers."""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.folio_fact import FolioFact, FolioFactHistory
from app.models.member_coverage import MemberCoverage, FolioSighting
from app.models.source_difference import SourceDifference
from app.models.mfc_hit import MfcHit
from app.models.enums import ImportStatus, SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User


@pytest.fixture
def saved_rows(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), phone_number="+919000000101", created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=now)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Flexi Cap Fund", amc_name="Alpha Mutual Fund",
                    sebi_category="Equity Scheme - Flexi Cap Fund")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id,
                  folio_number="1001/1")
    record = Import(id=uuid.uuid4(), household_member_id=member.id,
                    status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add_all([folio, record])
    db_session.flush()
    txn = Transaction(folio_id=folio.id, import_id=record.id, date=date(2026, 5, 1),
                      type=TransactionType.PURCHASE, amount=Decimal("500"),
                      units=Decimal("10"), nav=Decimal("50"))
    db_session.add(txn)
    db_session.commit()
    return user, member, folio, record, txn


@pytest.mark.parametrize("kind", ["fact", "difference", "hit"])
def test_new_tables_create_and_enforce_keys(db_session, saved_rows, kind):
    user, member, folio, record, _ = saved_rows
    now = datetime.now(timezone.utc)

    def row():
        if kind == "fact":
            return FolioFact(folio_id=folio.id, fact="kyc", state="known", value=True,
                             source="cas_detailed", as_of=date(2026, 6, 30),
                             import_id=record.id, updated_at=now)
        if kind == "difference":
            return SourceDifference(member_id=member.id, folio_id=folio.id, import_id=record.id,
                                    kind="held_ambiguous", row_hash="a" * 64,
                                    detail={"candidates": 2}, created_at=now)
        return MfcHit(member_id=member.id, user_id=user.id, request_ref="invented-request", reserved_at=now)

    db_session.add(row())
    db_session.commit()
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(row())
            db_session.flush()


def test_old_columns_default_cleanly(db_session, saved_rows):
    _, _, folio, _, txn = saved_rows
    db_session.refresh(folio)
    db_session.refresh(txn)
    assert folio.units_check == "not_checked"
    assert folio.last_seen_as_of is None and folio.last_seen_source is None
    assert folio.units_check_diff is None and folio.units_check_on is None
    assert txn.external_ref is None


def test_coverage_sightings_and_fact_history_persist(db_session, saved_rows):
    _, member, folio, record, _ = saved_rows
    now = datetime.now(timezone.utc)
    db_session.add_all([
        MemberCoverage(member_id=member.id, source="cas", first_date=date(2026, 4, 1),
                       covered_to=date(2026, 6, 30), last_import_id=record.id,
                       folios_seen=1, updated_at=now),
        FolioSighting(folio_id=folio.id, source="cas", as_of=date(2026, 6, 30), import_id=record.id),
        FolioFactHistory(folio_id=folio.id, fact="kyc", state="unknown", reason="not_in_source",
                         source="cas_detailed", as_of=date(2026, 5, 31),
                         import_id=record.id, superseded_at=now),
    ])
    record.source_cas_type = SourceCasType.MFCENTRAL
    db_session.commit()
    db_session.expire_all()
    assert db_session.get(MemberCoverage, (member.id, "cas")).covered_to == date(2026, 6, 30)
    assert db_session.get(FolioSighting, (folio.id, "cas")).import_id == record.id
    assert db_session.query(FolioFactHistory).one().reason == "not_in_source"
    assert db_session.get(Import, record.id).source_cas_type == SourceCasType.MFCENTRAL


def test_external_ref_is_unique_per_folio_and_date(db_session, saved_rows):
    _, _, folio, record, txn = saved_rows
    txn.external_ref = "opaque-source-id"
    db_session.commit()
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Transaction(
                folio_id=folio.id, import_id=record.id, date=txn.date, type=TransactionType.PURCHASE,
                amount=Decimal("1000"), units=Decimal("20"), nav=Decimal("50"),
                external_ref="opaque-source-id",
            ))
            db_session.flush()
