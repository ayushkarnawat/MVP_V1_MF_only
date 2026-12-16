import asyncio
import json
import re
import uuid
from collections.abc import Sequence
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.db.session import commit_off_loop
from app.models.contacts import Contact
from app.models.enums import ArnStatus
from app.models.folio import Folio
from app.models.reference import ArnDirectory, Scheme
from app.models.user import HouseholdMember, User
from app.schemas.qa_fixes import ContactGroup, ContactSuggestion, ContractCContacts
from app.services.contacts.rules import normalise_arn, whatsapp_default
from app.services.contacts.schemas import ContactIn, EscalationStep, FieldSource
from app.services.contacts.service import ContactNotFound, MemberNotYours
from app.services.dashboard import arn_lookup
from app.services.dashboard.arn_lookup import resolve_arn_details
from app.services.import_.facts import FolioFactView, read_facts

AmfiStatus = Literal["found", "not_found", "unavailable"]
REGISTER_TIMEOUT_SECONDS = 3
GROUPED_LOOKUP_BUDGET_SECONDS = 4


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


async def build_suggestions(
    db: Session, *, user_id: uuid.UUID, member_id: uuid.UUID | None = None,
) -> ContractCContacts:
    from app.services.contacts.escalation import _registrar_keys

    grouped = family_arns(db, user_id=user_id, member_ids=[member_id] if member_id else None)
    user = db.get(User, user_id)
    if user is None:
        raise ContactNotFound()
    contacts = db.query(Contact).filter(Contact.user_id == user_id, Contact.deleted_at.is_(None)).all()
    saved_names = {value.strip().casefold() for contact in contacts for value in (contact.name, contact.firm) if value}
    saved_registrars = {key for name in saved_names for key in _registrar_keys(name)}
    excluded = {normalise_arn(contact.registration_id) for contact in contacts if contact.registration_id}
    excluded.update(normalise_arn(value) for value in user.contact_suggestions_dismissed or [])
    ordered = [(arn, folios) for arn, folios in sorted(
        grouped.items(), key=lambda pair: (-len({f.scheme_id for f in pair[1]}), pair[0]),
    ) if arn not in excluded]
    cached = {arn: db.get(ArnDirectory, arn) for arn, _ in ordered}
    names: dict[str, str | None] = {}
    unresolved: list[str] = []
    now = datetime.now(timezone.utc)
    for arn, row in cached.items():
        checked = row.details_checked_at if row is not None else None
        if checked is not None and checked.tzinfo is None:
            checked = checked.replace(tzinfo=timezone.utc)
        if checked is not None and now - checked < timedelta(hours=24):
            names[arn] = row.distributor_name if row.status != ArnStatus.INVALID else None
        else:
            unresolved.append(arn)

    records: dict[str, dict | None] = {}

    async def fetch(arn: str) -> None:
        try:
            records[arn] = await asyncio.wait_for(
                arn_lookup._fetch_arn_record(arn), timeout=REGISTER_TIMEOUT_SECONDS,
            )
        except (TimeoutError, httpx.HTTPError, KeyError, ValueError, TypeError):
            pass

    try:
        await asyncio.wait_for(asyncio.gather(*(fetch(arn) for arn in unresolved[:5])),
            timeout=GROUPED_LOOKUP_BUDGET_SECONDS)
    except TimeoutError:
        pass

    cache_updated = False
    for arn, record in records.items():
        if record is not None and not arn_lookup._matches_arn(record, arn):
            record = None
        try:
            valid_till = arn_lookup._parse_amfi_valid_till(record["ARNValidTill"]) if record is not None else None
            name = record["ARNHolderName"] if record is not None else None
            status = (ArnStatus.ACTIVE if valid_till >= date.today() else ArnStatus.SUSPENDED) if record is not None else ArnStatus.INVALID
            values = dict(distributor_name=name, status=status, valid_till=valid_till,
                address=record.get("Address") if record else None, city=record.get("City") if record else None,
                pin=record.get("Pin") if record else None,
                phone=(record.get("TelephoneNumber_O") or record.get("TelephoneNumber_R")) if record else None,
                email=record.get("Email") if record else None, euin=record.get("EUIN") if record else None)
        except (KeyError, ValueError, TypeError):
            continue
        row = cached[arn] if cached[arn] is not None else ArnDirectory(arn_code=arn)
        for key, value in values.items():
            setattr(row, key, value)
        row.last_checked_at = row.details_checked_at = datetime.now(timezone.utc)
        db.add(row)
        cache_updated = True
        names[arn] = name
    if cache_updated:
        await commit_off_loop(db)

    distributors: list[ContactSuggestion] = []
    for arn, folios in ordered:
        name = names.get(arn)
        if name and name.strip().casefold() in saved_names:
            continue
        distributors.append(ContactSuggestion(id=arn.lower(), name=name, name_source="amfi" if name else None,
            arn=arn, detail=f"Distributor on {len({f.scheme_id for f in folios})} of your funds"))

    folios = _family_folios(db, user_id, [member_id] if member_id else None)
    schemes = db.query(Scheme).filter(Scheme.id.in_({folio.scheme_id for folio in folios})).all() if folios else []
    houses = [ContactSuggestion(id=f"amc:{name}", name=name, name_source="static", arn=None,
        detail="Investor service desk") for name in sorted({s.amc_name for s in schemes})
        if name.strip().casefold() not in saved_names]
    registrars: dict[str, set[uuid.UUID]] = {}
    facts = read_facts(db, [folio.id for folio in folios])
    for folio in folios:
        fact = facts.get(folio.id, {}).get("registrar")
        if fact is None or fact.state != "known" or not isinstance(fact.value, str) or not fact.value.strip():
            continue
        keys = _registrar_keys(fact.value)
        name = "CAMS" if "cams" in keys else "KFintech" if "kfintech" in keys else fact.value.strip()
        registrars.setdefault(name, set()).add(folio.scheme_id)
    houses.extend(ContactSuggestion(id=f"rta:{name}", name=name, name_source="static", arn=None,
        detail=f"Registrar for {len(ids)} of your funds") for name, ids in sorted(registrars.items())
        if not (_registrar_keys(name) & saved_registrars))
    data = json.loads((Path(__file__).resolve().parents[2] / "data" / "contact_regulators.json").read_text(encoding="utf-8"))
    regulators = [ContactSuggestion(id=f"regulator:{item['name']}", name=item["name"],
        name_source="sebi" if item["name"] == "SEBI SCORES" else "static", arn=None, detail=item["url"])
        for item in data if item["name"].strip().casefold() not in saved_names]
    return ContractCContacts(groups=[ContactGroup(key="distributors", items=distributors),
        ContactGroup(key="houses", items=houses), ContactGroup(key="regulators", items=regulators)])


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
