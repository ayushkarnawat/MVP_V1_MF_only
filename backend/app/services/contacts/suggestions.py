import re
import uuid
from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.models.contacts import Contact
from app.models.folio import Folio
from app.models.user import HouseholdMember, User
from app.services.contacts.rules import normalise_arn, whatsapp_default
from app.services.contacts.schemas import ContactIn, EscalationStep, FieldSource
from app.services.contacts.service import ContactNotFound, MemberNotYours
from app.services.dashboard.arn_lookup import resolve_arn_details
from app.services.import_.facts import FolioFactView, read_facts

AmfiStatus = Literal["found", "not_found", "unavailable"]


class ArnSuggestion(BaseModel):
    arn: str
    name: str | None
    fund_count: int
    member_names: list[str]
    amfi: AmfiStatus


class ContactDraft(ContactIn):
    name: str = ""
    from_statement: bool = True
    amfi: AmfiStatus
    field_sources: dict[str, FieldSource] = Field(default_factory=dict)
    escalation: list[EscalationStep] = Field(default_factory=list)


def _family_folios(db: Session, user_id: uuid.UUID, member_ids: Sequence[uuid.UUID] | None = None) -> list[Folio]:
    members = db.query(HouseholdMember).filter_by(user_id=user_id).order_by(HouseholdMember.created_at, HouseholdMember.id).all()
    owned = {member.id for member in members}
    if member_ids is not None and not set(member_ids) <= owned:
        raise MemberNotYours()
    selected = owned if member_ids is None else set(member_ids)
    return db.query(Folio).filter(Folio.household_member_id.in_(selected)).order_by(Folio.id).all() if selected else []


def _folio_arn(folio: Folio, facts: dict[uuid.UUID, dict[str, FolioFactView]]) -> str | None:
    fact = facts.get(folio.id, {}).get("arn")
    value = fact.value if fact is not None and fact.state == "known" else folio.arn_code if fact is None else None
    if not isinstance(value, str):
        return None
    normalised = normalise_arn(value)
    return normalised if re.fullmatch(r"ARN-[0-9]{1,6}", normalised) else None


def family_arns(db: Session, *, user_id: uuid.UUID, member_ids: Sequence[uuid.UUID] | None = None) -> dict[str, list[Folio]]:
    folios = _family_folios(db, user_id, member_ids)
    facts = read_facts(db, [folio.id for folio in folios])
    groups: dict[str, list[Folio]] = {}
    for folio in folios:
        arn = _folio_arn(folio, facts)
        if arn:
            groups.setdefault(arn, []).append(folio)
    return groups


async def suggestions(db: Session, *, user_id: uuid.UUID, member_id: uuid.UUID | None = None) -> list[ArnSuggestion]:
    grouped = family_arns(db, user_id=user_id, member_ids=[member_id] if member_id else None)
    user = db.get(User, user_id)
    if user is None:
        raise ContactNotFound()
    saved = {normalise_arn(value) for value, in db.query(Contact.registration_id).filter(
        Contact.user_id == user_id, Contact.deleted_at.is_(None), Contact.registration_id.is_not(None),
    ).all()}
    excluded = saved | {normalise_arn(value) for value in user.contact_suggestions_dismissed or []}
    members = db.query(HouseholdMember).filter_by(user_id=user_id).order_by(HouseholdMember.created_at, HouseholdMember.id).all()
    result = []
    for arn, folios in grouped.items():
        if arn in excluded:
            continue
        row, outcome = await resolve_arn_details(db, arn)
        held_members = {folio.household_member_id for folio in folios}
        result.append(ArnSuggestion(arn=arn, name=row.distributor_name if outcome == "found" and row else None,
                                    fund_count=len({folio.scheme_id for folio in folios}),
                                    member_names=[member.name for member in members if member.id in held_members], amfi=outcome))
    return sorted(result, key=lambda item: (-item.fund_count, item.arn))


def dismiss_suggestions(db: Session, *, user_id: uuid.UUID, arns: Sequence[str]) -> None:
    user = db.get(User, user_id)
    if user is None:
        raise ContactNotFound()
    user.contact_suggestions_dismissed = sorted({normalise_arn(arn) for arn in [*(user.contact_suggestions_dismissed or []), *arns]})
    db.flush()


async def draft_from_arn(db: Session, *, user_id: uuid.UUID, arn: str) -> ContactDraft:
    from app.services.contacts.escalation import escalation_route

    arn = normalise_arn(arn)
    if arn not in family_arns(db, user_id=user_id):
        raise ContactNotFound()
    row, outcome = await resolve_arn_details(db, arn)
    values: dict[str, str | None] = {"name": "", "firm": None, "phone": None, "email": None, "office_address": None}
    if outcome == "found" and row is not None:
        values.update(name=row.distributor_name or "", firm=row.distributor_name, phone=row.phone, email=row.email, office_address=row.address)
    sources: dict[str, FieldSource] = {key: "amfi" if value and outcome == "found" else "you" for key, value in values.items()}
    sources["registration_id"] = "amfi" if outcome == "found" else "auto"
    phone = values["phone"]
    whatsapp = whatsapp_default(phone)
    sources["whatsapp"] = "auto" if whatsapp else "you"
    source = "amfi" if outcome == "found" else "manual"
    unsaved = Contact(user_id=user_id, role="mf_distributor", name=values["name"], registration_id=arn, source=source)
    return ContactDraft(**values, role="mf_distributor", registration_id=arn, whatsapp=whatsapp, source=source,
                        amfi=outcome, field_sources=sources, escalation=escalation_route(db, unsaved))
