import uuid
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.admin.reason import ReasonBody
from app.api.admin.csv import csv_response
from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.services.admin import quality

router = APIRouter(prefix="/admin/api/quality", tags=["admin-quality"])


class ResolveRequest(ReasonBody):
    action: Literal["add", "link", "discard", "seen"]
    link_to: uuid.UUID | None = None
    reason: str = Field(min_length=1, max_length=2000, pattern=r"\S")


@router.get("", response_model=quality.QualityTiles)
def page(actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)):
    return quality.tiles(db, datetime.now(timezone.utc))


def _queue(db: Session, kind: str | None, cursor: uuid.UUID | None, *, limit: int | None = 100):
    try:
        return quality.queue(db, kind=kind, cursor=cursor, limit=limit)
    except ValueError:
        raise HTTPException(422, "invalid_queue_filter") from None


@router.get("/queue", response_model=list[quality.QueueRow])
def queue(kind: str | None = None, cursor: uuid.UUID | None = None,
          actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)):
    return _queue(db, kind, cursor)


@router.get("/queue.csv")
def export(kind: str | None = None, cursor: uuid.UUID | None = None,
           actor: AdminUser = Depends(require_admin("jobs.view")), db: Session = Depends(get_db)):
    rows = [dict(id=str(r.id), kind=r.kind, account=r.account_label, folio=r.folio_label, what=r.what,
                 side_a_label=r.side_a.label, side_a=r.side_a.text, side_b_label=r.side_b.label, side_b=r.side_b.text)
            for r in _queue(db, kind, cursor, limit=None)]
    return csv_response(rows, [(k, label) for k, label in (("id", "ID"), ("kind", "Kind"), ("account", "Account"),
        ("folio", "Folio"), ("what", "What"), ("side_a_label", "Source A"), ("side_a", "Side A"),
        ("side_b_label", "Source B"), ("side_b", "Side B"))], "quality.csv")


@router.post("/{difference_id}/resolve", status_code=204)
def resolve(difference_id: uuid.UUID, body: ResolveRequest,
            actor: AdminUser = Depends(require_admin("dataquality.run")), db: Session = Depends(get_db)):
    try:
        quality.resolve(db, actor, difference_id, **body.model_dump())
    except quality.AlreadyResolved:
        raise HTTPException(409, "already_resolved") from None
    except LookupError:
        raise HTTPException(404, "difference_not_found") from None
    except PermissionError:
        raise HTTPException(403, "permission_denied") from None
    except ValueError:
        raise HTTPException(422, "invalid_resolution") from None
