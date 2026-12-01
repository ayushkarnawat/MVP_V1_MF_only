"""Stable source IDs take precedence over transaction values."""

import uuid

from sqlalchemy.orm import Session

from app.models.enums import TransactionOrigin, TransactionType
from app.models.transaction import Transaction
from app.services.import_.parser import NormalizedTransaction
from app.services.import_.source_rows import TYPE_FAMILIES


def near_candidates(saved: list[Transaction], row: NormalizedTransaction, taken: set[uuid.UUID]) -> list[Transaction]:
    return [txn for txn in saved
            if txn.id not in taken and txn.origin != TransactionOrigin.CAS_OPENING
            and (txn.type == TransactionType.REVERSAL) == (row.is_reversal or row.txn_type == TransactionType.REVERSAL)
            and txn.amount == row.amount and txn.units == row.units
            and not (txn.date == row.txn_date and txn.type == row.txn_type
                     and txn.balance_units is not None and row.balance is not None
                     and txn.balance_units != row.balance)
            and (txn.external_ref is None or row.external_ref is None or txn.external_ref == row.external_ref)
            and ((txn.type != row.txn_type and any(txn.type in family and row.txn_type in family for family in TYPE_FAMILIES))
                 or abs((txn.date - row.txn_date).days) <= 3)]


def pair_reversals(rows: list[NormalizedTransaction], saved: list[Transaction]) -> tuple[list[NormalizedTransaction], list[NormalizedTransaction]]:
    originals = [row for row in rows if not row.is_reversal and row.txn_type != TransactionType.REVERSAL]
    saved_originals = [txn for txn in saved if txn.type != TransactionType.REVERSAL
                       and txn.origin != TransactionOrigin.CAS_OPENING]
    complete, orphans = [], []
    for row in rows:
        if not row.is_reversal and row.txn_type != TransactionType.REVERSAL:
            complete.append(row)
            continue
        incoming = [original for original in originals if (original.folio, original.amc) == (row.folio, row.amc)]
        by_ref = row.reverses_ref is not None and (
            any(original.external_ref == row.reverses_ref for original in incoming)
            or any(txn.external_ref == row.reverses_ref for txn in saved_originals))
        by_values = (any(original.units == row.units and original.amount == row.amount
                         and original.txn_date <= row.txn_date for original in incoming)
                     or any(txn.units == row.units and txn.amount == row.amount and txn.date <= row.txn_date
                            for txn in saved_originals))
        (complete if by_ref or by_values else orphans).append(row)
    return complete, orphans


def match_by_ref(
    db: Session, folio_id: uuid.UUID, rows: list[NormalizedTransaction],
) -> tuple[list[tuple[NormalizedTransaction, Transaction]], list[NormalizedTransaction]]:
    refs = {row.external_ref for row in rows if row.external_ref is not None}
    if not refs:
        return [], list(rows)
    saved = db.query(Transaction).filter(
        Transaction.folio_id == folio_id, Transaction.external_ref.in_(refs),
        Transaction.origin != TransactionOrigin.CAS_OPENING,
    ).all()
    # Queries cannot see same-confirm inserts while autoflush is disabled.
    saved.extend(txn for txn in db.new if isinstance(txn, Transaction)
                 and txn.folio_id == folio_id and txn.external_ref in refs
                 and txn.origin != TransactionOrigin.CAS_OPENING)
    by_ref = {txn.external_ref: txn for txn in saved}
    matches, remaining = [], []
    for row in rows:
        if row.external_ref is not None and row.external_ref in by_ref:
            matches.append((row, by_ref[row.external_ref]))
        else:
            remaining.append(row)
    return matches, remaining
