"""Statement coverage derived from confirmed member imports."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Literal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.imports import Import, ImportStatus
from app.models.enums import SourceCasType
from app.models.folio import Folio, normalise_folio_key
from app.models.member_coverage import MemberCoverage, FolioSighting
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport

Source = Literal["cas", "mfcentral"]


@dataclass(frozen=True)
class MemberCoverageView:
    source: str
    first_date: date | None
    covered_to: date | None
    last_import_id: uuid.UUID | None
    folios_seen: int


@dataclass(frozen=True)
class MissingFolio:
    folio_id: uuid.UUID
    last_seen_as_of: date
    seen_by: list[str]


def source_of(import_rec: Import) -> Source | None:
    if import_rec.source_cas_type in (SourceCasType.CAMS, SourceCasType.KFINTECH):
        return "cas"
    if import_rec.source_cas_type == SourceCasType.MFCENTRAL:
        return "mfcentral"
    return None


def _end(record: Import) -> date | None:
    return record.statement_to_date or (record.confirmed_at.date() if record.confirmed_at else None)


def _time(record: Import) -> datetime:
    return (record.confirmed_at or record.uploaded_at).replace(tzinfo=timezone.utc)


def _imports(db: Session, member_id: uuid.UUID) -> list[Import]:
    return db.query(Import).filter_by(household_member_id=member_id, status=ImportStatus.CONFIRMED).all()


def _folios_of_import(db: Session, record: Import) -> set[uuid.UUID]:
    ids = {folio_id for (folio_id,) in db.query(Transaction.folio_id).join(
        TransactionImport, (TransactionImport.transaction_id == Transaction.id)
        & (TransactionImport.transaction_date == Transaction.date)).join(Folio, Folio.id == Transaction.folio_id).filter(
        TransactionImport.import_id == record.id, Folio.household_member_id == record.household_member_id).all()}
    # Quiet statements can contain a folio without any transaction link.
    entries = (record.raw_parser_output or {}).get("folios") or []
    for folio, scheme in db.query(Folio, Scheme).join(Scheme, Scheme.id == Folio.scheme_id).filter(
            Folio.household_member_id == record.household_member_id).all():
        for entry in entries:
            if normalise_folio_key(entry.get("folio") or "") != folio.folio_key:
                continue
            for raw in entry.get("schemes") or []:
                if raw.get("isin") and (scheme.isin or scheme.isin_reinvest):
                    same = raw["isin"] in (scheme.isin, scheme.isin_reinvest)
                elif raw.get("amfi") and scheme.amfi_code:
                    same = str(raw["amfi"]) == scheme.amfi_code
                else:
                    same = (raw.get("scheme") or "").casefold() == scheme.name.casefold()
                if same:
                    ids.add(folio.id)
    return ids


def update_coverage(db: Session, member_id: uuid.UUID, import_rec: Import) -> None:
    source = source_of(import_rec)
    if source is None or import_rec.status != ImportStatus.CONFIRMED:
        return
    if import_rec.household_member_id != member_id:
        raise ValueError("Import belongs to another member")
    records = [record for record in _imports(db, member_id) if source_of(record) == source]
    latest = max(records, key=lambda record: (_end(record) or date.min, _time(record), str(record.id)))
    first = db.query(func.min(Transaction.date)).join(
        TransactionImport, (TransactionImport.transaction_id == Transaction.id)
        & (TransactionImport.transaction_date == Transaction.date)).join(Folio, Folio.id == Transaction.folio_id).filter(
        TransactionImport.import_id.in_([record.id for record in records]), Folio.household_member_id == member_id).scalar()
    row = db.get(MemberCoverage, (member_id, source))
    if row is None:
        row = MemberCoverage(member_id=member_id, source=source)
        db.add(row)
    row.first_date = min((value for value in (row.first_date, first) if value is not None), default=None)
    end = _end(latest)
    if row.covered_to is None or (end is not None and end >= row.covered_to):
        row.covered_to, row.last_import_id = end, latest.id
        row.folios_seen = len(_folios_of_import(db, latest))
    row.updated_at = datetime.now(timezone.utc)
    db.flush()


def coverage_for_member(db: Session, member_id: uuid.UUID) -> list[MemberCoverageView]:
    rows = db.query(MemberCoverage).filter_by(member_id=member_id).order_by(MemberCoverage.source).all()
    return [MemberCoverageView(row.source, row.first_date, row.covered_to, row.last_import_id, row.folios_seen) for row in rows]


def last_route(db: Session, member_id: uuid.UUID) -> Source | None:
    rows = db.query(MemberCoverage).filter_by(member_id=member_id).all()
    if not rows:
        return None
    return max(rows, key=lambda row: (row.covered_to or date.min, row.updated_at.replace(tzinfo=timezone.utc))).source


def record_sightings(db: Session, import_rec: Import, folio_ids: Sequence[uuid.UUID]) -> None:
    source, end = source_of(import_rec), _end(import_rec)
    if source is None or end is None:
        return
    for folio_id in set(folio_ids):
        folio = db.get(Folio, folio_id)
        if folio is None or folio.household_member_id != import_rec.household_member_id:
            raise ValueError("Folio belongs to another member")
        sighting = db.get(FolioSighting, (folio_id, source))
        if sighting is None:
            sighting = FolioSighting(folio_id=folio_id, source=source, as_of=end, import_id=import_rec.id)
            db.add(sighting)
        elif end >= sighting.as_of:
            sighting.as_of, sighting.import_id = end, import_rec.id
        if folio.last_seen_as_of is None or end >= folio.last_seen_as_of:
            folio.last_seen_as_of = end
            folio.last_seen_source = import_rec.source_cas_type.value
            folio.last_seen_import_id = import_rec.id
    db.flush()


def rebuild_coverage(db: Session, member_id: uuid.UUID) -> None:
    folios = db.query(Folio).filter_by(household_member_id=member_id).all()
    db.query(MemberCoverage).filter_by(member_id=member_id).delete(synchronize_session="fetch")
    db.query(FolioSighting).filter(FolioSighting.folio_id.in_([folio.id for folio in folios])).delete(synchronize_session="fetch")
    for folio in folios:
        folio.last_seen_as_of, folio.last_seen_source = None, None
        folio.last_seen_import_id = None
    db.flush()
    records = sorted(_imports(db, member_id), key=lambda record: (_end(record) or date.min, _time(record), str(record.id)))
    for record in records:
        update_coverage(db, member_id, record)
        record_sightings(db, record, list(_folios_of_import(db, record)))


def missing_folios(db: Session, member_id: uuid.UUID, *, source: Source) -> list[MissingFolio]:
    coverage = db.get(MemberCoverage, (member_id, source))
    if coverage is None or coverage.covered_to is None:
        return []
    sightings = db.query(FolioSighting).join(Folio, Folio.id == FolioSighting.folio_id).filter(
        Folio.household_member_id == member_id).all()
    return [MissingFolio(row.folio_id, row.as_of, sorted(other.source for other in sightings if other.folio_id == row.folio_id))
            for row in sightings if row.source == source and row.as_of < coverage.covered_to]


def latest_statement_end(db: Session, member_id: uuid.UUID) -> date | None:
    rows = coverage_for_member(db, member_id)
    if rows:
        return max((row.covered_to for row in rows if row.covered_to is not None), default=None)
    return db.query(func.max(Import.statement_to_date)).filter(
        Import.household_member_id == member_id,
        Import.status == ImportStatus.CONFIRMED,
    ).scalar()
