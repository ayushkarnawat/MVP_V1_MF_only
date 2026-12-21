"""T9 flags discrepancies without rejecting a valid ledger."""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.enums import ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.import_.post_import import units_check


@pytest.fixture
def folio(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), phone_number="+919000000107", created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=now)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Fund", amc_name="Alpha Mutual Fund", sebi_category="Equity")
    db_session.add_all([member, scheme])
    db_session.flush()
    row = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1")
    record = Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add_all([row, record])
    db_session.flush()
    db_session.add(Transaction(folio_id=row.id, import_id=record.id, date=date(2026, 5, 1),
        type=TransactionType.PURCHASE, amount=Decimal("500"), units=Decimal("10"), nav=Decimal("50")))
    db_session.commit()
    return row


def test_units_that_disagree_are_flagged_once(db_session, folio):
    for _ in range(2):
        assert units_check(db_session, folio, Decimal("10.012"), date(2026, 11, 30)) == "differs"
    assert folio.units_check_diff == Decimal("0.012")
    assert folio.units_check_on == date(2026, 11, 30)
    assert db_session.query(SourceDifference).filter_by(kind="units_differ", resolved_at=None).count() == 1


def test_a_difference_of_exactly_0_001_matches(db_session, folio):
    assert units_check(db_session, folio, Decimal("10.001"), date(2026, 11, 30)) == "match"
    assert db_session.query(SourceDifference).count() == 0


def test_no_closing_balance_is_not_checked(db_session, folio):
    assert units_check(db_session, folio, None, None) == "not_checked"
    assert folio.units_check_diff is None and folio.units_check_on is None


def test_a_later_match_resolves_the_difference(db_session, folio):
    units_check(db_session, folio, Decimal("10.012"), date(2026, 10, 31))
    assert units_check(db_session, folio, Decimal("10"), date(2026, 11, 30)) == "match"
    assert db_session.query(SourceDifference).one().resolved_at is not None


def test_older_statement_units_exclude_later_ledger_rows(db_session, folio):
    original = db_session.query(Transaction).one()
    db_session.add(Transaction(folio_id=folio.id, import_id=original.import_id, date=date(2026, 12, 1),
        type=TransactionType.PURCHASE, amount=Decimal("250"), units=Decimal("5"), nav=Decimal("50")))
    db_session.flush()
    assert units_check(db_session, folio, Decimal("10"), date(2026, 11, 30)) == "match"
    assert folio.units_check_diff == Decimal("0")
    assert db_session.query(SourceDifference).count() == 0
