"""Source-neutral observations using the shared fact storage contract."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from sqlalchemy.orm import Session

from app.models.enums import ImportStatus, SourceCasType
from app.models.folio import Folio
from app.models.folio_fact import FolioFact
from app.models.imports import Import
from app.services.import_ import facts
from app.services.import_.people import NomineeEntry


@dataclass(frozen=True)
class NomineeObservation:
    state: Literal["named", "none", "yes_no_only"]
    present: bool | None
    names: tuple[NomineeEntry, ...] = field(default=(), repr=False)


@dataclass(frozen=True)
class FolioObservation:
    folio_id: uuid.UUID
    source: str
    as_of: date
    nominee: NomineeObservation | None = field(repr=False)
    kyc: str | None
    pan_kyc: str | None
    email: str | None = field(repr=False)
    mobile: str | None = field(repr=False)
    email_from_request: bool


def merge_nominee(existing: dict | None, obs: NomineeObservation) -> dict:
    # Keep P1-0b's registered/names contract; it is shared with other lanes.
    names = None
    if obs.state == "named":
        names = [entry.name for entry in obs.names]
    elif obs.state == "yes_no_only" and obs.present and existing:
        names = existing.get("names")
    return {"registered": False if obs.state == "none" else obs.present, "names": names}


def _source(record: Import, observation: FolioObservation) -> str:
    if observation.source in ("cas_detailed", "cas_summary", "cas_cams", "cas_kfintech"):
        if record.source_cas_type not in (SourceCasType.CAMS, SourceCasType.KFINTECH):
            raise ValueError("Observation source does not match import")
        return "cas_cams" if record.source_cas_type == SourceCasType.CAMS else "cas_kfintech"
    if observation.source in ("mfcentral_detailed", "mfcentral_summary") and record.source_cas_type == SourceCasType.MFCENTRAL:
        return observation.source
    raise ValueError("Observation source does not match import")


def record_observations(db: Session, *, import_id: uuid.UUID, observations: Sequence[FolioObservation]) -> None:
    record = db.get(Import, import_id)
    if record is None or record.status != ImportStatus.CONFIRMED:
        raise ValueError("Observations require a confirmed import")
    ids = [obs.folio_id for obs in observations]
    folios = {row.id: row for row in db.query(Folio).filter(Folio.id.in_(ids)).all()} if ids else {}
    for obs in observations:
        if obs.folio_id not in folios or folios[obs.folio_id].household_member_id != record.household_member_id:
            raise ValueError("Folio belongs to another member")
        _source(record, obs)
        if record.statement_to_date is not None and obs.as_of != record.statement_to_date:
            raise ValueError("Observation date does not match import")
    existing = facts.read_facts(db, ids)
    # post_import may already have written the parser's initial drafts for this
    # import. Complete those drafts once; never bypass another import's merge.
    current = {(row.folio_id, row.fact): row for row in db.query(FolioFact).filter(
        FolioFact.folio_id.in_(ids), FolioFact.import_id == import_id).all()} if ids else {}
    for obs in observations:
        source = _source(record, obs)
        previous = existing[obs.folio_id].get("nominee")
        nominee = merge_nominee(previous.value if previous else None, obs.nominee) if obs.nominee else None
        summary = obs.source.endswith("summary")
        values = {
            "nominee": (nominee, "summary_statement" if summary else "not_in_source"),
            "kyc": (obs.kyc.strip().lower().replace(" ", "_") if obs.kyc else None, "not_in_source"),
            "pan_kyc": (obs.pan_kyc.strip().lower().replace(" ", "_") if obs.pan_kyc else None, "not_in_source"),
            "email": (obs.email or None, "from_request" if obs.email and obs.email_from_request else "not_in_source" if not obs.email else None),
            "mobile": (obs.mobile if source.startswith("mfcentral") else None, "not_in_source"),
        }
        for fact, (value, reason) in values.items():
            row = current.pop((obs.folio_id, fact), None)
            if row is not None and (value is not None or row.state == "unknown"):
                db.delete(row)
                db.flush()
            facts.write_fact(db, folio_id=obs.folio_id, fact=fact, value=value,
                             state="known" if value is not None else "unknown",
                             reason=reason if value is None or fact == "email" else None,
                             source=source, as_of=obs.as_of, import_id=import_id)
        folio = folios[obs.folio_id]
        if folio.last_seen_as_of is None or obs.as_of >= folio.last_seen_as_of:
            folio.last_seen_as_of = obs.as_of
            folio.last_seen_source = record.source_cas_type.value
            folio.last_seen_import_id = import_id
    db.flush()
