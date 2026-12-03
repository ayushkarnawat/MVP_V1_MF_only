import uuid
from dataclasses import dataclass
from typing import Literal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.folio import Folio, normalise_folio_key
from app.models.user import HouseholdMember
from app.services.vault.reading import Reading


@dataclass(frozen=True)
class Match:
    member_id: uuid.UUID | None
    folio_id: uuid.UUID | None
    scheme_id: uuid.UUID | None
    via: Literal["pan", "folio", "none"]


def match_owner(db: Session, *, user_id, reading: Reading) -> Match:
    members = []
    if reading.pan_hash:
        members = db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == user_id, or_(
            HouseholdMember.pan_lookup_hash == reading.pan_hash, HouseholdMember.detected_pan_hash == reading.pan_hash,
        ))).all()
        if len(members) > 1:
            return Match(None, None, None, "none")
    keys = [normalise_folio_key(number) for number in reading.folio_numbers]
    query = select(Folio).join(HouseholdMember).where(HouseholdMember.user_id == user_id, Folio.folio_key.in_(keys))
    if members:
        query = query.where(Folio.household_member_id == members[0])
    folios = db.scalars(query).all()
    if members:
        member_id, via = members[0], "pan"
    elif len({f.household_member_id for f in folios}) == 1:
        member_id, via = folios[0].household_member_id, "folio"
    else:
        return Match(None, None, None, "none")
    folio = folios[0] if len(folios) == 1 else None
    return Match(member_id, folio.id if folio else None, folio.scheme_id if folio else None, via)
