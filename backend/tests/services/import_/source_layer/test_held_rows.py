"""T5: ambiguous folios wait for an explicit, scoped resolution."""

import json
import re
import uuid
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.enums import ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember, User
from app.services.import_.differences import held_counts, hold_rows, list_open_differences, resolve_difference
from app.services.import_.parser import NormalizedTransaction


@pytest.fixture
def context(db_session):
    now = datetime.now(timezone.utc)
    user = User(id=uuid.uuid4(), phone_number="+919000000103", created_at=now)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(id=uuid.uuid4(), user_id=user.id, name="Rahul", created_at=now)
    scheme = Scheme(id=uuid.uuid4(), name="Alpha Flexi Cap Fund", amc_name="Alpha Mutual Fund", sebi_category="Equity")
    db_session.add_all([member, scheme])
    db_session.flush()
    folio = Folio(id=uuid.uuid4(), household_member_id=member.id, scheme_id=scheme.id, folio_number="1001/1")
    record = Import(id=uuid.uuid4(), household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=now)
    db_session.add_all([folio, record])
    db_session.commit()
    row = NormalizedTransaction(folio="1001/1", amc="Alpha Mutual Fund", scheme_name=scheme.name,
        isin=None, amfi=None, scheme_type=None, txn_date=date(2026, 5, 5), txn_type=TransactionType.PURCHASE,
        description="Rahul", amount=Decimal("500"), units=Decimal("10"), nav=Decimal("50"))
    return member, folio, record, row


def test_repeat_hold_deduplicates_and_details_contain_no_identity(db_session, context):
    member, folio, record, row = context
    assert hold_rows(db_session, member.id, folio.id, record.id, [row, row], "held_ambiguous") == 1
    db_session.flush()
    assert hold_rows(db_session, member.id, folio.id, record.id, [row], "held_ambiguous") == 0
    assert held_counts(db_session, [folio.id]) == {folio.id: 1}
    differences = list_open_differences(db_session, member.id, "held_ambiguous")
    text = json.dumps(differences[0].detail)
    assert "Rahul" not in text and re.search(r"[A-Z]{5}[0-9]{4}[A-Z]", text) is None


@pytest.mark.parametrize("action,count", [("add", 1), ("discard", 0)])
def test_resolve_add_or_discard(db_session, context, action, count):
    member, folio, record, row = context
    hold_rows(db_session, member.id, folio.id, record.id, [row], "held_ambiguous")
    db_session.flush()
    diff = db_session.query(SourceDifference).one()
    resolve_difference(db_session, diff.id, action=action, actor="ops")
    db_session.flush()
    assert db_session.query(Transaction).count() == count
    assert db_session.query(TransactionImport).count() == count
    assert diff.resolution == action and diff.resolved_at is not None
    assert held_counts(db_session, [folio.id]) == {folio.id: 0}
    resolve_difference(db_session, diff.id, action=action, actor="ops")
    assert db_session.query(Transaction).count() == count


def test_resolve_link_keeps_values_and_enforces_folio_scope(db_session, context):
    member, folio, record, row = context
    saved = Transaction(folio_id=folio.id, import_id=record.id, date=date(2026, 5, 4),
                        type=TransactionType.PURCHASE, amount=Decimal("500"), units=Decimal("10"), nav=Decimal("50"))
    db_session.add(saved)
    db_session.flush()
    hold_rows(db_session, member.id, folio.id, record.id, [replace(row, external_ref="opaque-id")], "held_ambiguous")
    db_session.flush()
    diff = db_session.query(SourceDifference).one()
    with pytest.raises(ValueError):
        resolve_difference(db_session, diff.id, action="link", link_to=uuid.uuid4(), actor="ops")
    resolve_difference(db_session, diff.id, action="link", link_to=saved.id, actor="ops")
    db_session.flush()
    assert saved.date == date(2026, 5, 4) and saved.external_ref == "opaque-id"
    assert db_session.query(Transaction).count() == 1
    assert db_session.query(TransactionImport).count() == 1


def test_a_discarded_hash_stays_discarded_on_reimport(db_session, context):
    member, folio, record, row = context
    hold_rows(db_session, member.id, folio.id, record.id, [row], "held_ambiguous")
    db_session.flush()
    diff = db_session.query(SourceDifference).one()
    resolve_difference(db_session, diff.id, action="discard", actor="ops")
    db_session.commit()
    assert hold_rows(db_session, member.id, folio.id, record.id, [row], "held_ambiguous") == 0
    assert held_counts(db_session, [folio.id]) == {folio.id: 0}
    assert diff.resolution == "discard" and diff.resolved_at is not None
    db_session.flush()
    assert db_session.query(SourceDifference).count() == 1


def test_two_near_candidates_hold_the_folios_new_rows_and_repeat_does_not_duplicate(db_session, tmp_path, monkeypatch):
    from app.services.import_ import file_storage
    from tests.services.import_.source_layer.builders import cas_statement, make_member, upload

    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    member = make_member(db_session)
    upload(db_session, member, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30),
        rows=[(date(2026, 5, 4), "10", "10"), (date(2026, 5, 6), "10", "20")]))

    def later():
        result = cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31),
                               rows=[(date(2026, 5, 5), "10"), (date(2026, 5, 20), "7")])
        other = cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31),
                              folio="2002/1", rows=[(date(2026, 5, 20), "3")])
        result.schemes.extend(other.schemes)
        result.transactions.extend(other.transactions)
        result.people[0].folio_keys.extend(other.people[0].folio_keys)
        result.raw_json = json.dumps({"folios": json.loads(result.raw_json)["folios"] + json.loads(other.raw_json)["folios"]})
        return result

    confirmed = upload(db_session, member, later())
    assert confirmed.added == 1 and confirmed.held == 2 and confirmed.people[0].held == 2
    assert confirmed.skipped == 0
    folio = db_session.query(Folio).filter_by(folio_number="1001/1").one()
    assert held_counts(db_session, [folio.id]) == {folio.id: 2}
    differences = list_open_differences(db_session, member.id, "held_ambiguous")
    assert len(differences) == 2
    assert sorted(len(diff.detail["candidates"]) for diff in differences) == [0, 2]
    assert upload(db_session, member, later()).held == 2
    assert len(list_open_differences(db_session, member.id, "held_ambiguous")) == 2
