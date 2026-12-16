from __future__ import annotations

import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.contacts import EscalationEntry
from app.models.user import User
from app.schemas.qa_fixes import ContractCContacts
from app.services.auth.session import get_data_user
from app.services.contacts import lookup, privacy, service
from app.services.contacts.lookup import LookupResult
from app.services.contacts.schemas import ContactIn, ContactLinkTarget, ContactOut, EscalationStep

if TYPE_CHECKING:
    from app.services.contacts.escalation import EmailDraft
    from app.services.contacts.suggestions import ArnSuggestion, ContactDraft

router = APIRouter(tags=["contacts"])
DirectoryKind = Literal["amc", "rta", "bank", "insurer", "exchange", "regulator"]


class DismissSuggestions(BaseModel):
    arns: list[str] = Field(max_length=500)


class EscalationDirectoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: DirectoryKind
    name: str
    email: str | None
    phone: str | None
    url: str | None
    source_url: str
    verified_on: date


@contextmanager
def _contact_errors() -> Iterator[None]:
    try:
        yield
    except (service.ContactNotFound, service.MemberNotYours, service.InvalidEscalationId) as error:
        raise HTTPException(status_code=error.status_code, detail={"code": error.code, "message": error.message}) from error


@router.get("/contacts", response_model=list[ContactOut])
def get_contacts(
    member_id: uuid.UUID | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> list[ContactOut]:
    with _contact_errors():
        return service.list_contacts(db, user_id=user.id, member_id=member_id)


@router.post("/contacts", response_model=ContactOut, status_code=201)
def post_contact(
    body: ContactIn, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> ContactOut:
    with _contact_errors():
        return service.create_contact(db, user_id=user.id, data=body, now=datetime.now(timezone.utc))


@router.get("/contacts/suggestions", response_model=None)
async def get_suggestions(
    member_id: uuid.UUID | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> list[ArnSuggestion]:
    # Task 5 imports stay local until its source-layer dependency merges.
    from app.services.contacts.suggestions import suggestions

    with _contact_errors():
        return await suggestions(db, user_id=user.id, member_id=member_id)


@router.get("/contacts/suggestions/grouped", response_model=ContractCContacts)
async def get_grouped_suggestions(
    member_id: uuid.UUID | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> ContractCContacts:
    from app.services.contacts.suggestions import build_suggestions

    with _contact_errors():
        return await build_suggestions(db, user_id=user.id, member_id=member_id)


@router.post("/contacts/suggestions/dismiss", status_code=204)
def post_dismiss_suggestions(
    body: DismissSuggestions, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> Response:
    from app.services.contacts.suggestions import dismiss_suggestions

    with _contact_errors():
        dismiss_suggestions(db, user_id=user.id, arns=body.arns)
        db.commit()
    return Response(status_code=204)


@router.post("/contacts/from-arn/{arn}", response_model=None)
async def post_from_arn(
    arn: str, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> ContactDraft:
    from app.services.contacts.suggestions import draft_from_arn

    with _contact_errors():
        return await draft_from_arn(db, user_id=user.id, arn=arn)


@router.get("/contacts/lookup", response_model=LookupResult | list[LookupResult])
async def get_lookup(
    reg: str | None = None, q: str | None = None,
    user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> LookupResult | list[LookupResult]:
    if reg and reg.strip():
        return await lookup.lookup_reg(db, reg.strip())
    if q and q.strip():
        return lookup.lookup_name(db, q.strip())
    raise HTTPException(status_code=422, detail="Enter a registration number or a name.")


@router.get("/contacts/fund-houses", response_model=list[EscalationStep])
def get_fund_houses(
    member_id: uuid.UUID | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> list[EscalationStep]:
    from app.services.contacts.escalation import fund_houses

    with _contact_errors():
        return fund_houses(db, user_id=user.id, member_id=member_id)


@router.get("/contacts/link-targets", response_model=list[ContactLinkTarget])
def get_link_targets(
    q: str = "", user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> list[ContactLinkTarget]:
    return privacy.link_targets(db, user_id=user.id, q=q)


@router.get("/contacts/link-targets/{contact_id}", response_model=ContactLinkTarget)
def get_link_target(
    contact_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> ContactLinkTarget:
    target = privacy.link_target(db, user_id=user.id, contact_id=contact_id)
    if target is None:
        raise HTTPException(status_code=404, detail={"code": service.ContactNotFound.code, "message": service.ContactNotFound.message})
    return target


@router.get("/contacts/{contact_id}/email-draft", response_model=None)
def get_email_draft(
    contact_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> EmailDraft:
    from app.services.contacts.escalation import email_draft

    with _contact_errors():
        return email_draft(db, user_id=user.id, contact_id=contact_id)


@router.patch("/contacts/{contact_id}", response_model=ContactOut)
def patch_contact(
    contact_id: uuid.UUID, body: ContactIn, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> ContactOut:
    with _contact_errors():
        return service.update_contact(db, user_id=user.id, contact_id=contact_id, data=body, now=datetime.now(timezone.utc))


@router.delete("/contacts/{contact_id}", status_code=204)
def delete_contact(
    contact_id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> Response:
    with _contact_errors():
        service.delete_contact(db, user_id=user.id, contact_id=contact_id, now=datetime.now(timezone.utc))
    return Response(status_code=204)


@router.get("/escalation-directory", response_model=list[EscalationDirectoryItem])
def get_escalation_directory(
    kind: DirectoryKind | None = None, user: User = Depends(get_data_user), db: Session = Depends(get_db),
) -> list[EscalationDirectoryItem]:
    query = db.query(EscalationEntry).filter(
        EscalationEntry.status.in_(("verified", "changed")), EscalationEntry.verified_on.is_not(None),
    )
    if kind is not None:
        query = query.filter_by(kind=kind)
    return [EscalationDirectoryItem.model_validate(row) for row in query.order_by(EscalationEntry.name, EscalationEntry.id).all()]
