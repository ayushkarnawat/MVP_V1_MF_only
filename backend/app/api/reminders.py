import uuid
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, StrictBool
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.auth import AuthIdentity
from app.models.user import HouseholdMember, User
from app.services.auth.session import get_data_user
from app.services.folio_health.mask import mask_email
from app.services.freshness import _utc, family_freshness

router = APIRouter(tags=['reminders'])


class MemberReminderOut(BaseModel):
    member_id: uuid.UUID
    name: str
    last_source: str | None
    last_date: date | None
    on: bool


class ReminderSettingsOut(BaseModel):
    head_name: str
    email_masked: str | None
    email_verified: bool
    members: list[MemberReminderOut]


class ReminderSwitch(BaseModel):
    on: StrictBool


@router.get('/reminders/settings', response_model=ReminderSettingsOut)
def get_settings(user: User = Depends(get_data_user), db: Session = Depends(get_db),
                 now: datetime = Depends(get_now_ist)) -> ReminderSettingsOut:
    head = db.query(HouseholdMember).filter_by(user_id=user.id, is_head=True).first()
    verified = bool(user.email and db.query(AuthIdentity.id).filter(
        AuthIdentity.user_id == user.id, AuthIdentity.email == user.email,
        AuthIdentity.identifier_verified_at.isnot(None)).first())
    return ReminderSettingsOut(head_name=head.name if head else '',
        email_masked=mask_email(user.email) if user.email else None, email_verified=verified,
        members=[MemberReminderOut(member_id=row.member_id, name=row.name, last_source=row.freshness.source,
            last_date=row.freshness.last_date, on=row.reminders_on) for row in family_freshness(db, user.id, now)])


@router.put('/reminders/members/{member_id}', status_code=204)
def switch_member(member_id: uuid.UUID, body: ReminderSwitch, user: User = Depends(get_data_user),
                  db: Session = Depends(get_db), now: datetime = Depends(get_now_ist)) -> Response:
    member = db.query(HouseholdMember).filter_by(id=member_id, user_id=user.id).first()
    if member is None:
        raise HTTPException(status_code=404, detail='Member not found')
    member.reminders_off_at = None if body.on else _utc(now)
    db.commit()
    return Response(status_code=204)
