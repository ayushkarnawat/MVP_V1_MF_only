"""Tables used by the admin modules; customer privacy records outlive accounts."""

import uuid
from datetime import date, datetime, timezone
from typing import Any, Literal

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


_json = JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")


class AdminNote(Base):
    __tablename__ = "admin_notes"
    __table_args__ = (CheckConstraint("length(note) <= 2000", name="ck_admin_notes_length"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    note: Mapped[str] = mapped_column(String(2000))
    by_admin_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("admin_users.id"))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class ContentVersion(Base):
    __tablename__ = "content_versions"
    __table_args__ = (
        UniqueConstraint("kind", "key", "version", name="uq_content_versions_kind_key_version"),
        CheckConstraint("kind IN ('consent','tutorial','email_template','registrar_steps','mira_explainer')", name="ck_content_versions_kind"),
        CheckConstraint("status IN ('draft','approved','published','retired')", name="ck_content_versions_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    kind: Mapped[Literal["consent", "tutorial", "email_template", "registrar_steps"]] = mapped_column(String)
    key: Mapped[str] = mapped_column(String)
    version: Mapped[int] = mapped_column(Integer)
    body: Mapped[Any] = mapped_column(_json, nullable=False)
    status: Mapped[Literal["draft", "approved", "published", "retired"]] = mapped_column(String, default="draft", server_default="draft")
    needs_legal_ok: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    effective_from: Mapped[date] = mapped_column(Date)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("admin_users.id"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PrivacyRequest(Base):
    __tablename__ = "privacy_requests"
    __table_args__ = (
        CheckConstraint("kind IN ('access','correction','erasure','consent_withdrawal','grievance')", name="ck_privacy_requests_kind"),
        CheckConstraint("status IN ('open','export_ready','in_grace','done','rejected')", name="ck_privacy_requests_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)
    account_label: Mapped[str] = mapped_column(String)
    kind: Mapped[Literal["access", "correction", "erasure", "consent_withdrawal", "grievance"]] = mapped_column(String)
    detail: Mapped[str] = mapped_column(String)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[Literal["open", "export_ready", "in_grace", "done", "rejected"]] = mapped_column(String, default="open", server_default="open")
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    record: Mapped[dict[str, Any]] = mapped_column(_json, default=dict, server_default=text("'{}'"))


class EmailEvent(Base):
    __tablename__ = "email_events"
    __table_args__ = (
        UniqueConstraint("provider_id", "kind", "at", name="uq_email_events_provider_kind_at"),
        CheckConstraint("kind IN ('delivered','bounce','complaint')", name="ck_email_events_kind"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    provider_id: Mapped[str] = mapped_column(String)
    delivery_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("notification_deliveries.id"), index=True)
    kind: Mapped[Literal["delivered", "bounce", "complaint"]] = mapped_column(String)
    permanent: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SiteBanner(Base):
    __tablename__ = "site_banners"
    __table_args__ = (
        CheckConstraint("length(text) <= 300", name="ck_site_banners_length"),
        CheckConstraint("tone IN ('info','warn')", name="ck_site_banners_tone"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    text: Mapped[str] = mapped_column(String(300))
    tone: Mapped[Literal["info", "warn"]] = mapped_column(String)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("admin_users.id"))
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
