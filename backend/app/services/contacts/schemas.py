import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.contacts.rules import Role

FieldSource = Literal["amfi", "sebi", "irdai", "directory", "auto", "you"]


class ContactIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    household_member_id: uuid.UUID | None = None
    role: Role
    name: str = Field(min_length=1)
    firm: str | None = None
    phone: str | None = Field(default=None, repr=False)
    whatsapp: str | None = Field(default=None, repr=False)
    email: str | None = Field(default=None, repr=False)
    office_address: str | None = None
    registration_id: str | None = None
    escalation_id: uuid.UUID | None = None
    grievance_email: str | None = Field(default=None, repr=False)
    notes: str | None = None
    source: Literal["manual", "amfi", "sebi", "irdai"] = "manual"
    whatsapp_same_as_phone: bool = True


class EscalationStep(BaseModel):
    kind: Literal["amc", "compliance", "bank", "insurer", "regulator", "override"]
    name: str
    email: str | None = None
    phone: str | None = None
    url: str | None = None
    entry_id: uuid.UUID | None = None
    verified_on: date | None = None


class ContactOut(ContactIn):
    id: uuid.UUID
    member_name: str | None = None
    from_statement: bool = False
    format_warning: bool = False
    field_sources: dict[str, FieldSource] = Field(default_factory=dict)
    escalation: list[EscalationStep] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ContactLinkTarget(BaseModel):
    id: uuid.UUID
    name: str
    role: Role
    firm: str | None = None
    removed: bool
