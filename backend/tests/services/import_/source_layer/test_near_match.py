"""T4: only a unique, unused near candidate may be linked."""

import uuid
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import TransactionOrigin, TransactionType
from app.models.transaction import Transaction
from app.services.import_.matching import near_candidates
from app.services.import_.source_rows import SourceRow, normalise_row


def row(**changes):
    return replace(normalise_row(SourceRow(
        folio="1001/1", amc="Alpha Mutual Fund", scheme_name="Alpha Flexi Cap Fund - Direct Plan - Growth",
        isin="INF900A01010", amfi="900001", scheme_type="EQUITY", txn_date=date(2026, 5, 5),
        txn_type=TransactionType.PURCHASE, description="Purchase", amount=Decimal("500"),
        units=Decimal("10"), nav=Decimal("50"), person_key="p1", route="mfcentral",
    )), **changes)


def saved(**changes):
    fields = dict(id=uuid.uuid4(), date=date(2026, 5, 4), type=TransactionType.PURCHASE,
                  amount=Decimal("500"), units=Decimal("10"), external_ref=None,
                  origin=TransactionOrigin.CAS_ROW)
    return Transaction(**(fields | changes))


def test_near_candidates_exclude_taken_openings_and_different_refs():
    candidate = saved()
    assert near_candidates([candidate], row(), set()) == [candidate]
    assert near_candidates([candidate], row(), {candidate.id}) == []
    assert near_candidates([saved(origin=TransactionOrigin.CAS_OPENING)], row(), set()) == []
    assert near_candidates([saved(external_ref="other")], row(external_ref="new"), set()) == []
    assert near_candidates([saved(units=Decimal("11"))], row(), set()) == []


def test_a_different_cas_running_balance_is_not_a_near_match():
    assert near_candidates([saved(date=date(2026, 5, 5), balance_units=Decimal("10"))],
                           row(balance=Decimal("20")), set()) == []


@pytest.mark.parametrize("label,day,added", [(TransactionType.PURCHASE_SIP, 5, 0),
                                           (TransactionType.PURCHASE, 6, 0),
                                           (TransactionType.PURCHASE, 9, 1)])
def test_unique_near_match_by_label_or_date_is_linked_not_added(db_session, tmp_path, monkeypatch, label, day, added):
    from app.services.import_ import file_storage
    from app.models.source_difference import SourceDifference
    from tests.services.import_.source_layer.builders import cas_statement, make_member, upload

    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    member = make_member(db_session)
    first = cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=[(date(2026, 5, 5), "10", "10")])
    first.transactions[0].txn_type = label
    upload(db_session, member, first)
    later = cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=[(date(2026, 5, day), "10")])
    later.transactions[0].external_ref = "ALPHA|1001/1|U1"
    later.transactions[0].route = "mfcentral"
    result = upload(db_session, member, later)
    assert result.added == added and result.held == 0
    assert db_session.query(SourceDifference).filter_by(kind="near_link").count() == (1 - added)
    if not added:
        transaction = db_session.query(Transaction).one()
        assert transaction.type == label and transaction.external_ref == "ALPHA|1001/1|U1"


def test_exact_match_has_priority_over_a_near_candidate(db_session, tmp_path, monkeypatch):
    from app.services.import_ import file_storage
    from app.models.source_difference import SourceDifference
    from tests.services.import_.source_layer.builders import cas_statement, make_member, upload

    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    member = make_member(db_session)
    upload(db_session, member, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30),
        rows=[(date(2026, 5, 4), "10", "10"), (date(2026, 5, 6), "10", "20")]))
    later = cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31),
                          rows=[(date(2026, 5, 5), "10"), (date(2026, 5, 6), "10")])
    result = upload(db_session, member, later)
    assert result.added == 0 and result.held == 0 and result.skipped == 2
    assert db_session.query(SourceDifference).filter_by(kind="near_link").count() == 1


@pytest.mark.parametrize("days", [1, 2, 3])
@pytest.mark.parametrize("kind", [TransactionType.PURCHASE, TransactionType.PURCHASE_SIP])
def test_different_running_balances_veto_near_matches_across_window(days, kind):
    candidate = saved(date=date(2026, 5, 5 - days), type=kind, balance_units=Decimal("10"))
    assert near_candidates([candidate], row(balance=Decimal("20")), set()) == []
