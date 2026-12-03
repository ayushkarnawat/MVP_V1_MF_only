"""Household-scoped tax inputs; all choices and surcharge rates come from rules."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Literal
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_serializer, field_validator
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.tax import MemberTaxProfile
from app.models.user import HouseholdMember
from app.services.tax.rules import NoTaxRule, profile_choices


class TaxProfileInput(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    regime: Literal['new', 'old'] | None = None
    slab_rate: Decimal | None = Field(default=None, ge=0, le=1)
    income_band: Literal['up_to_50l', '50l_1cr', '1cr_2cr', '2cr_5cr', 'above_5cr'] | None = None
    residency: Literal['resident', 'nri'] | None = None

    @field_validator('slab_rate', mode='before')
    @classmethod
    def decimal_input(cls, value):
        if isinstance(value, (float, bool)):
            raise ValueError('rates must be decimal strings')
        return value


def today_ist() -> date:
    return datetime.now(ZoneInfo('Asia/Kolkata')).date()


class TaxProfileView(BaseModel):
    member_id: uuid.UUID
    regime: str | None = None
    slab_rate: Decimal | None = None
    income_band: str | None = None
    surcharge_rate: Decimal | None = None
    residency: str | None = None
    updated_at: datetime | None = None

    @field_serializer('slab_rate', 'surcharge_rate', when_used='json')
    def rate_string(self, value: Decimal | None):
        if value is None:
            return None
        whole, _, fractional = format(value, 'f').partition('.')
        return whole + '.' + fractional.rstrip('0').ljust(2, '0')


def _choices(db, on):
    try:
        return profile_choices(db, on)
    except NoTaxRule:
        raise HTTPException(503, 'tax_rules_unavailable') from None


def member_tax_profile(db: Session, member_id: uuid.UUID, *, on: date | None = None) -> TaxProfileView:
    if db.get(HouseholdMember, member_id) is None:
        raise HTTPException(404, 'member_not_found')
    row = db.get(MemberTaxProfile, member_id)
    if row is None:
        return TaxProfileView(member_id=member_id)
    surcharge = None
    if row.regime and row.income_band:
        surcharge = next((new if row.regime == 'new' else old
                          for key, new, old in _choices(db, on or today_ist()).bands
                          if key == row.income_band), None)
    return TaxProfileView(member_id=member_id, regime=row.regime, slab_rate=row.slab_rate,
        income_band=row.income_band, surcharge_rate=surcharge, residency=row.residency, updated_at=row.updated_at)


def list_profiles(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    members = db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user_id)
        .order_by(HouseholdMember.is_head.desc(), HouseholdMember.created_at, HouseholdMember.id))
    return [dict(member_tax_profile(db, m.id).model_dump(), name=m.name,
                 initial=m.name.strip()[:1].upper()) for m in members]


def save_profile(db: Session, user_id: uuid.UUID, member_id: uuid.UUID, data: dict[str, Any]) -> TaxProfileView:
    # The account lock serializes edits with member removal and head changes.
    from app.models.user import User

    db.scalar(select(User).where(User.id == user_id).with_for_update())
    member = db.scalar(select(HouseholdMember).where(HouseholdMember.id == member_id,
        HouseholdMember.user_id == user_id).with_for_update())
    if member is None:
        raise HTTPException(404, 'member_not_found')
    try:
        parsed = TaxProfileInput.model_validate(data)
    except ValidationError:
        raise HTTPException(422, 'invalid_tax_profile') from None
    row = db.get(MemberTaxProfile, member_id)
    values = {key: getattr(row, key, None) for key in TaxProfileInput.model_fields}
    values.update(parsed.model_dump(exclude_unset=True))
    choices = _choices(db, today_ist())
    if values['slab_rate'] is not None and values['slab_rate'] not in choices.slabs.get(values['regime'], []):
        raise HTTPException(422, 'slab_not_in_regime')
    if values['income_band'] is not None and values['income_band'] not in {b[0] for b in choices.bands}:
        raise HTTPException(422, 'invalid_income_band')
    if row is None:
        row = MemberTaxProfile(member_id=member_id)
        db.add(row)
    for key, value in values.items():
        setattr(row, key, value)
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    return member_tax_profile(db, member_id)


def delete_for_user(db: Session, user_id: uuid.UUID) -> None:
    db.execute(delete(MemberTaxProfile).where(MemberTaxProfile.member_id.in_(
        select(HouseholdMember.id).where(HouseholdMember.user_id == user_id))))


def export_for_user(db: Session, user_id: uuid.UUID) -> list[dict[str, Any]]:
    # Export only persisted inputs, never account identifiers or inferred rates.
    rows = db.scalars(select(MemberTaxProfile).join(HouseholdMember,
        HouseholdMember.id == MemberTaxProfile.member_id).where(HouseholdMember.user_id == user_id)
        .order_by(MemberTaxProfile.member_id))
    return [TaxProfileView(member_id=r.member_id, regime=r.regime, slab_rate=r.slab_rate,
        income_band=r.income_band, residency=r.residency, updated_at=r.updated_at)
        .model_dump(mode='json', exclude={'surcharge_rate'}) for r in rows]
