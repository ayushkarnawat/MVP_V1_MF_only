import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, Uuid, func, text
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from app.db.base import Base


class _UTCDateTime(TypeDecorator[datetime]):
    """Store UTC instants and restore the offset omitted by SQLite."""

    impl = DateTime(timezone=True)
    cache_ok = True

    @staticmethod
    def _utc(value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return self._utc(value)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        return self._utc(value)


class NotificationKind(Base):
    __tablename__ = "notification_kinds"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    label: Mapped[str] = mapped_column(String, nullable=False)
    channels: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    default_on: Mapped[dict[str, bool]] = mapped_column(JSON, nullable=False)
    can_turn_off: Mapped[bool] = mapped_column(Boolean, nullable=False)
    email_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    template_key: Mapped[str] = mapped_column(String(100), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("account_id", "dedupe_key", name="uq_notifications_account_dedupe"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(ForeignKey("notification_kinds.key"), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(String, nullable=False)
    link: Mapped[str | None] = mapped_column(String)
    facts: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    dedupe_key: Mapped[str] = mapped_column(String, nullable=False)
    show_in_app: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(_UTCDateTime(), server_default=func.now(), nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(_UTCDateTime())


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"
    __table_args__ = (Index("ix_notification_deliveries_status_next_attempt", "status", "next_attempt_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    notification_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("notifications.id"), index=True)
    account_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(ForeignKey("notification_kinds.key"), nullable=False)
    channel: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    next_attempt_at: Mapped[datetime | None] = mapped_column(_UTCDateTime())
    send_after: Mapped[datetime | None] = mapped_column(_UTCDateTime())
    provider_id: Mapped[str | None] = mapped_column(String)
    sent_at: Mapped[datetime | None] = mapped_column(_UTCDateTime())
    error: Mapped[str | None] = mapped_column(String)
    to_hash: Mapped[str | None] = mapped_column(String(64))
    to_masked: Mapped[str | None] = mapped_column(String)
    dedupe_key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(_UTCDateTime(), server_default=func.now(), nullable=False)


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"
    __table_args__ = (
        UniqueConstraint("account_id", "kind", "channel", "member_id", name="uq_notification_preferences_scope"),
        # SQL NULLs do not collide in the four-column constraint above.
        Index("uq_notification_preferences_account_scope", "account_id", "kind", "channel", unique=True,
              sqlite_where=text("member_id IS NULL"), postgresql_where=text("member_id IS NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    account_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    # The wildcard kind/channel pair stores the account snooze.
    kind: Mapped[str] = mapped_column(String(100), nullable=False)
    channel: Mapped[str] = mapped_column(String, nullable=False)
    on: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    member_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("household_members.id"))
    snooze_until: Mapped[datetime | None] = mapped_column(_UTCDateTime())


class EmailSuppression(Base):
    __tablename__ = "email_suppressions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    address_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    address_masked: Mapped[str] = mapped_column(String, nullable=False)
    reason: Mapped[str] = mapped_column(String, nullable=False)
    first_seen_at: Mapped[datetime] = mapped_column(_UTCDateTime(), server_default=func.now(), nullable=False)
    source_provider_id: Mapped[str | None] = mapped_column(String)
