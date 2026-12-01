import csv
import json
import re
import uuid
from datetime import date, datetime, time, timedelta, timezone
from io import StringIO
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminAuditLog, AdminUser
from app.services.admin.audit import ChainReport, audit as write_audit, scrub, verify_chain
from app.services.admin.cron import IST
from app.services.admin.crypto import redact


router = APIRouter(prefix="/admin/api/audit", tags=["admin-audit"])
_ROLES = ("owner", "ops", "support", "reviewer")
_MODULES = {"settings": "Rules", "flags": "Flags", "signin": "Sign-in", "admins": "Admins",
            "audit": "Audit", "jobs": "Jobs", "pipelines": "Data pipelines", "users": "Users"}
_ACTIONS = {"signin.ok": "Signed in", "signin.failed": "Sign-in failed", "signin.locked": "Locked after 5 wrong codes",
            "signin.sign_out": "Signed out", "admins.invite": "Invited admin", "admins.role": "Changed admin role",
            "admins.deactivate": "Deactivated admin", "admins.reset_signin": "Reset admin sign-in",
            "admins.revoke_session": "Ended admin session", "settings.propose": "Proposed setting",
            "settings.approve": "Approved setting", "settings.reject": "Rejected setting", "settings.rollback": "Rolled back setting",
            "flags.propose": "Proposed flag change", "flags.approve": "Approved flag change", "flags.kill": "Turned flag off",
            "jobs.run": "Ran job", "audit.export": "Exported audit CSV"}


class AuditRow(BaseModel):
    id: int
    at: datetime
    who: str
    role: Literal["owner", "ops", "support", "reviewer"] | None
    module: str
    action_text: str
    before_after: str
    reason: str


class AuditResponse(BaseModel):
    rows: list[AuditRow]
    total: int
    next: str | None


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _bound(value: str, *, until: bool) -> datetime:
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            day = date.fromisoformat(value) + (timedelta(days=1) if until else timedelta())
            return datetime.combine(day, time.min, tzinfo=IST).astimezone(timezone.utc)
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return (parsed.replace(tzinfo=IST) if parsed.tzinfo is None else parsed).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise HTTPException(422, "invalid_audit_date") from None


def _filters(person: str | None, module: str | None, since: str | None, until: str | None) -> list[ColumnElement[bool]]:
    conditions = []
    if person:
        try:
            actor_id = uuid.UUID(person)
        except ValueError:
            conditions.append(AdminAuditLog.actor_label.in_([person, *[f"{person} ({role})" for role in _ROLES]]))
        else:
            conditions.append(AdminAuditLog.actor_id == actor_id)
    if module:
        prefix = next((key for key, label in _MODULES.items() if label == module), module)
        escaped = prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        conditions.append(AdminAuditLog.action.like(escaped + ".%", escape="\\"))
    if since:
        conditions.append(AdminAuditLog.at >= _bound(since, until=False))
    if until:
        conditions.append(AdminAuditLog.at < _bound(until, until=True))
    return conditions


def _value(value: object) -> str:
    if value is None:
        return "—"
    value = scrub(value)
    if isinstance(value, dict) and "value" in value:
        return _value(value["value"])
    if isinstance(value, dict) and "on" in value:
        return "on" if value["on"] else "off"
    return redact(value if isinstance(value, str) else json.dumps(value, sort_keys=True, separators=(",", ":")))


def _view(row: AdminAuditLog) -> AuditRow:
    who, role = row.actor_label, None
    if who == "system":
        who = "— system"
    else:
        for candidate in _ROLES:
            suffix = f" ({candidate})"
            if who.endswith(suffix):
                who, role = who[:-len(suffix)], candidate
                break
    prefix = row.action.split(".", 1)[0]
    before_after = "—" if row.before is None and row.after is None else f"{_value(row.before)} → {_value(row.after)}"
    action_text = _ACTIONS.get(row.action, row.action)
    if row.action in _ACTIONS and prefix in {"settings", "flags"}:
        details = row.after if isinstance(row.after, dict) else row.before if isinstance(row.before, dict) else {}
        if isinstance(details.get("key"), str):
            action_text += " " + details["key"]
        if prefix == "flags" and isinstance(details.get("environment"), str):
            action_text += " (" + details["environment"] + ")"
    elif row.action == "jobs.run":
        action_text += " " + row.target
    return AuditRow(id=row.id, at=_utc(row.at), who=who, role=role, module=_MODULES.get(prefix, prefix),
                    action_text=redact(action_text), before_after=before_after, reason=redact(row.reason))


@router.get("", response_model=AuditResponse)
def list_audit(person: str | None = None, module: str | None = None, since: str | None = None, until: str | None = None,
               cursor: str | None = None, limit: int = Query(default=50, ge=1, le=200),
               actor: AdminUser = Depends(require_admin("audit.view")), db: Session = Depends(get_db)) -> AuditResponse:
    conditions = _filters(person, module, since, until)
    total = db.scalar(select(func.count()).select_from(AdminAuditLog).where(*conditions))
    query = select(AdminAuditLog).where(*conditions)
    if cursor is not None:
        if not re.fullmatch(r"[1-9][0-9]*", cursor):
            raise HTTPException(422, "invalid_audit_cursor")
        query = query.where(AdminAuditLog.id < int(cursor))
    rows = db.scalars(query.order_by(AdminAuditLog.id.desc()).limit(limit + 1)).all()
    return AuditResponse(rows=[_view(row) for row in rows[:limit]], total=total,
                         next=str(rows[limit - 1].id) if len(rows) > limit else None)


def _csv_cell(value: object) -> str:
    value = "" if value is None else str(value)
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value


@router.get("/export.csv")
def export_audit(person: str | None = None, module: str | None = None, since: str | None = None, until: str | None = None,
                 actor: AdminUser = Depends(require_admin("audit.export")), db: Session = Depends(get_db)) -> Response:
    rows = db.scalars(select(AdminAuditLog).where(*_filters(person, module, since, until))
                      .order_by(AdminAuditLog.id.desc())).all()
    output = StringIO()
    columns = ["id", "at", "who", "role", "module", "action_text", "before_after", "reason"]
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        values = _view(row).model_dump(mode="json")
        writer.writerow({key: _csv_cell(value) for key, value in values.items()})
    write_audit(db, actor, "audit.export", "audit", after={"rows": len(rows)}, reason="Audit CSV exported")
    db.commit()
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="admin-audit.csv"'})


@router.get("/verify", response_model=ChainReport)
def verify_audit(actor: AdminUser = Depends(require_admin("audit.view")), db: Session = Depends(get_db)) -> ChainReport:
    return verify_chain(db)
