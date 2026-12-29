from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.legal.consent import evidence_from_request
from app.services.mira.errors import MiraError
from app.services.mira.schemas import ConsentKey, Lang, MiraStatus, Strict
from app.services.mira.status import load_status, set_consent, set_preferences

router = APIRouter(route_class=MiraRoute)


class PreferencesIn(Strict):
    language: Lang | None = None
    popup: bool | None = None


class ConsentIn(Strict):
    key: ConsentKey
    given: bool


def enabled_user(request: Request, db: Session = Depends(get_db), user: User = Depends(get_data_user)):
    status = load_status(db, user)
    request.state.mira_language = status.language
    if not status.enabled:
        raise MiraError('not_enabled', status.language)
    return user


def consented_user(db: Session = Depends(get_db), user: User = Depends(enabled_user)):
    status = load_status(db, user)
    if status.consent['mira'] is None:
        raise MiraError('consent_needed', status.language)
    return user


@router.get('/status', response_model=MiraStatus)
def status(db: Session = Depends(get_db), user: User = Depends(enabled_user)):
    return load_status(db, user)


@router.put('/preferences', response_model=MiraStatus)
def preferences(body: PreferencesIn, db: Session = Depends(get_db), user: User = Depends(enabled_user)):
    result = set_preferences(db, user, **body.model_dump())
    db.commit()
    return result


@router.put('/consent', response_model=MiraStatus)
def consent(body: ConsentIn, request: Request, db: Session = Depends(get_db), user: User = Depends(enabled_user)):
    result = set_consent(db, user, body.key, body.given, evidence_from_request(request))
    db.commit()
    return result
