"""Compare each last sighting only with newer statements of its registrar."""

import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import and_, case
from sqlalchemy.orm import Session

from app.models.enums import ImportStatus
from app.models.folio import Folio
from app.models.imports import Import
from app.models.transaction import Transaction
from app.services.dashboard.holdings import _process_folio_lots
from app.services.lot_rules import LOT_CONSUMING_TYPES


@dataclass(frozen=True)
class MissingFolio:
    folio_id: uuid.UUID
    last_seen_as_of: date
    last_seen_source: str
    newer_import_id: uuid.UUID
    newer_to: date
    last_units: Decimal


def missing_folios(db: Session, member_id: uuid.UUID) -> list[MissingFolio]:
    records = db.query(Import).filter(
        Import.household_member_id == member_id, Import.status == ImportStatus.CONFIRMED,
        Import.statement_to_date.isnot(None), Import.source_cas_type.isnot(None)).all()
    newest = {}

    def order(record):
        timestamp = record.confirmed_at or record.uploaded_at or datetime.min
        return record.statement_to_date, timestamp.replace(tzinfo=timezone.utc), str(record.id)

    for record in records:
        source = record.source_cas_type.value
        if source not in newest or order(record) > order(newest[source]):
            newest[source] = record
    rows = db.query(Folio, Transaction).outerjoin(Transaction, and_(
        Transaction.folio_id == Folio.id, Transaction.date <= Folio.last_seen_as_of)).filter(
            Folio.household_member_id == member_id, Folio.last_seen_as_of.isnot(None),
            Folio.missing_dismissed_at.is_(None)).order_by(
                Folio.id, Transaction.date,
                case((Transaction.type.in_(LOT_CONSUMING_TYPES), 1), else_=0), Transaction.id).all()
    folios = {}
    transactions = defaultdict(list)
    for folio, transaction in rows:
        folios[folio.id] = folio
        if transaction is not None:
            transactions[folio.id].append(transaction)
    result = []
    for folio in folios.values():
        latest = newest.get(folio.last_seen_source)
        if latest is None or latest.id == folio.last_seen_import_id or latest.statement_to_date <= folio.last_seen_as_of:
            continue
        units = _process_folio_lots(transactions[folio.id])[0]
        if units > Decimal("0.001"):
            result.append(MissingFolio(folio.id, folio.last_seen_as_of, folio.last_seen_source,
                                       latest.id, latest.statement_to_date, units))
    return result
