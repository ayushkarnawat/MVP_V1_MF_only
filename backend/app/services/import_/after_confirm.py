"""Complete per-person folio observations inside the confirm transaction."""

import logging
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import SourceCasType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.services.import_.folio_observations import FolioObservation, NomineeObservation, record_observations
from app.services.import_.parser import ParseResult, SchemeKey
from app.services.import_.people import NomineeEntry, folio_key
from app.services.import_.change_summary import build_change_summary
from app.services.import_.schemas import ChangeSummaryOut
from app.services.folio_health.view import FolioHealthSnapshot

logger = logging.getLogger(__name__)
_NOT_CAPTURED = object()


def capture_health_snapshot(db: Session, *, user_id: uuid.UUID, now: datetime,
                            before_import_ids=()) -> FolioHealthSnapshot | None:
    from app.services.folio_health.view import health_view

    try:
        return health_view(db, user_id=user_id, member_id=None, now=now,
                           _before_import_ids=before_import_ids)
    except Exception as error:
        logger.warning("Folio health snapshot failed (%s)", type(error).__name__)
        return None


@dataclass(frozen=True)
class ConfirmedPerson:
    import_id: uuid.UUID
    member_id: uuid.UUID
    folio_ids: Sequence[uuid.UUID]
    folios_by_key: Mapping[SchemeKey, uuid.UUID] = field(default_factory=dict, repr=False)


def after_confirm(db: Session, *, user_id: uuid.UUID, people: Sequence[ConfirmedPerson],
                  parse_result: ParseResult, before_values: Mapping[uuid.UUID, Decimal | None],
                  now: datetime, warnings: list[str] | None = None,
                  before_health=_NOT_CAPTURED) -> dict[uuid.UUID, ChangeSummaryOut]:
    from app.models.user import HouseholdMember
    from app.services.folio_health.fix import clear_fix_marks_for_import
    from app.services.folio_health.view import notify_folio_health_changes

    # Confirm supplies a snapshot taken before transactions, units checks and
    # sightings change. Direct callers can still reconstruct pre-draft facts.
    if before_health is _NOT_CAPTURED:
        before_health = capture_health_snapshot(db, user_id=user_id, now=now,
                                               before_import_ids=[p.import_id for p in people])
    if before_health is not None:
        before_health._import_id = people[0].import_id if people else None

    for person in people:
        record = db.get(Import, person.import_id)
        member = db.get(HouseholdMember, person.member_id)
        if record is None or record.household_member_id != person.member_id or member is None or member.user_id != user_id:
            raise ValueError("Import belongs to another member or account")
        if record.statement_to_date is None:
            continue
        rows = db.query(Folio, Scheme).join(Scheme, Scheme.id == Folio.scheme_id).filter(
            Folio.id.in_(person.folio_ids)).all()
        if len(rows) != len(set(person.folio_ids)) or any(f.household_member_id != person.member_id for f, _ in rows):
            raise ValueError("Folio belongs to another member")
        observations = []
        for folio, scheme in rows:
            parsed = next((s for s in parse_result.schemes if person.folios_by_key.get(s.key) == folio.id), None)
            if parsed is None:
                parsed = next((s for s in parse_result.schemes if folio_key(s.folio) == folio.folio_key
                               and s.amc == scheme.amc_name), None)
            if parsed is None:
                raise ValueError("Observed folio is absent from parsed statement")
            printed = parse_result.folio_facts.get((parsed.amc, folio.folio_key))
            nominee = None
            if printed and printed.printed and printed.nominees is not None:
                nominee = NomineeObservation("named" if printed.nominees else "none", bool(printed.nominees),
                                             tuple(printed.nominees))
            elif (draft := parsed.facts.get("nominee")) and draft.state == "known":
                names = draft.value.get("names")
                present = draft.value["registered"]
                nominee = NomineeObservation("named" if names else "yes_no_only", present,
                                             tuple(NomineeEntry(n) for n in names or []))

            def status(fact):
                value = getattr(printed, fact, None)
                draft = parsed.facts.get(fact)
                return value or (draft.value if draft and draft.state == "known" else None)

            route = "mfcentral" if record.source_cas_type == SourceCasType.MFCENTRAL else "cas"
            detail = "summary" if str(parse_result.cas_type).split(".")[-1].upper() == "SUMMARY" else "detailed"
            observations.append(FolioObservation(
                folio.id, f"{route}_{detail}", record.statement_to_date, nominee,
                status("kyc"), status("pan_kyc"), parse_result.investor.email,
                parse_result.investor.mobile, route == "cas"))
        # Required sightings survive optional encrypted-detail failures (T13).
        for folio, _ in rows:
            if folio.last_seen_as_of is None or record.statement_to_date >= folio.last_seen_as_of:
                folio.last_seen_as_of = record.statement_to_date
                folio.last_seen_source = record.source_cas_type.value if record.source_cas_type else None
                folio.last_seen_import_id = record.id
        db.flush()
        try:
            with db.begin_nested():
                record_observations(db, import_id=record.id, observations=observations)
                clear_fix_marks_for_import(db, import_id=record.id)
        except Exception as error:
            logger.warning("Folio observations update failed (%s)", type(error).__name__)
            from app.services.import_.post_import import DETAILS_WARNING

            if warnings is not None and DETAILS_WARNING not in warnings:
                warnings.append(DETAILS_WARNING)
    if before_health is not None:
        try:
            with db.begin_nested():
                notify_folio_health_changes(db, user_id=user_id, member_ids=[p.member_id for p in people],
                                           before=before_health, now=now)
        except Exception as error:
            logger.warning("Folio health notification failed (%s)", type(error).__name__)
    return {person.member_id: build_change_summary(db, import_id=person.import_id,
        member_id=person.member_id, before_value=before_values.get(person.member_id)) for person in people}
