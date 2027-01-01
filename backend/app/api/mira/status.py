from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.db.session import get_db
from app.models.user import User
from app.models.mira import MiraPreference
from app.services.auth.session import get_data_user
from app.services.legal.consent import evidence_from_request
from app.services.mira.errors import MiraError
from app.services.mira.head_change import on_hold
from app.services.mira.schemas import ConsentKey, ConsentText, Lang, MiraStatus, Strict
from app.services.mira.status import consent_texts, has_saved_data, load_status, set_consent, set_preferences
from app.services.mira.talk.facts import warm_sheet
from app.services.settings import flag_enabled

router = APIRouter(route_class=MiraRoute)


class PreferencesIn(Strict):
    language: Lang | None = None
    popup: bool | None = None
    saved_chats_days: Literal[0, 30, 90, 365] | None = None
    remember_facts: bool | None = None


class ConsentIn(Strict):
    key: ConsentKey
    given: bool
    version: str | None = None   # of the text on the screen


def signed_in_user(request: Request, db: Session = Depends(get_db), user: User = Depends(get_data_user)):
    if flag_enabled(db, 'mira', account_id=user.id):
        request.state.mira_status = load_status(db, user)
        request.state.mira_language = request.state.mira_status.language
    else:
        pref = db.get(MiraPreference, user.id)
        request.state.mira_language = pref.language if pref else 'en'
    return user


def own_data_user(db: Session = Depends(get_db), user: User = Depends(signed_in_user), request: Request = None):
    """For what stays reachable without the permission. After a change of the family's head it is the other head's."""
    if on_hold(db, user.id):
        raise MiraError('consent_needed', getattr(request.state, 'mira_language', 'en') if request else 'en')
    return user


def enabled_user(db: Session = Depends(get_db), user: User = Depends(signed_in_user), request: Request = None):
    if not flag_enabled(db, 'mira', account_id=user.id):
        language = getattr(request.state, 'mira_language', 'en') if request else 'en'
        raise MiraError('not_enabled', language)
    status = getattr(request.state, 'mira_status', None) if request else None
    if status is None:
        status = load_status(db, user)
        if request:
            request.state.mira_status = status
    if not status.enabled:
        raise MiraError('not_enabled', status.language)
    return user


def consented_user(db: Session = Depends(get_db), user: User = Depends(enabled_user), request: Request = None):
    status = getattr(request.state, 'mira_status', None) if request else None
    status = status or load_status(db, user)
    if status.consent['mira'] is None:
        raise MiraError('consent_needed', status.language)
    return user


@router.get('/status', response_model=MiraStatus)
def status(background: BackgroundTasks, db: Session = Depends(get_db), user: User = Depends(enabled_user), request: Request = None):
    result = (getattr(request.state, 'mira_status', None) if request else None) or load_status(db, user)
    if result.consent['mira']:
        background.add_task(warm_sheet, user.id)
    return result


class Kept(Strict):
    consent: bool
    data: bool


@router.get('/kept', response_model=Kept)
def kept(db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    """What is still stored, for everybody who is signed in: also while Mira is switched off."""
    return Kept(consent=load_status(db, user).consent['mira'] is not None, data=has_saved_data(db, user))


@router.put('/preferences', response_model=MiraStatus)
def preferences(body: PreferencesIn, db: Session = Depends(get_db), user: User = Depends(enabled_user)):
    result = set_preferences(db, user, **body.model_dump())
    db.commit()
    return result


@router.get('/consent-texts', response_model=list[ConsentText])
def texts(db: Session = Depends(get_db), user: User = Depends(enabled_user)):
    return consent_texts(db, load_status(db, user).language)


@router.put('/consent', response_model=MiraStatus)
def consent(body: ConsentIn, request: Request, db: Session = Depends(get_db), user: User = Depends(signed_in_user)):
    # Taking a consent back must work even when Mira is switched off for this person.
    if body.given:
        enabled_user(db, user, request)
    result = set_consent(db, user, body.key, body.given, evidence_from_request(request), body.version)
    db.commit()
    return result
