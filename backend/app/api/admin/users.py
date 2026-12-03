import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.csv import csv_response
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.models.user import HouseholdMember
from app.services.admin import breakglass, users_admin
from app.services.admin.audit import audit
from app.services.auth.otp import OtpRequestThrottledError
from app.services.dashboard.holdings import compute_holdings

router = APIRouter(prefix="/admin/api/users", tags=["admin-users"])


class Reason(ReasonBody):
    reason: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class Destination(Reason):
    channel: Literal["email", "phone"]


class NoteRequest(Reason):
    note: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class GrantRequest(Reason):
    ticket: str = Field(min_length=1, max_length=200, pattern=r"\S")
    minutes: Literal[30]


class Requested(BaseModel):
    request_id: uuid.UUID


def _call(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except OtpRequestThrottledError as exc:
        raise HTTPException(429, "resend_throttled", headers={"Retry-After":str(exc.retry_after_seconds)}) from None
    except LookupError:
        raise HTTPException(404, "not_found") from None
    except breakglass.ApprovalExpired as exc:
        raise HTTPException(403, str(exc)) from None
    except PermissionError:
        raise HTTPException(403, "permission_denied") from None
    except ValueError:
        raise HTTPException(422, "invalid_action") from None


@router.get("", response_model=list[users_admin.UserHit])
def search(q: str = "", actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    rows = users_admin.search(db, q)
    audit(db, actor, "users.search", "users", after={"rows":len(rows)}, reason="Search accounts")
    db.commit()
    return rows


@router.get("/export.csv")
def export(q: str = "", actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    rows = [r.model_dump() for r in users_admin.search(db, q, limit=None)]
    audit(db, actor, "users.export", "users", after={"rows":len(rows)}, reason="Export account search")
    db.commit()
    return csv_response(rows, [("account_id", "Account"), ("email_masked", "Email"), ("phone_last4", "Phone last 4"), ("id_short", "ID")], "users.csv")


@router.get("/{account_id}", response_model=users_admin.AccountView)
def account(account_id: uuid.UUID, actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    result = _call(users_admin.account, db, account_id)
    audit(db, actor, "users.read", str(account_id), reason="Read account support details")
    db.commit()
    return result


@router.post("/{account_id}/resend-code", status_code=204)
def resend_code(account_id: uuid.UUID, body: Destination,
                actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    _call(users_admin.resend_code, db, actor, account_id, **body.model_dump())


@router.post("/{account_id}/unlock", status_code=204)
def unlock(account_id: uuid.UUID, body: Destination,
           actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    _call(users_admin.unlock, db, actor, account_id, **body.model_dump())


@router.post("/{account_id}/request-deletion", status_code=204)
def request_deletion(account_id: uuid.UUID, body: Reason,
                     actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    _call(users_admin.request_deletion, db, actor, account_id, **body.model_dump())


@router.post("/{account_id}/restore-in-grace", status_code=204)
def restore(account_id: uuid.UUID, body: Reason,
            actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    _call(users_admin.restore_in_grace, db, actor, account_id, **body.model_dump())


@router.post("/{account_id}/reissue-undo-link")
def reissue(account_id: uuid.UUID, body: Reason,
            actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    return {"sent":_call(users_admin.reissue_undo_link, db, actor, account_id, **body.model_dump())}


@router.post("/{account_id}/notes", status_code=204)
def note(account_id: uuid.UUID, body: NoteRequest,
         actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    _call(users_admin.add_note, db, actor, account_id, **body.model_dump())


@router.post("/{account_id}/breakglass/request", status_code=201, response_model=Requested)
def request_grant(account_id: uuid.UUID, body: GrantRequest,
                  actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    return Requested(request_id=_call(breakglass.request, db, actor, account_id, **body.model_dump()))


@router.post("/{account_id}/breakglass/{request_id}/approve", status_code=204)
def approve(account_id: uuid.UUID, request_id: uuid.UUID, body: Reason,
            actor: AdminUser = Depends(require_admin("breakglass.grant")), db: Session = Depends(get_db)):
    pending = breakglass._events(db, "breakglass.request", str(request_id))
    if not pending or pending[0].after.get("account_id") != str(account_id):
        raise HTTPException(404, "not_found")
    _call(breakglass.approve, db, actor, request_id, **body.model_dump())


@router.post("/{account_id}/breakglass/open", response_model=breakglass.Grant)
def open_grant(account_id: uuid.UUID, actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    return _call(breakglass.open, db, actor, account_id)


@router.get("/{account_id}/breakglass/portfolio")
async def portfolio(account_id: uuid.UUID, actor: AdminUser = Depends(require_admin("users.support")), db: Session = Depends(get_db)):
    grant = breakglass.active_grant(db, actor, account_id, datetime.now(timezone.utc))
    if grant is None:
        raise HTTPException(403, "grant_required")
    member_ids = list(db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == account_id)))
    rows = await compute_holdings(db, member_ids, stored_only=True)
    # Recheck after computation, before releasing any private response.
    if breakglass.active_grant(db, actor, account_id, datetime.now(timezone.utc)) is None:
        raise HTTPException(403, "grant_expired")
    audit(db, actor, "breakglass.read", str(account_id), after={"request_id":str(grant.request_id), "page":"portfolio"}, reason="Read under approved break-glass grant")
    db.commit()
    return {"account_id":str(account_id), "expires_at":grant.expires_at,
            "holdings":[r.model_dump(exclude={"folios"}) for r in rows]}
