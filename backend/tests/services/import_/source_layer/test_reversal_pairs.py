"""T6: an orphan reversal waits; complete pairs survive either route."""

import uuid
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import TransactionOrigin, TransactionType
from app.models.transaction import Transaction
from app.services.import_.matching import pair_reversals, near_candidates
from app.services.import_.source_rows import SourceRow, normalise_row


def row(**changes):
    return replace(normalise_row(SourceRow(
        folio="1001/1", amc="Alpha Mutual Fund", scheme_name="Alpha Flexi Cap Fund - Direct Plan - Growth",
        isin="INF900A01010", amfi="900001", scheme_type="EQUITY", txn_date=date(2026, 5, 5),
        txn_type=TransactionType.PURCHASE, description="Purchase", amount=Decimal("500"),
        units=Decimal("10"), nav=Decimal("50"), person_key="p1", external_ref="U1",
    )), **changes)


def test_pairs_by_ref_or_earlier_equal_values_and_does_not_mutate_rows():
    original = row()
    reversal = row(txn_type=TransactionType.REVERSAL, is_reversal=True, external_ref="U2", reverses_ref="U1")
    assert pair_reversals([reversal, original], []) == ([reversal, original], [])
    assert pair_reversals([original, replace(reversal, reverses_ref=None)], [])[1] == []
    assert pair_reversals([reversal], []) == ([], [reversal])
    assert pair_reversals([replace(original, folio="other"), reversal], [])[1] == [reversal]


def test_saved_original_can_complete_pair_but_openings_and_reversals_cannot():
    reversal = row(txn_type=TransactionType.REVERSAL, external_ref="U2", reverses_ref="U1")
    saved = Transaction(id=uuid.uuid4(), type=TransactionType.PURCHASE, external_ref=None,
        date=date(2026, 5, 4), amount=Decimal("500"), units=Decimal("10"), origin=TransactionOrigin.CAS_ROW)
    assert pair_reversals([reversal], [saved]) == ([reversal], [])
    saved.origin = TransactionOrigin.CAS_OPENING
    assert pair_reversals([reversal], [saved])[1] == [reversal]
    saved.origin, saved.type = TransactionOrigin.CAS_ROW, TransactionType.REVERSAL
    assert pair_reversals([reversal], [saved])[1] == [reversal]


def test_reversal_is_not_a_near_match_to_its_original():
    original = Transaction(id=uuid.uuid4(), type=TransactionType.PURCHASE, external_ref=None,
        date=date(2026, 5, 5), amount=Decimal("500"), units=Decimal("10"), origin=TransactionOrigin.CAS_ROW)
    assert near_candidates([original], row(txn_type=TransactionType.REVERSAL), set()) == []


@pytest.mark.parametrize("case,added,held", [("pair", 2, 0), ("saved", 1, 0),
    ("orphan", 0, 1), ("ambiguous", 0, 2), ("cas", 2, 0)])
def test_reversal_imports_keep_complete_pairs_and_hold_orphans(db_session, tmp_path, monkeypatch, case, added, held):
    from app.services.import_ import file_storage
    from app.models.source_difference import SourceDifference
    from tests.services.import_.source_layer.builders import cas_statement, make_member, upload

    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    member = make_member(db_session)
    if case in ("saved", "ambiguous"):
        rows = ([(date(2026, 5, 4), "10", "10"), (date(2026, 5, 6), "10", "20")]
                if case == "ambiguous" else [(date(2026, 5, 5), "10", "10")])
        upload(db_session, member, cas_statement(start=date(2026, 4, 1), end=date(2026, 6, 30), rows=rows))
    result = cas_statement(start=date(2026, 4, 1), end=date(2026, 7, 31), rows=[(date(2026, 5, 5), "10")])
    original = result.transactions[0]
    reversal = replace(original, txn_date=date(2026, 5, 7), txn_type=TransactionType.REVERSAL,
                       is_reversal=case != "cas", external_ref="U2" if case != "cas" else None,
                       reverses_ref="U1" if case != "cas" else None)
    if case == "cas":
        original.balance, reversal.balance = Decimal("10"), Decimal("0")
    else:
        original.external_ref = "U1"
        original.route = reversal.route = "mfcentral"
    result.transactions = [reversal] if case in ("saved", "orphan") else [original, reversal]
    result.schemes[0].transaction_count = len(result.transactions)
    confirmed = upload(db_session, member, result)
    assert confirmed.added == added and confirmed.held == held
    if held:
        assert db_session.query(SourceDifference).filter_by(kind="held_reversal", resolved_at=None).count() == 1
    if case == "ambiguous":
        assert db_session.query(Transaction).count() == 2
