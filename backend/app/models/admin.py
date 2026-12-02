import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from sqlalchemy import JSON, BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, Uuid, event, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.db.admin_audit_trigger_sql import install_admin_audit_triggers
from app.db.base import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


_json = JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")
_bigint = BigInteger().with_variant(Integer, "sqlite")


class AdminUser(Base):
    __tablename__ = "admin_users"
    __table_args__ = (
        CheckConstraint("role IN ('owner','ops','support','reviewer')", name="ck_admin_users_role"),
        CheckConstraint("status IN ('invited','active','deactivated')", name="ck_admin_users_status"),
        CheckConstraint("email = lower(email)", name="ck_admin_users_email_lower"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String, unique=True)
    name: Mapped[str] = mapped_column(String)
    role: Mapped[Literal["owner", "ops", "support", "reviewer"]] = mapped_column(String)
    status: Mapped[Literal["invited", "active", "deactivated"]] = mapped_column(String, default="invited", server_default="invited")
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_sign_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invited_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @validates("email")
    def _lower_email(self, key: str, value: str) -> str:
        return value.lower()


class AdminSigninSource(Base):
    __tablename__ = "admin_signin_sources"

    admin_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("admin_users.id"), primary_key=True)
    ip_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AdminSession(Base):
    __tablename__ = "admin_sessions"
    __table_args__ = (CheckConstraint("stage IN ('email','active')", name="ck_admin_sessions_stage"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    admin_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("admin_users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    stage: Mapped[Literal["email", "active"]] = mapped_column(String, default="email", server_default="email")
    code_hash: Mapped[str | None] = mapped_column(String(64))
    code_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    code_attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    last_code_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    end_reason: Mapped[str | None] = mapped_column(String)
    ip_hash: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str | None] = mapped_column(Text)


class AdminAuditLog(Base):
    __tablename__ = "admin_audit_log"

    id: Mapped[int] = mapped_column(_bigint, primary_key=True, autoincrement=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id"))
    actor_label: Mapped[str] = mapped_column(String)
    action: Mapped[str] = mapped_column(String, index=True)
    target: Mapped[str] = mapped_column(String)
    before: Mapped[Any | None] = mapped_column(_json, nullable=True)
    after: Mapped[Any | None] = mapped_column(_json, nullable=True)
    reason: Mapped[str] = mapped_column(Text)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)
    prev_hash: Mapped[str] = mapped_column(String(64))
    hash: Mapped[str] = mapped_column(String(64))


@event.listens_for(AdminAuditLog.__table__, "after_create")
def _audit_triggers(target, connection, **kwargs) -> None:
    install_admin_audit_triggers(connection)


class AdminAuditVerification(Base):
    __tablename__ = "admin_audit_verifications"

    id: Mapped[int] = mapped_column(_bigint, primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    head_id: Mapped[int | None] = mapped_column(_bigint)
    head_hash: Mapped[str | None] = mapped_column(String(64))
    ok: Mapped[bool] = mapped_column(Boolean)


@event.listens_for(AdminAuditVerification.__table__, "after_create")
def _verification_triggers(target, connection, **kwargs) -> None:
    install_admin_audit_triggers(connection, table="admin_audit_verifications")


class JobRegistry(Base):
    __tablename__ = "job_registry"

    name: Mapped[str] = mapped_column(String, primary_key=True)
    group: Mapped[str] = mapped_column(String)
    display_name: Mapped[str] = mapped_column(String)
    schedule: Mapped[str] = mapped_column(String)
    owner: Mapped[str] = mapped_column(String)
    expected_minutes: Mapped[int] = mapped_column(Integer)
    late_after_minutes: Mapped[int] = mapped_column(Integer)
    recorded: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class JobExecution(Base):
    __tablename__ = "job_executions"
    __table_args__ = (
        CheckConstraint("status IN ('running','ok','attention','failed','missed')", name="ck_job_executions_status"),
        Index("ix_job_executions_job_started_at", "job", "started_at"),
        Index("ix_job_executions_status_started_at", "status", "started_at"),
        Index("uq_job_executions_missed_slot", "job", "expected_at", unique=True,
              sqlite_where=text("status = 'missed'"), postgresql_where=text("status = 'missed'")),
    )

    id: Mapped[int] = mapped_column(_bigint, primary_key=True, autoincrement=True)
    job: Mapped[str] = mapped_column(ForeignKey("job_registry.name"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[Literal["running", "ok", "attention", "failed", "missed"]] = mapped_column(String, default="running", server_default="running")
    exit_code: Mapped[int | None] = mapped_column(Integer)
    counts: Mapped[dict[str, Any]] = mapped_column(_json, default=dict, server_default=text("'{}'"))
    warnings: Mapped[list[str]] = mapped_column(_json, default=list, server_default=text("'[]'"))
    log_excerpt: Mapped[str] = mapped_column(Text, default="", server_default="")
    triggered_by: Mapped[str] = mapped_column(String)
    expected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    params: Mapped[dict[str, Any]] = mapped_column(_json, default=dict, server_default=text("'{}'"))
    dry_run: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
