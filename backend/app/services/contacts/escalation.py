import re
import uuid

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models.contacts import Contact, EscalationEntry
from app.models.folio import Folio
from app.models.reference import Scheme
from app.services.contacts.schemas import EscalationStep
from app.services.contacts.service import _contact, _input
from app.services.contacts.suggestions import _family_folios, family_arns
from app.services.import_.facts import read_facts


class EmailDraft(BaseModel):
    to: str | None
    contact_name: str
    folios: list[tuple[str, str]]


def _verified(db: Session) -> list[EscalationEntry]:
    return db.query(EscalationEntry).filter(EscalationEntry.status.in_(("verified", "changed")),
                                           EscalationEntry.verified_on.is_not(None)).order_by(EscalationEntry.name, EscalationEntry.id).all()


def _step(row: EscalationEntry, kind: str) -> EscalationStep:
    return EscalationStep(kind=kind, name=row.name, email=row.email, phone=row.phone, url=row.url,
                          entry_id=row.id, verified_on=row.verified_on)


def _match(rows: list[EscalationEntry], kinds: tuple[str, ...], keys: set[str]) -> list[EscalationEntry]:
    keys = {key.strip().casefold() for key in keys if key}
    return [row for row in rows if row.kind in kinds and (row.ref_key.strip().casefold() in keys or row.name.strip().casefold() in keys)]


def _schemes(db: Session, folios: list[Folio]) -> dict[uuid.UUID, Scheme]:
    return {row.id: row for row in db.query(Scheme).filter(Scheme.id.in_({folio.scheme_id for folio in folios})).all()} if folios else {}


def escalation_route(db: Session, contact: Contact) -> list[EscalationStep]:
    rows = _verified(db)
    steps: list[EscalationStep] = []
    if contact.grievance_email_encrypted:
        steps.append(EscalationStep(kind="override", name=contact.name, email=_input(contact).grievance_email))
    regulator = None
    if contact.role == "mf_distributor":
        groups = family_arns(db, user_id=contact.user_id, member_ids=[contact.household_member_id] if contact.household_member_id else None)
        folios = groups.get(contact.registration_id or "", [])
        amcs = {scheme.amc_name for scheme in _schemes(db, folios).values()}
        steps.extend(_step(row, "amc") for row in _match(rows, ("amc",), amcs))
        regulator = "amfi"
    elif contact.role in ("ria", "stockbroker", "pms_aif"):
        matches = _match(rows, ("compliance", "exchange"), {contact.registration_id or "", contact.firm or ""})
        selected = next((row for row in rows if row.id == contact.escalation_id and row.kind in ("compliance", "exchange")), None)
        if selected is not None:
            matches = [selected]
        steps.extend(_step(row, "compliance") for row in matches)
        regulator = "sebi_scores"
    elif contact.role in ("bank_rm", "insurance_agent"):
        kind = "bank" if contact.role == "bank_rm" else "insurer"
        matches = _match(rows, (kind,), {contact.firm or ""})
        selected = next((row for row in rows if row.id == contact.escalation_id and row.kind == kind), None)
        if selected is not None:
            matches = [selected]
        steps.extend(_step(row, kind) for row in matches)
        regulator = "rbi_cms" if kind == "bank" else "irdai_bima_bharosa"
    elif contact.role == "ca":
        regulator = "icai"
    if regulator:
        steps.extend(_step(row, "regulator") for row in _match(rows, ("regulator",), {regulator}))
    return steps


def email_draft(db: Session, *, user_id: uuid.UUID, contact_id: uuid.UUID) -> EmailDraft:
    row = _contact(db, user_id, contact_id)
    data = _input(row)
    grouped = family_arns(db, user_id=user_id, member_ids=[row.household_member_id] if row.household_member_id else None)
    folios = grouped.get(row.registration_id or "", [])
    schemes = _schemes(db, folios)
    values = sorted([(schemes[folio.scheme_id].name, folio.folio_number) for folio in folios])
    return EmailDraft(to=data.email, contact_name=row.name, folios=values)


def _registrar_keys(value: str) -> set[str]:
    compact = re.sub(r"[^a-z0-9]", "", value.casefold())
    result = {compact}
    if compact.startswith("computerage"):
        result.add("cams")
    if compact.startswith("kfin"):
        result.add("kfintech")
    return result


def fund_houses(db: Session, *, user_id: uuid.UUID, member_id: uuid.UUID | None = None) -> list[EscalationStep]:
    folios = _family_folios(db, user_id, [member_id] if member_id else None)
    amcs = {scheme.amc_name for scheme in _schemes(db, folios).values()}
    facts = read_facts(db, [folio.id for folio in folios])
    registrar_keys: set[str] = set()
    for values in facts.values():
        fact = values.get("registrar")
        if fact is not None and fact.state == "known" and isinstance(fact.value, str):
            registrar_keys.update(_registrar_keys(fact.value))
    rows = _verified(db)
    result = [_step(row, "amc") for row in _match(rows, ("amc",), amcs)]
    result.extend(_step(row, "compliance") for row in rows if row.kind == "rta" and
                  (registrar_keys & (_registrar_keys(row.ref_key) | _registrar_keys(row.name))))
    return result
