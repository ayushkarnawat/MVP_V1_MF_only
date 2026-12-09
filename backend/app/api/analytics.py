import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from app.db.session import get_db
from app.api.home import get_now_ist
from app.models.analytics import AnalyticsSection
from app.models.reference import Scheme
from app.models.user import User
from app.services.analytics.dispatch import dispatcher
from app.services.analytics.pdf_export import (
    consume_export_payload,
    render_analytics_pdf,
    store_export_payload,
)
from app.services.analytics.recompute import release_recompute_claim, should_dispatch_recompute, try_claim_recompute
from app.services.analytics.schemas import (
    AnalyticsRetryResponse,
    AnalyticsScopeResponse,
    AnalyticsSectionState,
    FundScoreRow,
)
from app.services.analytics.scorer import compute_fund_score
from app.services.analytics.scorer_v2.held_funds import FundScoresPayload, ScopeRef, held_fund_scores
from app.services.explore.score_card import Unavailable
from app.services.auth.session import get_data_user
from app.services.dashboard.member_details import require_member
from app.services.export.pass_token import is_export_pass

router = APIRouter(prefix="/analytics", tags=["analytics"]) #for analytics related endpoints


class AnalyticsExportRequest(BaseModel):
    scope: str  # "aggregate" | "member"
    member_id: uuid.UUID | None
    payload: dict


@router.get("/funds/{scheme_id}/score", response_model=FundScoreRow)
async def get_fund_score(
    scheme_id: uuid.UUID,
    user: User = Depends(get_data_user),
    db: DbSession = Depends(get_db),
):
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(status_code=404, detail="Scheme not found.")
    return await compute_fund_score(db, scheme)


@router.get("/fund-scores", response_model=FundScoresPayload | Unavailable)
def get_fund_scores(
    scope: str = "combined",
    user: User = Depends(get_data_user),
    db: DbSession = Depends(get_db),
    now: datetime = Depends(get_now_ist),
):
    member_id = None
    if scope != "combined":
        try:
            member_id = uuid.UUID(scope)
        except ValueError as exc:
            raise HTTPException(400, 'scope must be "combined" or a household member id.') from exc
    return held_fund_scores(db, ScopeRef(user.id, member_id), now.date())


@router.get("/{scope}", response_model=AnalyticsScopeResponse)
def get_analytics_scope(
    scope: str,
    request: Request = None,
    user: User = Depends(get_data_user),
    db: DbSession = Depends(get_db),
):
    if scope == "combined":
        scope_key = scope
    else:
        try:
            member_uuid = uuid.UUID(scope)
        except ValueError as exc:
            raise HTTPException(
                status_code=400, detail='scope must be "combined" or a household member id.'
            ) from exc
        require_member(db, user.id, member_uuid)
        # Canonicalize: rows are stored under str(member.id) (_upsert_section),
        # but uuid.UUID() accepts non-canonical spellings (uppercase,
        # hyphenless) that would otherwise miss the row lookup below.
        scope_key = str(member_uuid)

    rows = (
        db.query(AnalyticsSection)
        .filter(AnalyticsSection.user_id == user.id, AnalyticsSection.scope_key == scope_key)
        .all()
    )
    sections = {
        row.section: AnalyticsSectionState(payload=row.payload, computed_at=row.computed_at, failed_at=row.failed_at)
        for row in rows
    }

    if request is not None and is_export_pass(request):
        return AnalyticsScopeResponse(scope=scope_key, recomputing=False, sections=sections)

    # should_dispatch_recompute is staleness-aware (unlike a raw started_at
    # is not None check), so a crashed/killed run's stuck flag doesn't
    # permanently block this route's own recovery branch below.
    recomputing = not should_dispatch_recompute(db, user.id)

    if not rows and not recomputing:
        if try_claim_recompute(db, user.id) and not dispatcher.dispatch(user.id):
            release_recompute_claim(db, user.id)
        recomputing = True

    return AnalyticsScopeResponse(scope=scope_key, recomputing=recomputing, sections=sections)


@router.post("/{scope}/retry", response_model=AnalyticsRetryResponse)
def retry_analytics_scope(
    scope: str,
    user: User = Depends(get_data_user),
    db: DbSession = Depends(get_db),
):
    if scope != "combined":
        try:
            member_uuid = uuid.UUID(scope)
        except ValueError as exc:
            raise HTTPException(
                status_code=400, detail='scope must be "combined" or a household member id.'
            ) from exc
        require_member(db, user.id, member_uuid)

    dispatched = try_claim_recompute(db, user.id)
    if dispatched and not dispatcher.dispatch(user.id):
        release_recompute_claim(db, user.id)
        dispatched = False
    return AnalyticsRetryResponse(dispatched=dispatched)


@router.post("/export/pdf")
async def export_analytics_pdf(
    body: AnalyticsExportRequest,
    user: User = Depends(get_data_user),
    db: DbSession = Depends(get_db),
):
    if body.scope == "member":
        if body.member_id is None:
            raise HTTPException(status_code=404, detail="Household member not found.")
        require_member(db, user.id, body.member_id)

    token = store_export_payload(body.payload)
    try:
        pdf_bytes = await render_analytics_pdf(token)
    except Exception:
        raise HTTPException(
            status_code=500, detail="Failed to generate PDF export."
        ) from None
    finally:
        # finally, not except Exception: asyncio.CancelledError derives from
        # BaseException (client disconnect / request timeout while awaiting
        # Playwright), and the spec requires cleanup regardless of outcome.
        # consume_export_payload is an idempotent pop — a no-op if the print
        # page's own payload fetch already consumed it on the success path.
        consume_export_payload(token)
    return Response(content=pdf_bytes, media_type="application/pdf")


@router.get("/export/payload/{token}")
async def get_export_payload(token: str):
    payload = consume_export_payload(token)
    if payload is None:
        raise HTTPException(status_code=404, detail="Export token not found or expired.")
    return payload
