"""Stable source IDs take precedence over transaction values."""

import uuid

from sqlalchemy.orm import Session

from app.models.enums import TransactionOrigin
from app.models.transaction import Transaction
from app.services.import_.parser import NormalizedTransaction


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
