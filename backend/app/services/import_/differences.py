"""Record source differences and explicitly resolve held transactions."""

import hashlib
import json
import uuid
from collections.abc import Sequence
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.enums import TransactionOrigin, TransactionType
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.import_.matching import near_candidates
from app.services.import_.parser import NormalizedTransaction


def _row_fields(row: NormalizedTransaction) -> dict:
    # Deliberately omit free text, person keys and investor data.
    return {"date": row.txn_date.isoformat(), "type": row.txn_type.value,
            **{key: str(getattr(row, key)) if getattr(row, key) is not None else None
               for key in ("amount", "units", "nav", "balance", "stamp_duty")},
            "external_ref": row.external_ref, "route": row.route,
            "is_reversal": row.is_reversal, "reverses_ref": row.reverses_ref}


def _row_hash(folio_id: uuid.UUID, row: NormalizedTransaction) -> str:
    values = [str(folio_id), row.txn_date.isoformat(), str(row.amount), str(row.units), row.txn_type.value, row.external_ref]
    return hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()


def _existing(db: Session, folio_id: uuid.UUID, kind: str, row_hash: str) -> SourceDifference | None:
    pending = next((diff for diff in db.new if isinstance(diff, SourceDifference)
                    and (diff.folio_id, diff.kind, diff.row_hash) == (folio_id, kind, row_hash)), None)
    return pending if pending is not None else db.query(SourceDifference).filter_by(
        folio_id=folio_id, kind=kind, row_hash=row_hash).one_or_none()


def log_near_link(db: Session, member_id: uuid.UUID, folio_id: uuid.UUID, import_id: uuid.UUID,
                  row: NormalizedTransaction, saved: Transaction) -> None:
    digest = _row_hash(folio_id, row)
    if _existing(db, folio_id, "near_link", digest) is None:
        db.add(SourceDifference(id=uuid.uuid4(), member_id=member_id, folio_id=folio_id, import_id=import_id,
            kind="near_link", row_hash=digest, detail={"rows": [_row_fields(row)], "candidates": [str(saved.id)]},
            resolved_at=datetime.now(timezone.utc), resolution="link"))


def hold_rows(db: Session, member_id: uuid.UUID, folio_id: uuid.UUID, import_id: uuid.UUID,
              rows: list[NormalizedTransaction], kind: str) -> int:
    if kind not in ("held_ambiguous", "held_reversal"):
        raise ValueError("Invalid hold kind")
    saved = db.query(Transaction).filter_by(folio_id=folio_id).all()
    count = 0
    for row in rows:
        digest = _row_hash(folio_id, row)
        existing = _existing(db, folio_id, kind, digest)
        if existing is not None and (existing.resolved_at is None or existing.resolution == "discard"):
            continue
        detail = {"rows": [_row_fields(row)], "candidates": [str(txn.id) for txn in near_candidates(saved, row, set())]}
        if existing is None:
            db.add(SourceDifference(id=uuid.uuid4(), member_id=member_id, folio_id=folio_id,
                import_id=import_id, kind=kind, row_hash=digest, detail=detail))
        else:
            # Reopen add/link resolutions if needed, but a discard is permanent for this hash.
            existing.import_id, existing.detail = import_id, detail
            existing.resolved_at, existing.resolution = None, None
        count += 1
    return count


def list_open_differences(db: Session, member_id: uuid.UUID | None = None,
                          kind: str | None = None) -> list[SourceDifference]:
    # Include reopened entries whose resolved_at change has not flushed yet.
    query = db.query(SourceDifference)
    if member_id is not None:
        query = query.filter_by(member_id=member_id)
    if kind is not None:
        query = query.filter_by(kind=kind)
    rows = query.all()
    rows.extend(diff for diff in db.new if isinstance(diff, SourceDifference)
                and diff.resolved_at is None and (member_id is None or diff.member_id == member_id)
                and (kind is None or diff.kind == kind))
    return [diff for diff in rows if diff.resolved_at is None]


def held_counts(db: Session, folio_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, int]:
    counts = dict.fromkeys(folio_ids, 0)
    for diff in list_open_differences(db):
        if diff.folio_id in counts and diff.kind in ("held_ambiguous", "held_reversal"):
            counts[diff.folio_id] += len(diff.detail["rows"])
    return counts


def resolve_difference(db: Session, difference_id: uuid.UUID, *, action: Literal["add", "link", "discard"],
                       link_to: uuid.UUID | None = None, actor: str) -> None:
    diff = db.query(SourceDifference).filter_by(id=difference_id).with_for_update().one_or_none()
    if diff is None or diff.kind not in ("held_ambiguous", "held_reversal"):
        raise ValueError("Held difference not found")
    if diff.resolved_at is not None:
        return
    if action not in ("add", "link", "discard"):
        raise ValueError("Invalid resolution")
    target = None
    if action == "link":
        target = db.query(Transaction).filter_by(id=link_to, folio_id=diff.folio_id).one_or_none()
        if target is None or target.origin == TransactionOrigin.CAS_OPENING:
            raise ValueError("Link target must be a transaction in the same folio")
        if any(target.external_ref is not None and row["external_ref"] is not None
               and target.external_ref != row["external_ref"] for row in diff.detail["rows"]):
            raise ValueError("Link target has a different source reference")
    if action != "discard":
        for row in diff.detail["rows"]:
            txn = target
            if txn is None and row["external_ref"] is not None:
                txn = db.query(Transaction).filter_by(folio_id=diff.folio_id, external_ref=row["external_ref"]).one_or_none()
            if txn is None:
                on = date.fromisoformat(row["date"])
                amount, units = Decimal(row["amount"]), Decimal(row["units"])
                top = db.query(func.max(Transaction.occurrence)).filter_by(
                    folio_id=diff.folio_id, date=on, amount=amount, units=units, type=TransactionType(row["type"])).scalar() or 0
                txn = Transaction(id=uuid.uuid4(), folio_id=diff.folio_id, import_id=diff.import_id,
                    date=on, type=TransactionType(row["type"]), amount=amount, units=units,
                    nav=Decimal(row["nav"]) if row["nav"] is not None else Decimal("0"),
                    stamp_duty=Decimal(row["stamp_duty"]) if row["stamp_duty"] is not None else None,
                    balance_units=Decimal(row["balance"]) if row["balance"] is not None else None,
                    external_ref=row["external_ref"], origin=TransactionOrigin.CAS_ROW, occurrence=top + 1)
                db.add(txn)
                db.flush()
            elif txn.external_ref is None:
                txn.external_ref = row["external_ref"]
            if db.get(TransactionImport, (txn.id, diff.import_id)) is None:
                db.add(TransactionImport(transaction_id=txn.id, transaction_date=txn.date, import_id=diff.import_id))
                db.flush()
    diff.resolved_at = datetime.now(timezone.utc)
    diff.resolution = action
    diff.detail = {**diff.detail, "resolved_by": actor}
