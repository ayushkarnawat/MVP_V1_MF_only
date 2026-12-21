"""Account notifications and signed, scanner-safe email unsubscribe."""

import uuid
import json
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.config import settings
from app.db.session import get_db
from app.models.notifications import Notification, NotificationKind
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.notifications.preferences import PreferencesIn, PreferencesOut, read_preferences, write_preferences, unsubscribe
from app.services.notifications.tokens import read_unsubscribe_token
from app.services.notifications.feedback import SnsVerificationError, apply_feedback, verify_sns_message

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.post('/ses-feedback')
async def ses_feedback(request: Request, db: Session = Depends(get_db)) -> dict[str, bool]:
    try:
        envelope = await request.json()
        if not isinstance(envelope, dict):
            raise SnsVerificationError('Expected SNS object')
        await run_in_threadpool(verify_sns_message, envelope)
    except (SnsVerificationError, ValueError, TypeError) as exc:
        raise HTTPException(403, 'Invalid SNS message') from exc
    if envelope['Type'] == 'Notification':
        try:
            message = json.loads(envelope['Message'])
        except (ValueError, TypeError) as exc:
            raise HTTPException(403, 'Invalid SES message') from exc
        if not isinstance(message, dict):
            raise HTTPException(403, 'Invalid SES message')
        from app.services.admin.email_admin import record_events
        record_events(db, apply_feedback(db, message))
        db.commit()
    return {'ok': True}


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: str
    title: str
    body: str
    link: str | None
    read_at: datetime | None
    created_at: datetime


def _visible(account_id: uuid.UUID):
    return (
        Notification.account_id == account_id,
        Notification.show_in_app.is_(True),
        Notification.created_at >= datetime.now(timezone.utc) - timedelta(days=90),
    )


@router.get("", response_model=list[NotificationOut])
def list_notifications(unread: bool | None = None, kind: str | None = None,
                       limit: int = Query(50, ge=1, le=200),
                       user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    query = select(Notification).where(*_visible(user.id))
    if unread is not None:
        query = query.where(Notification.read_at.is_(None) if unread else Notification.read_at.is_not(None))
    if kind is not None:
        query = query.where(Notification.kind == kind)
    return db.scalars(query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)).all()


@router.get("/unread-count")
def unread_count(user: User = Depends(get_data_user), db: Session = Depends(get_db)) -> dict[str, int]:
    return {"count": db.scalar(select(func.count()).select_from(Notification).where(
        *_visible(user.id), Notification.read_at.is_(None),
    ))}


@router.post("/read-all")
def read_all(user: User = Depends(get_data_user), db: Session = Depends(get_db)) -> dict[str, int]:
    result = db.execute(update(Notification).where(*_visible(user.id), Notification.read_at.is_(None))
                        .values(read_at=datetime.now(timezone.utc)))
    db.commit()
    return {"updated": result.rowcount}


@router.post("/{id}/read", status_code=204)
def mark_read(id: uuid.UUID, user: User = Depends(get_data_user), db: Session = Depends(get_db)) -> Response:
    row = db.scalar(select(Notification).where(*_visible(user.id), Notification.id == id))
    if row is None:
        raise HTTPException(404, "Notification not found")
    db.execute(update(Notification).where(Notification.id == id, Notification.read_at.is_(None))
               .values(read_at=datetime.now(timezone.utc)))
    db.commit()
    return Response(status_code=204)


@router.get("/preferences", response_model=PreferencesOut)
def preferences(user: User = Depends(get_data_user), db: Session = Depends(get_db)) -> PreferencesOut:
    return read_preferences(db, user.id)


@router.put("/preferences", response_model=PreferencesOut)
def put_preferences(data: PreferencesIn, user: User = Depends(get_data_user), db: Session = Depends(get_db)) -> PreferencesOut:
    try:
        write_preferences(db, user.id, data)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(422, str(exc)) from exc
    db.commit()
    return read_preferences(db, user.id)


def _unsubscribe_scope(db: Session, token: str) -> tuple[uuid.UUID, NotificationKind]:
    scope = read_unsubscribe_token(token)
    if scope is not None:
        account_id, key = scope
        kind = db.get(NotificationKind, key)
        if db.get(User, account_id) is not None and kind is not None and kind.can_turn_off and "email" in kind.channels:
            return account_id, kind
    raise HTTPException(404, "Unsubscribe link not found")


def _page(content: str) -> HTMLResponse:
    manage = escape(settings.frontend_base_url.rstrip("/") + "/profile/settings/notifications", quote=True)
    return HTMLResponse(
        '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
        'content="width=device-width, initial-scale=1"><title>Notifications | Unifolio</title></head>'
        f'<body><main>{content}<p><a href="{manage}">Manage notifications</a></p></main></body></html>',
        headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                 "Content-Security-Policy": "default-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"},
    )


@router.get("/unsubscribe/{token}", response_class=HTMLResponse)
def confirm_unsubscribe(token: str, db: Session = Depends(get_db)) -> HTMLResponse:
    _, kind = _unsubscribe_scope(db, token)
    return _page(f'<h1>Unsubscribe</h1><p>Stop {escape(kind.label)} emails?</p>'
                 '<form method="post"><button type="submit">Unsubscribe</button></form>')


@router.post("/unsubscribe/{token}", response_class=HTMLResponse)
def post_unsubscribe(token: str, db: Session = Depends(get_db)) -> HTMLResponse:
    account_id, kind = _unsubscribe_scope(db, token)
    unsubscribe(db, account_id, kind.key)
    db.commit()
    return _page(f'<h1>Unsubscribed</h1><p>You will not get {escape(kind.label)} emails.</p>')
