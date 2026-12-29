import re
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, JSON, String, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.db.base import Base

DOCUMENT_KINDS = ("soa", "gains", "confirmation", "form", "kyc_ack", "nomination_ack", "other", "report")


def now():
    return datetime.now(timezone.utc)


class VaultDocument(Base):
    __tablename__ = "vault_documents"
    __table_args__ = (
        CheckConstraint("kind IN ('soa','gains','confirmation','form','kyc_ack','nomination_ack','other','report')", name="ck_vault_document_kind"),
        CheckConstraint("source IN ('forward','request','upload','created')", name="ck_vault_document_source"),
        CheckConstraint("status IN ('filed','needs_password','needs_owner','rejected')", name="ck_vault_document_status"),
        CheckConstraint("scope = 'mf'", name="ck_vault_document_scope"),
        CheckConstraint("report_kind IS NULL OR report_kind IN ('tax','journal','what_if','mira_receipt')", name="ck_vault_report_kind"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    scope: Mapped[str] = mapped_column(String(8), default="mf", server_default="mf")
    member_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("household_members.id", ondelete="SET NULL"))
    member_ids: Mapped[list[str]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"), default=list)
    folio_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("folios.id", ondelete="SET NULL"))
    scheme_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("schemes.id", ondelete="SET NULL"))
    stored_object_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stored_objects.id"), unique=True)
    kind: Mapped[str] = mapped_column(String(24))
    report_kind: Mapped[str | None] = mapped_column(String(16))
    report_params: Mapped[dict | None] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    source: Mapped[str] = mapped_column(String(16))
    issuer: Mapped[str | None] = mapped_column(String)
    title: Mapped[str] = mapped_column(String)
    period_from: Mapped[date | None] = mapped_column(Date)
    period_to: Mapped[date | None] = mapped_column(Date)
    size: Mapped[int] = mapped_column(Integer)
    pages: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(24), default="filed", server_default="filed")
    inbox_item_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("statement_inbox_items.id", ondelete="SET NULL", use_alter=True, name="fk_vault_document_inbox_item"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StatementRequest(Base):
    __tablename__ = "statement_requests"
    __table_args__ = (
        CheckConstraint("registrar IN ('cams','kfintech')", name="ck_statement_request_registrar"),
        CheckConstraint("status IN ('waiting','overdue','arrived','expired','cancelled')", name="ck_statement_request_status"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("household_members.id", ondelete="CASCADE"))
    registrar: Mapped[str] = mapped_column(String(16))
    folio_ids: Mapped[list[str]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    period_from: Mapped[date | None] = mapped_column(Date)
    period_to: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(16), default="waiting", server_default="waiting")
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    overdue_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by_document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vault_documents.id", ondelete="SET NULL"))


class StatementInbox(Base):
    __tablename__ = "statement_inboxes"
    __table_args__ = (CheckConstraint("status IN ('active','paused','revoked')", name="ck_statement_inbox_status"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token: Mapped[str] = mapped_column(String(10), unique=True)
    status: Mapped[str] = mapped_column(String(16), default="active", server_default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    gmail_code_enc: Mapped[str | None] = mapped_column(String)
    gmail_code_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notify_attention: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")

    @validates("token")
    def validate_token(self, key: str, value: str) -> str:
        if not re.fullmatch(r"[a-z0-9]{10}", value):
            raise ValueError("Invalid inbox token")
        return value


class StatementInboxItem(Base):
    __tablename__ = "statement_inbox_items"
    __table_args__ = (CheckConstraint("outcome IN ('filed','needs_password','needs_owner','cas_not_kept','rejected','storage_full','gmail_code')", name="ck_statement_inbox_item_outcome"),)
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    inbox_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("statement_inboxes.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    sender_domain: Mapped[str] = mapped_column(String)
    sender_masked: Mapped[str] = mapped_column(String)
    subject: Mapped[str] = mapped_column(String(200))
    attachment_name: Mapped[str | None] = mapped_column(String)
    outcome: Mapped[str] = mapped_column(String(24))
    reasons: Mapped[list[str]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"), default=list)
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vault_documents.id", ondelete="SET NULL", use_alter=True, name="fk_statement_item_document"))
    held_object_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stored_objects.id", ondelete="SET NULL"))
    held_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    name_enc: Mapped[str | None] = mapped_column(String)
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StatementPassword(Base):
    __tablename__ = "statement_passwords"
    __table_args__ = (
        UniqueConstraint("member_id", "registrar", name="uq_statement_password_member_registrar"),
        CheckConstraint("registrar IN ('cams','kfintech')", name="ck_statement_password_registrar"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("household_members.id", ondelete="CASCADE"))
    registrar: Mapped[str] = mapped_column(String(16))
    sender_domain: Mapped[str] = mapped_column(String)
    password_enc: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
