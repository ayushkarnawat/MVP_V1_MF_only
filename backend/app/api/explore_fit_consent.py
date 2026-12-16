"""Published Explore fit consent and the user's append-only consent state."""
import hashlib
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose
from app.models.user import User
from app.services.admin import content
from app.services.auth.session import get_data_user
from app.services.explore.fit import KEY
from app.services.legal.consent import evidence_from_request, latest_state, record_consent
from app.services.legal.registry import LegalDocument

router = APIRouter()


class FitConsentIn(BaseModel):
    action: Literal["give", "withdraw"]


class FitConsentOut(BaseModel):
    document_type: Literal["explore_portfolio_fit"] = "explore_portfolio_fit"
    document_version: str
    content: str
    accepted: bool


def _published_document(db: Session, now: datetime) -> LegalDocument:
    row = content.current(db, "consent", KEY, on=now.date())
    if row is None or not isinstance(row.body, dict) or not isinstance(row.body.get("text"), str) or not row.body["text"].strip():
        raise HTTPException(403, detail={"code": "consent_required"})
    text = row.body["text"]
    return LegalDocument(ConsentDocumentType.EXPLORE_PORTFOLIO_FIT, str(row.version),
                         text.splitlines()[0].strip("*"), (ConsentPurpose.EXPLORE_PORTFOLIO_FIT,),
                         text.replace("**", ""), hashlib.sha256(text.encode()).hexdigest())


@router.get("/portfolio-fit/consent", response_model=FitConsentOut)
def get_fit_consent(
    response: Response,
    user: User = Depends(get_data_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> FitConsentOut:
    response.headers["Cache-Control"] = "no-store"
    doc = _published_document(db, now)
    given = latest_state(db, user.id).get(ConsentPurpose.EXPLORE_PORTFOLIO_FIT)
    return FitConsentOut(document_version=doc.version, content=doc.content,
        accepted=given is not None and given.action == ConsentAction.GIVEN
        and given.document_type == doc.document_type and given.document_version == doc.version
        and given.document_sha256 == doc.sha256)


@router.post("/portfolio-fit/consent", status_code=204)
def change_fit_consent(
    body: FitConsentIn,
    request: Request,
    user: User = Depends(get_data_user),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now_ist),
) -> Response:
    doc = _published_document(db, now)
    record_consent(db, user_id=user.id, documents=[doc],
                   action=ConsentAction.GIVEN if body.action == "give" else ConsentAction.WITHDRAWN,
                   surface="explore", evidence=evidence_from_request(request), recorded_at=now)
    db.commit()
    return Response(status_code=204)
