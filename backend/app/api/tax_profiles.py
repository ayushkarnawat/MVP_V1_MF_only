"""Tax Information routes, mounted by the integration lane."""
import uuid
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.tax.profiles import TaxProfileInput, TaxProfileView, _choices, list_profiles, save_profile
from app.services.tax.rules import _row_for

router = APIRouter(tags=['tax-profiles'])


class MemberProfile(TaxProfileView):
    name: str
    initial: str


class Choices(BaseModel):
    slabs: dict[str, list[Decimal]]
    bands: list[tuple[str, Decimal, Decimal]]


class ProfilesResponse(BaseModel):
    members: list[MemberProfile]
    choices: Choices
    rules_version: str


@router.get('/tax-profiles', response_model=ProfilesResponse)
def profiles(user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    today = date.today()
    choices = _choices(db, today)
    return ProfilesResponse(members=list_profiles(db, user.id),
        choices=Choices(slabs=choices.slabs, bands=choices.bands),
        rules_version=_row_for(db, 'income', today).version_label)


@router.put('/household-members/{member_id}/tax-profile', response_model=TaxProfileView)
def put_profile(member_id: uuid.UUID, body: TaxProfileInput,
                user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return save_profile(db, user.id, member_id, body.model_dump(exclude_unset=True))
