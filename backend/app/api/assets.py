"""Asset consent and data-source support."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.enums import ConsentAction
from app.models.user import User
from app.services.assets import consent, sources
from app.services.assets.flag_gate import enabled_classes
from app.services.auth.session import get_data_user
from app.services.legal.consent import evidence_from_request

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("/consent", response_model=consent.ConsentOut)
def get_consent(response: Response, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    if not enabled_classes(db, user.id):
        raise HTTPException(404, detail={"code": "not_found"})
    response.headers["Cache-Control"] = "no-store"
    return consent.status(db, user.id)


@router.get("/data-sources", response_model=list[sources.DataSourceOut])
def get_data_sources(user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return sources.data_sources(db)


@router.post("/consent", status_code=204)
def give_consent(request: Request, user: User = Depends(get_data_user), db: Session = Depends(get_db),
                 now: datetime = Depends(get_now_ist)) -> Response:
    if not enabled_classes(db, user.id):
        raise HTTPException(404, detail={"code": "not_found"})
    consent.change(db, user_id=user.id, action=ConsentAction.GIVEN, evidence=evidence_from_request(request), now=now)
    return Response(status_code=204)


@router.delete("/consent", status_code=204)
def withdraw_consent(request: Request, user: User = Depends(get_data_user), db: Session = Depends(get_db),
                     now: datetime = Depends(get_now_ist)) -> Response:
    if not enabled_classes(db, user.id):
        raise HTTPException(404, detail={"code": "not_found"})
    consent.change(db, user_id=user.id, action=ConsentAction.WITHDRAWN, evidence=evidence_from_request(request), now=now)
    return Response(status_code=204)
