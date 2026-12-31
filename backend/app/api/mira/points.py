from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import Field as PField
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.enums import Relationship
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError
from app.services.mira.points import explain_range
from app.services.mira.schemas import Strict, Turn
from app.services.mira.skills.base import SkillContext
from app.services.mira.status import load_status

router = APIRouter(route_class=MiraRoute)


class PointsIn(Strict):
    chart: str
    series: str
    member_id: str | None = None
    from_date: str = PField(alias='from')
    to_date: str = PField(alias='to')
    period: str
    scheme_id: str | None = None
    thread_id: str | None = None


def _parse_uuid(raw: str | None, language: str) -> UUID | None:
    if raw is None:
        return None
    try:
        return UUID(raw)
    except ValueError:
        raise MiraError('not_found', language) from None


@router.post('/points', response_model=Turn)
def post_points(
    body: PointsIn,
    db: Session = Depends(get_db),
    user: User = Depends(consented_user),
    now: datetime = Depends(get_now_ist),
) -> Turn:
    status = load_status(db, user)
    lang = status.language
    member_uuid = _parse_uuid(body.member_id, lang)
    scheme_uuid = _parse_uuid(body.scheme_id, lang)

    members = db.scalars(
        select(HouseholdMember)
        .where(
            HouseholdMember.user_id == user.id,
            HouseholdMember.relationship.is_distinct_from(Relationship.CHILD),
        )
        .order_by(HouseholdMember.created_at, HouseholdMember.id)
    ).all()

    ctx = SkillContext(
        db=db,
        user=user,
        member_ids=[m.id for m in members],
        member_label='आपका परिवार' if lang == 'hi' else 'Family',
        today=now.date(),
        language=lang,
    )
    turn = explain_range(
        ctx,
        body.chart,
        body.series,
        body.from_date,
        body.to_date,
        period=body.period,
        member_id=member_uuid,
        scheme_id=scheme_uuid,
        thread_id=_parse_uuid(body.thread_id, lang),
    )
    db.commit()
    return turn
