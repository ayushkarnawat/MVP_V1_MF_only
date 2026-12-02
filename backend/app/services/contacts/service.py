import base64
import hashlib
import hmac
import os
import re
import uuid
from datetime import datetime

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.contacts import Contact, EscalationEntry, IntermediaryRegister
from app.models.enums import ArnStatus
from app.models.folio import Folio
from app.models.reference import ArnDirectory
from app.models.user import HouseholdMember
from app.services.contacts.rules import check_registration_id, normalise_arn, whatsapp_default
from app.services.contacts.schemas import ContactIn, ContactLinkTarget, ContactOut, FieldSource
from app.services.import_.crypto import default_key_provider

_PRIVATE_FIELDS = ("phone", "whatsapp", "email", "grievance_email")
_USER_FIELDS = (
    "household_member_id", "role", "name", "firm", "office_address", "registration_id",
    "escalation_id", "notes", "source",
)


class ContactNotFound(Exception):
    status_code = 404
    code = "contact_not_found"
    message = "Contact not found."

    def __init__(self):
        super().__init__(self.message)


class MemberNotYours(Exception):
    status_code = 422
    code = "member_not_yours"
    message = "Choose a member of your family."

    def __init__(self):
        super().__init__(self.message)


class InvalidEscalationId(Exception):
    status_code = 422
    code = "invalid_escalation_id"
    message = "Choose an existing escalation directory entry."

    def __init__(self):
        super().__init__(self.message)


def _require_escalation(db: Session, escalation_id: uuid.UUID | None) -> None:
    if escalation_id is not None and db.get(EscalationEntry, escalation_id) is None:
        raise InvalidEscalationId()


def _require_member(db: Session, user_id: uuid.UUID, member_id: uuid.UUID | None) -> HouseholdMember | None:
    if member_id is None:
        return None
    member = db.query(HouseholdMember).filter_by(id=member_id, user_id=user_id).first()
    if member is None:
        raise MemberNotYours()
    return member


def _contact(db: Session, user_id: uuid.UUID, contact_id: uuid.UUID) -> Contact:
    row = db.query(Contact).filter_by(id=contact_id, user_id=user_id, deleted_at=None).first()
    if row is None:
        raise ContactNotFound()
    return row


def _normalised_private(field: str, value: str) -> str:
    if field in ("phone", "whatsapp"):
        return whatsapp_default(value) or re.sub(r"\D", "", value)
    return value.strip().casefold()


def _private_hash(user_id: uuid.UUID, field: str, value: str) -> str:
    payload = f"unifolio/contacts/v1/{user_id}/{field}\0{_normalised_private(field, value)}"
    return hmac.new(default_key_provider.lookup_pepper(), payload.encode(), hashlib.sha256).hexdigest()


def _aad(row: Contact, field: str) -> bytes:
    return f"unifolio/contacts/v1/{row.user_id}/{row.id}/{field}".encode()


def _input(row: Contact) -> ContactIn:
    values = {field: getattr(row, field) for field in _USER_FIELDS}
    for field in _PRIVATE_FIELDS:
        token = getattr(row, f"{field}_encrypted")
        if token is None:
            values[field] = None
        else:
            raw = base64.b64decode(token, validate=True)
            values[field] = AESGCM(default_key_provider.encryption_key()).decrypt(
                raw[:12], raw[12:], _aad(row, field),
            ).decode()
    values["whatsapp_same_as_phone"] = values["whatsapp"] == whatsapp_default(values["phone"])
    return ContactIn(**values)


def _write(row: Contact, data: ContactIn, now: datetime) -> None:
    values = data.model_dump()
    if data.registration_id:
        values["registration_id"] = check_registration_id(data.role, data.registration_id).normalised
    if data.whatsapp_same_as_phone:
        values["whatsapp"] = whatsapp_default(data.phone)
    encrypted: dict[str, str | None] = {}
    for field in _PRIVATE_FIELDS:
        value = values[field]
        if not value:
            encrypted[f"{field}_encrypted"] = encrypted[f"{field}_hash"] = None
        else:
            nonce = os.urandom(12)
            ciphertext = AESGCM(default_key_provider.encryption_key()).encrypt(nonce, value.encode(), _aad(row, field))
            encrypted[f"{field}_encrypted"] = base64.b64encode(nonce + ciphertext).decode("ascii")
            encrypted[f"{field}_hash"] = _private_hash(row.user_id, field, value)
    for field in _USER_FIELDS:
        setattr(row, field, values[field])
    for field, value in encrypted.items():
        setattr(row, field, value)
    row.updated_at = now


def _field_sources(
    db: Session, row: Contact, data: ContactIn, arn: ArnDirectory | None, registered: IntermediaryRegister | None,
) -> dict[str, FieldSource]:
    sources: dict[str, FieldSource] = {field: "you" for field in _USER_FIELDS + _PRIVATE_FIELDS}

    def apply(values: dict[str, str | None], source: FieldSource) -> None:
        for field, reference in values.items():
            value = getattr(data, field)
            if not value or not reference:
                continue
            if field in _PRIVATE_FIELDS:
                equal = getattr(row, f"{field}_hash") == _private_hash(row.user_id, field, reference)
            else:
                equal = value.casefold() == reference.strip().casefold()
            if equal:
                sources[field] = source

    if arn is not None and arn.status != ArnStatus.INVALID:
        apply({"registration_id": arn.arn_code, "name": arn.distributor_name, "firm": arn.distributor_name,
               "phone": arn.phone, "email": arn.email, "office_address": arn.address}, "amfi")
    if registered is not None:
        apply({"registration_id": registered.reg_no, "name": registered.name, "firm": registered.name,
               "phone": registered.phone, "email": registered.email, "office_address": registered.address}, "sebi")
    directory = db.get(EscalationEntry, row.escalation_id) if row.escalation_id else None
    if directory is not None and directory.status in ("verified", "changed") and directory.verified_on is not None:
        apply({"firm": directory.name, "phone": directory.phone, "email": directory.email}, "directory")
    if data.whatsapp and data.whatsapp == whatsapp_default(data.phone):
        sources["whatsapp"] = "auto"
    return sources


def _out(db: Session, row: Contact) -> ContactOut:
    from app.services.contacts.escalation import escalation_route

    data = _input(row)
    member = _require_member(db, row.user_id, row.household_member_id)
    arn = db.get(ArnDirectory, data.registration_id) if data.registration_id else None
    registered = db.get(IntermediaryRegister, data.registration_id) if data.registration_id else None
    check = check_registration_id(data.role, data.registration_id or "")
    warning = bool(data.registration_id and not check.ok and registered is None and (arn is None or arn.status == ArnStatus.INVALID))
    from_statement = False
    if data.role == "mf_distributor" and data.registration_id:
        from_statement = db.query(Folio.id).join(HouseholdMember, Folio.household_member_id == HouseholdMember.id).filter(
            HouseholdMember.user_id == row.user_id,
            Folio.arn_code == normalise_arn(data.registration_id),
        ).first() is not None
    return ContactOut(
        **data.model_dump(), id=row.id, member_name=member.name if member else None,
        from_statement=from_statement, format_warning=warning,
        field_sources=_field_sources(db, row, data, arn, registered),
        escalation=escalation_route(db, row),
        created_at=row.created_at, updated_at=row.updated_at,
    )


def list_contacts(db: Session, *, user_id: uuid.UUID, member_id: uuid.UUID | None = None) -> list[ContactOut]:
    _require_member(db, user_id, member_id)
    query = db.query(Contact).filter_by(user_id=user_id, deleted_at=None)
    if member_id is not None:
        query = query.filter(or_(Contact.household_member_id == member_id, Contact.household_member_id.is_(None)))
    return [_out(db, row) for row in query.order_by(Contact.name, Contact.id).all()]


def create_contact(db: Session, *, user_id: uuid.UUID, data: ContactIn, now: datetime) -> ContactOut:
    _require_member(db, user_id, data.household_member_id)
    _require_escalation(db, data.escalation_id)
    row = Contact(id=uuid.uuid4(), user_id=user_id, created_at=now)
    _write(row, data, now)
    db.add(row)
    db.commit()
    return _out(db, row)


def update_contact(
    db: Session, *, user_id: uuid.UUID, contact_id: uuid.UUID, data: ContactIn, now: datetime,
) -> ContactOut:
    row = _contact(db, user_id, contact_id)
    merged = ContactIn(**(_input(row).model_dump() | data.model_dump(exclude_unset=True)))
    _require_member(db, user_id, merged.household_member_id)
    _require_escalation(db, merged.escalation_id)
    _write(row, merged, now)
    db.commit()
    return _out(db, row)


def delete_contact(db: Session, *, user_id: uuid.UUID, contact_id: uuid.UUID, now: datetime) -> None:
    row = _contact(db, user_id, contact_id)
    row.deleted_at = row.updated_at = now
    db.commit()


def _link_target(row: Contact) -> ContactLinkTarget:
    return ContactLinkTarget(id=row.id, name=row.name, role=row.role, firm=row.firm, removed=row.deleted_at is not None)


def link_target(db: Session, *, user_id: uuid.UUID, contact_id: uuid.UUID) -> ContactLinkTarget | None:
    row = db.query(Contact).filter_by(id=contact_id, user_id=user_id).first()
    return _link_target(row) if row else None


def link_targets(db: Session, *, user_id: uuid.UUID, q: str = "", limit: int = 10) -> list[ContactLinkTarget]:
    query = db.query(Contact).filter_by(user_id=user_id, deleted_at=None)
    if q.strip():
        query = query.filter(or_(Contact.name.icontains(q.strip(), autoescape=True), Contact.firm.icontains(q.strip(), autoescape=True)))
    return [_link_target(row) for row in query.order_by(Contact.name, Contact.id).limit(max(0, limit)).all()]
