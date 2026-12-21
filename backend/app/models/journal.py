import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (JSON, BigInteger, Boolean, CheckConstraint, Date, DateTime,
                        ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid, text)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.stored_objects import StoredObject  # noqa: F401


LINK_KINDS = ("scheme", "member", "goal", "folio", "transaction", "contact",
              "vault_document", "event", "tax_year")
JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")
FTS_EXPRESSION = "to_tsvector('simple', coalesce(title,'')||' '||coalesce(body_text,''))"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JournalNoteType(Base):
    __tablename__ = "journal_note_types"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_journal_type_user_name"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200))
    colour: Mapped[str] = mapped_column(String(32))
    template: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JournalNote(Base):
    __tablename__ = "journal_notes"
    __table_args__ = (
        Index("ix_journal_notes_user_deleted_date", "user_id", "deleted_at", "note_date"),
        CheckConstraint("version >= 1", name="ck_journal_note_version"),
        Index("ix_journal_notes_fts", text(FTS_EXPRESSION), postgresql_using="gin").ddl_if(dialect="postgresql"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(32))
    custom_type_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("journal_note_types.id", ondelete="SET NULL"))
    title: Mapped[str] = mapped_column(String(200))
    body_json: Mapped[dict] = mapped_column(JSON_TYPE)
    body_text: Mapped[str] = mapped_column(Text)
    note_date: Mapped[date] = mapped_column(Date)
    tags: Mapped[list[str]] = mapped_column(JSON_TYPE, default=list, server_default="[]")
    pinned: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    review_on: Mapped[date | None] = mapped_column(Date)
    snapshots: Mapped[dict | None] = mapped_column(JSON_TYPE)
    version: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, server_default=text("CURRENT_TIMESTAMP"))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JournalNoteLink(Base):
    __tablename__ = "journal_note_links"
    __table_args__ = (
        Index("ix_journal_links_kind_target", "kind", "target_id"),
        CheckConstraint("kind IN (" + ",".join(repr(k) for k in LINK_KINDS) + ")", name="ck_journal_link_kind"),
    )

    note_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("journal_notes.id", ondelete="CASCADE"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(32), primary_key=True)
    target_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    is_explicit: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class JournalNoteVersion(Base):
    __tablename__ = "journal_note_versions"

    note_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("journal_notes.id", ondelete="CASCADE"), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    body_json: Mapped[dict] = mapped_column(JSON_TYPE)
    saved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, server_default=text("CURRENT_TIMESTAMP"))


class JournalCollection(Base):
    __tablename__ = "journal_collections"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(200))
    filter: Mapped[dict] = mapped_column(JSON_TYPE)
    position: Mapped[int] = mapped_column(Integer, default=0, server_default="0")


class JournalAttachment(Base):
    __tablename__ = "journal_attachments"

    note_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("journal_notes.id", ondelete="CASCADE"), primary_key=True)
    stored_object_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stored_objects.id"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String)
    bytes: Mapped[int] = mapped_column(BigInteger)


class PortfolioEvent(Base):
    __tablename__ = "portfolio_events"
    __table_args__ = (
        UniqueConstraint("dedupe_key", name="uq_portfolio_event_dedupe_key"),
        Index("ix_portfolio_events_user_history_dismissed_date", "user_id", "from_history", "dismissed_at", "occurred_on"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    member_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("household_members.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(64))
    subject: Mapped[str] = mapped_column(String)
    occurred_on: Mapped[date] = mapped_column(Date)
    facts: Mapped[dict] = mapped_column(JSON_TYPE)
    dedupe_key: Mapped[str] = mapped_column(String)
    from_history: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    noted_by_note_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("journal_notes.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, server_default=text("CURRENT_TIMESTAMP"))
