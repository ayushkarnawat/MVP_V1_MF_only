import hashlib
import json
import re
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Mapping

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.admin import AdminAuditLog, AdminUser


request_reason: ContextVar[str | None] = ContextVar("admin_request_reason", default=None)

_GENESIS = "0" * 64
_SECRET_KEY = re.compile(r"secret|token|password|totp|recovery|otp|pan", re.IGNORECASE)


@dataclass(frozen=True)
class ChainReport:
    ok: bool
    checked: int
    first_bad_id: int | None
    head_id: int | None
    head_hash: str | None


def scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: "[removed]" if _SECRET_KEY.search(str(key)) else scrub(item)
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [scrub(item) for item in value]
    return value


def _digest(row: Mapping[str, Any]) -> str:
    at = row["at"]
    if at.tzinfo is None:
        at = at.replace(tzinfo=timezone.utc)
    payload = {key: row[key] for key in ("actor_label", "action", "target", "before", "after", "reason")}
    payload["actor_id"] = str(row["actor_id"]) if row["actor_id"] is not None else None
    payload["at"] = at.astimezone(timezone.utc).isoformat(timespec="microseconds")
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256((row["prev_hash"] + canonical).encode("utf-8")).hexdigest()


def _lock_writer(db: Session) -> None:
    connection = db.connection()
    if connection.dialect.name == "postgresql":
        connection.execute(text("SELECT pg_advisory_xact_lock(7001)"))
    elif connection.dialect.name == "sqlite":
        if not connection.connection.driver_connection.in_transaction:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        else:
            # Upgrade an existing deferred transaction before reading the chain head.
            # No rows match, so the append-only row trigger does not fire.
            connection.exec_driver_sql("UPDATE admin_audit_log SET id=id WHERE 0")
    else:
        raise RuntimeError("Unsupported audit database dialect")


def _write(db: Session, actor: AdminUser | None, action: str, target: str, *,
           before: Any, after: Any, reason: str) -> None:
    try:
        if not reason.strip():
            raise ValueError("Audit reason is required")
        if "." not in action:
            raise ValueError("Audit action must contain a dot")
        with db.no_autoflush:
            _lock_writer(db)
            db.flush()
            previous = db.scalar(select(AdminAuditLog.hash).order_by(AdminAuditLog.id.desc()).limit(1))
            values = dict(actor_id=actor.id if actor is not None else None,
                          actor_label=f"{actor.name} ({actor.role})" if actor is not None else "system",
                          action=action, target=target, before=scrub(before), after=scrub(after),
                          reason=reason, at=datetime.now(timezone.utc), prev_hash=previous or _GENESIS)
            row = AdminAuditLog(**values, hash=_digest(values))
            db.add(row)
            db.flush()
    except Exception:
        db.rollback()
        raise


def audit(db: Session, actor: AdminUser, action: str, target: str, *,
          before: Any = None, after: Any = None, reason: str) -> None:
    _write(db, actor, action, target, before=before, after=after, reason=request_reason.get() or reason)


def audit_system(db: Session, action: str, target: str, *, after: Any = None, reason: str) -> None:
    _write(db, None, action, target, before=None, after=after, reason=reason)


def verify_chain(db: Session, *, since_id: int | None = None,
                 expected_head: tuple[int | None, str | None] | None = None) -> ChainReport:
    table = AdminAuditLog.__table__
    with db.no_autoflush:
        anchor = None
        query = select(table).order_by(table.c.id)
        if since_id is not None:
            anchor = db.execute(select(table).where(table.c.id < since_id)
                                .order_by(table.c.id.desc()).limit(1)).mappings().first()
            query = query.where(table.c.id >= since_id)
        rows = db.execute(query).mappings().all()
    head = rows[-1] if rows else anchor
    head_id = head["id"] if head is not None else None
    head_hash = head["hash"] if head is not None else None
    if expected_head is not None and expected_head[0] is not None:
        expected_id, expected_hash = expected_head
        checkpoint_hash = db.scalar(select(table.c.hash).where(table.c.id == expected_id))
        if head_id is None or head_id < expected_id or checkpoint_hash != expected_hash:
            return ChainReport(False, 0, expected_id, head_id, head_hash)
    previous = anchor["hash"] if anchor is not None else _GENESIS
    for checked, row in enumerate(rows, start=1):
        if row["prev_hash"] != previous or row["hash"] != _digest(row):
            return ChainReport(False, checked, row["id"], head_id, head_hash)
        previous = row["hash"]
    return ChainReport(True, len(rows), None, head_id, head_hash)
