import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.enums import ImportStatus, SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.folio_health.missing import missing_folios
from tests.api.import_helpers import seed_master_scheme
from tests.services.import_.source_layer.builders import make_member

SEEN = date(2026, 9, 30)
NEWER = date(2026, 10, 31)
NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


def statement(db, member, source, end, *, status=ImportStatus.CONFIRMED):
    rec = Import(household_member_id=member.id, source_cas_type=source,
                 status=status, statement_to_date=end, uploaded_at=NOW, confirmed_at=NOW)
    db.add(rec)
    db.flush()
    return rec


def holding(db, member, *, source=SourceCasType.CAMS, units="1204.551"):
    scheme = seed_master_scheme(db)
    rec = statement(db, member, source, SEEN)
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1",
                  last_seen_as_of=SEEN, last_seen_source=source.value, last_seen_import_id=rec.id)
    db.add(folio)
    db.flush()
    db.add(Transaction(folio_id=folio.id, import_id=rec.id, type=TransactionType.PURCHASE,
                       date=SEEN, amount=Decimal("10000"), units=Decimal(units), nav=Decimal("10")))
    db.flush()
    return folio, rec


@pytest.fixture
def member(db_session):
    return make_member(db_session)


def test_same_source_older_sighting_raises(db_session, member):
    folio, _ = holding(db_session, member)
    latest = statement(db_session, member, SourceCasType.CAMS, NEWER)
    result = missing_folios(db_session, member.id)
    assert len(result) == 1
    assert (result[0].folio_id, result[0].last_seen_as_of, result[0].last_seen_source,
            result[0].newer_import_id, result[0].newer_to, result[0].last_units) == (
                folio.id, SEEN, "cams", latest.id, NEWER, Decimal("1204.551"))
    assert folio.last_seen_as_of == SEEN


@pytest.mark.parametrize("new_source", [SourceCasType.MFCENTRAL, SourceCasType.KFINTECH])
def test_source_change_never_raises(db_session, member, new_source):
    holding(db_session, member)
    statement(db_session, member, new_source, NEWER)
    assert missing_folios(db_session, member.id) == []


def test_mfcentral_vs_mfcentral_raises(db_session, member):
    folio, _ = holding(db_session, member, source=SourceCasType.MFCENTRAL)
    statement(db_session, member, SourceCasType.MFCENTRAL, NEWER)
    assert [row.folio_id for row in missing_folios(db_session, member.id)] == [folio.id]


def test_folio_seen_by_other_source_after_is_not_flagged(db_session, member):
    folio, _ = holding(db_session, member)
    statement(db_session, member, SourceCasType.CAMS, NEWER)
    latest = statement(db_session, member, SourceCasType.MFCENTRAL, date(2026, 11, 28))
    folio.last_seen_source, folio.last_seen_as_of, folio.last_seen_import_id = "mfcentral", latest.statement_to_date, latest.id
    db_session.flush()
    assert missing_folios(db_session, member.id) == []


@pytest.mark.parametrize("units", ["0", "0.001"])
def test_closed_folio_is_not_missing(db_session, member, units):
    holding(db_session, member, units=units)
    statement(db_session, member, SourceCasType.CAMS, NEWER)
    assert missing_folios(db_session, member.id) == []


def test_redeemed_units_are_subtracted_and_later_rows_do_not_change_last_units(db_session, member):
    folio, rec = holding(db_session, member)
    db_session.add(Transaction(folio_id=folio.id, import_id=rec.id, type=TransactionType.REDEMPTION,
                               date=SEEN, amount=Decimal("1000"), units=Decimal("1204.551"), nav=Decimal("10")))
    latest = statement(db_session, member, SourceCasType.CAMS, NEWER)
    db_session.add(Transaction(folio_id=folio.id, import_id=latest.id, type=TransactionType.PURCHASE,
                               date=NEWER, amount=Decimal("1000"), units=Decimal("100"), nav=Decimal("10")))
    db_session.flush()
    assert missing_folios(db_session, member.id) == []


def test_dismissed_is_not_missing(db_session, member):
    folio, _ = holding(db_session, member)
    folio.missing_dismissed_at = NOW
    statement(db_session, member, SourceCasType.CAMS, NEWER)
    assert missing_folios(db_session, member.id) == []


def test_reappearing_folio_clears(db_session, member):
    folio, _ = holding(db_session, member)
    latest = statement(db_session, member, SourceCasType.CAMS, NEWER)
    assert len(missing_folios(db_session, member.id)) == 1
    folio.last_seen_import_id, folio.last_seen_as_of = latest.id, NEWER
    db_session.flush()
    assert missing_folios(db_session, member.id) == []


def test_older_statement_uploaded_later_does_not_raise(db_session, member):
    holding(db_session, member)
    statement(db_session, member, SourceCasType.CAMS, date(2026, 8, 31))
    assert missing_folios(db_session, member.id) == []


def test_newest_means_statement_end_and_unconfirmed_import_is_ignored(db_session, member):
    folio, _ = holding(db_session, member)
    latest = statement(db_session, member, SourceCasType.CAMS, NEWER)
    statement(db_session, member, SourceCasType.CAMS, date(2026, 8, 31))
    statement(db_session, member, SourceCasType.CAMS, date(2026, 11, 30), status=ImportStatus.PENDING)
    assert missing_folios(db_session, member.id)[0].newer_import_id == latest.id


def test_cas_only_mfcentral_only_and_mixed_members(db_session, member):
    members = [member]
    for name in ["Priya", "Asha"]:
        person = HouseholdMember(id=uuid.uuid4(), user_id=member.user_id, name=name, created_at=NOW)
        db_session.add(person)
        db_session.flush()
        members.append(person)
    for person, source in zip(members, [SourceCasType.CAMS, SourceCasType.MFCENTRAL, SourceCasType.CAMS]):
        folio, _ = holding(db_session, person, source=source)
        statement(db_session, person, source, NEWER)
        if person == members[-1]:
            statement(db_session, person, SourceCasType.MFCENTRAL, date(2026, 11, 28))
        assert [row.folio_id for row in missing_folios(db_session, person.id)] == [folio.id]


def test_legacy_cas_sighting_without_registrar_does_not_guess(db_session, member):
    folio, _ = holding(db_session, member)
    folio.last_seen_source = "cas"
    statement(db_session, member, SourceCasType.CAMS, NEWER)
    assert missing_folios(db_session, member.id) == []
