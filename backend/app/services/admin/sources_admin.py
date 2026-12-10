"""Source-watch projection; acknowledgements never change probe health."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog, AdminUser
from app.models.source_checks import SourceCheck
from app.services.admin.audit import audit
from app.services.admin.crypto import redact
from app.services.admin.quality import _authorize
from app.services.source_watch.registry import REGISTRY


class SourceRow(BaseModel):
    name: str
    expected_host: str
    used_by: str
    users_sent_here: bool
    state: Literal["ok", "changed", "known", "pending"]
    reason: str | None = None
    last_host: str | None = None
    last_status: int | None = None
    first_seen_at: datetime | None = None
    last_checked_at: datetime | None = None
    last_emailed_at: datetime | None = None
    known_block: str | None = None  # the registry's note for an accepted block (fix2-alerts)


def _incident(row: SourceCheck) -> dict:
    return {"fingerprint": row.registry_fingerprint, "reason": row.reason,
            "host": row.last_host, "kind": row.last_kind,
            "first_seen_at": row.first_seen_at.isoformat() if row.first_seen_at else None}


def rows(db: Session, *, view: str) -> list[SourceRow]:
    if view not in {"all", "changed", "known", "ok", "pending"}:
        raise ValueError("Unknown source view")
    checks = {r.source_name:r for r in db.scalars(select(SourceCheck))}
    known = {}
    for log in db.scalars(select(AdminAuditLog).where(AdminAuditLog.action == "sources.acknowledge").order_by(AdminAuditLog.id.desc())):
        known.setdefault(log.target, log.after)
    output = []
    for entry in REGISTRY:
        row = checks.get(entry.name)
        state = row.state if row else "pending"
        # A source answering with its registry-recorded block is "known" here, like an acknowledged one.
        if state == "blocked":
            state = "known"
        if row and state == "changed" and known.get(entry.name) == _incident(row):
            state = "known"
        if view != "all" and state != view:
            continue
        output.append(SourceRow(name=entry.name, expected_host=entry.expected_host, used_by=entry.used_by,
            users_sent_here=entry.users_sent_here, state=state, reason=redact(row.reason) if row and row.reason else None,
            last_host=row.last_host if row else None, last_status=row.last_status if row else None,
            first_seen_at=row.first_seen_at if row else None, last_checked_at=row.last_checked_at if row else None,
            last_emailed_at=row.last_emailed_at if row else None, known_block=entry.known_block))
    return output


def acknowledge(db: Session, actor: AdminUser, name: str, *, reason: str) -> None:
    try:
        current = _authorize(db, actor, reason)
        if not any(entry.name == name for entry in REGISTRY):
            raise LookupError("Source not found")
        row = db.scalar(select(SourceCheck).where(SourceCheck.source_name == name).with_for_update()
                        .execution_options(populate_existing=True))
        if row is None:
            raise LookupError("Source not checked")
        if row.state != "changed":
            raise ValueError("Source has no change to acknowledge")
        audit(db, current, "sources.acknowledge", name, before={"state": row.state}, after=_incident(row), reason=reason)
        db.commit()
    except Exception:
        db.rollback()
        raise
