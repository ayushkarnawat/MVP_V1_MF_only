"""Merge folio facts by date, knowledge and per-fact source richness."""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Literal

from sqlalchemy.orm import Session

from app.models.folio_fact import FolioFact, FolioFactHistory
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes, hash_text

FACTS = ("nominee", "kyc", "pan_kyc", "email", "mobile", "arn", "registrar", "lien",
         "units_available", "redeem_allowed", "switch_allowed", "tax_status")
PERSONAL_FACTS = {"nominee", "email", "mobile"}
SOURCES = ("cas_cams", "cas_kfintech", "mfcentral_detailed", "mfcentral_summary")
_CAS_FIRST = ["cas_cams", "cas_kfintech", "mfcentral_detailed", "mfcentral_summary"]
_MFC_FIRST = ["mfcentral_detailed", "mfcentral_summary", "cas_cams", "cas_kfintech"]
RICHNESS: dict[str, list[str]] = {
    fact: list(_CAS_FIRST if fact in ("nominee", "registrar", "email", "mobile") else _MFC_FIRST)
    for fact in FACTS
}
RICHNESS["arn"] = list(SOURCES)
_FIELDS = ("state", "value", "value_encrypted", "value_hash", "reason", "source", "as_of", "import_id")


@dataclass(frozen=True)
class FactDraft:
    fact: str
    value: Any | None
    state: Literal["known", "unknown"]
    reason: str | None


@dataclass(frozen=True)
class FolioFactView:
    fact: str
    state: str
    value: Any | None
    reason: str | None
    source: str
    as_of: date
    updated_at: datetime
    import_id: uuid.UUID | None


def _json_default(value: object) -> str:
    if isinstance(value, Decimal):
        return str(value)
    raise TypeError("Fact values must be JSON serializable")


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False, default=_json_default)


def _rank(fact: str, source: str) -> int:
    if fact == "arn":
        return 0
    # The two CAS registrars provide the same richness for each fact.
    return RICHNESS[fact].index("cas_cams" if source == "cas_kfintech" else source)


def _view(row: FolioFact | FolioFactHistory) -> FolioFactView:
    value = json.loads(decrypt_bytes(row.value_encrypted).decode("utf-8")) if row.value_encrypted else row.value
    return FolioFactView(row.fact, row.state, value, row.reason, row.source, row.as_of,
                         row.updated_at if isinstance(row, FolioFact) else row.superseded_at, row.import_id)


def _wins(stored, *, fact, state, source, as_of):
    # A missing-field placeholder is not dated evidence against a known fact.
    # The health hook writes these even when the parser supplied no draft.
    if stored.state == "unknown" and state == "known":
        return True
    return not (as_of < stored.as_of or (state == "unknown" and stored.state == "known")
                or (as_of == stored.as_of and state == stored.state
                    and _rank(fact, source) >= _rank(fact, stored.source)))


def _adds_nominee_names(db, folio_id, fact, value, state, source):
    if fact != "nominee" or state != "known" or source not in ("cas_cams", "cas_kfintech") or not value.get("names"):
        return False
    rows = [*db.query(FolioFact).filter_by(folio_id=folio_id, fact=fact).all(),
            *db.query(FolioFactHistory).filter_by(folio_id=folio_id, fact=fact).all()]
    known = {name for row in rows if row.state == "known"
             for name in (_view(row).value.get("names") or [])}
    return bool(set(value["names"]) - known)


def brings_new_fact(db: Session, *, folio_id: uuid.UUID, draft: FactDraft,
                    source: str, as_of: date) -> bool:
    """Read-only duplicate gate, using the same merge rules as the writer."""
    stored = db.get(FolioFact, (folio_id, draft.fact))
    if stored is None:
        return draft.state == "known"
    if _wins(stored, fact=draft.fact, state=draft.state, source=source, as_of=as_of):
        current = _view(stored)
        if (draft.state, draft.value) != (current.state, current.value):
            return True
    return _adds_nominee_names(db, folio_id, draft.fact, draft.value, draft.state, source)


def write_fact(db: Session, *, folio_id: uuid.UUID, fact: str, value: Any | None,
               state: Literal["known", "unknown"], reason: str | None, source: str,
               as_of: date, import_id: uuid.UUID | None) -> FolioFact:
    if fact not in FACTS or source not in SOURCES or state not in ("known", "unknown"):
        raise ValueError("Invalid fact, source or state")
    stored = db.query(FolioFact).filter_by(folio_id=folio_id, fact=fact).with_for_update().one_or_none()
    # Older data never replaces known data. Not provided never erases a known value, even
    # from a newer or richer source. Richness only breaks equal-date ties.
    if stored is not None:
        if not _wins(stored, fact=fact, state=state, source=source, as_of=as_of):
            # Names printed by an older CAS are independent dated evidence;
            # never attach them to a newer source's registration status.
            if _adds_nominee_names(db, folio_id, fact, value, state, source):
                canonical = _canonical(value)
                db.add(FolioFactHistory(folio_id=folio_id, fact=fact, state=state,
                    value={"registered": value["registered"]},
                    value_encrypted=encrypt_bytes(canonical.encode("utf-8")),
                    value_hash=hash_text(canonical), reason=reason, source=source,
                    as_of=as_of, import_id=import_id))
                db.flush()
            return stored
    canonical = _canonical(value) if state == "known" else None
    # Preserve the previous support even when only provenance/date changes.
    if stored is not None:
        db.add(FolioFactHistory(folio_id=folio_id, fact=fact,
                               **{name: getattr(stored, name) for name in _FIELDS}))
    if stored is None:
        stored = FolioFact(folio_id=folio_id, fact=fact)
        db.add(stored)
    personal = fact in PERSONAL_FACTS and canonical is not None
    stored.value = ({"registered": value["registered"]} if personal and fact == "nominee"
                    else None if personal or state == "unknown" else json.loads(canonical))
    stored.value_encrypted = encrypt_bytes(canonical.encode("utf-8")) if personal else None
    stored.value_hash = hash_text(canonical) if personal else None
    stored.state = state
    stored.reason = ("only_yes_no" if fact == "nominee" and state == "known" and value.get("names") is None else reason)
    stored.source, stored.as_of, stored.import_id = source, as_of, import_id
    stored.updated_at = datetime.now(timezone.utc)
    db.flush()
    return stored


def read_facts(db: Session, folio_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, dict[str, FolioFactView]]:
    result = {folio_id: {} for folio_id in folio_ids}
    if folio_ids:
        for row in db.query(FolioFact).filter(FolioFact.folio_id.in_(folio_ids)).all():
            result[row.folio_id][row.fact] = _view(row)
    return result


def fact_history(db: Session, folio_id: uuid.UUID, fact: str) -> list[FolioFactView]:
    rows = db.query(FolioFactHistory).filter_by(folio_id=folio_id, fact=fact).order_by(
        FolioFactHistory.superseded_at.desc(), FolioFactHistory.id.desc()).all()
    return [_view(row) for row in rows]


def read_fact_hashes(db: Session, folio_ids: Sequence[uuid.UUID], *, before_import_ids=()) -> dict[uuid.UUID, dict[str, str | None]]:
    """Read persisted comparison hashes without accessing encrypted values."""
    result = {folio_id: {} for folio_id in folio_ids}
    if folio_ids:
        if before_import_ids:
            for row in db.query(FolioFactHistory).filter(FolioFactHistory.folio_id.in_(folio_ids)).order_by(
                    FolioFactHistory.superseded_at.desc(), FolioFactHistory.id.desc()).all():
                if row.import_id not in before_import_ids and row.fact not in result[row.folio_id]:
                    result[row.folio_id][row.fact] = row.value_hash
        for folio_id, fact, value_hash, import_id in db.query(
                FolioFact.folio_id, FolioFact.fact, FolioFact.value_hash, FolioFact.import_id).filter(
                    FolioFact.folio_id.in_(folio_ids)).all():
            if import_id not in before_import_ids:
                result[folio_id][fact] = value_hash
    return result


def read_facts_before_imports(db: Session, folio_ids: Sequence[uuid.UUID], import_ids: Sequence[uuid.UUID]):
    """Reconstruct the snapshot before parser drafts from these imports."""
    result = {folio_id: {} for folio_id in folio_ids}
    if not folio_ids:
        return result
    excluded = set(import_ids)
    history = db.query(FolioFactHistory).filter(FolioFactHistory.folio_id.in_(folio_ids)).order_by(
        FolioFactHistory.superseded_at.desc(), FolioFactHistory.id.desc()).all()
    for row in history:
        if row.import_id not in excluded and row.fact not in result[row.folio_id]:
            result[row.folio_id][row.fact] = _view(row)
    for row in db.query(FolioFact).filter(FolioFact.folio_id.in_(folio_ids)).all():
        if row.import_id not in excluded:
            result[row.folio_id][row.fact] = _view(row)
    return result


def rollback_import_facts(db: Session, import_ids: Sequence[uuid.UUID]) -> int:
    deleted = set(import_ids)
    if not deleted:
        return 0
    changed = 0
    for current in db.query(FolioFact).filter(FolioFact.import_id.in_(deleted)).all():
        history = db.query(FolioFactHistory).filter_by(folio_id=current.folio_id, fact=current.fact).order_by(
            FolioFactHistory.superseded_at.desc(), FolioFactHistory.id.desc()).all()
        previous = None
        # History also contains older CAS name evidence received later.
        # Replay the merge by statement date, not by arrival time.
        for row in sorted((row for row in history if row.import_id not in deleted),
                          key=lambda row: (row.as_of, row.superseded_at, str(row.id))):
            if previous is None or _wins(previous, fact=row.fact, state=row.state,
                                         source=row.source, as_of=row.as_of):
                previous = row
        if previous is None:
            db.delete(current)
        else:
            for name in _FIELDS:
                setattr(current, name, getattr(previous, name))
            current.updated_at = datetime.now(timezone.utc)
            db.delete(previous)
        changed += 1
    for row in db.query(FolioFactHistory).filter(FolioFactHistory.import_id.in_(deleted)).all():
        db.delete(row)
    db.flush()
    return changed
