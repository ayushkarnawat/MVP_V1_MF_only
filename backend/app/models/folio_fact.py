"""Current folio facts and the values they superseded."""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class FolioFact(Base):
    __tablename__ = "folio_facts"

    folio_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("folios.id"), primary_key=True)
    fact: Mapped[str] = mapped_column(String, primary_key=True)
    state: Mapped[str] = mapped_column(String, nullable=False)
    value: Mapped[dict | list | str | bool | int | None] = mapped_column(
        JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql"))
    value_encrypted: Mapped[str | None] = mapped_column(Text)
    value_hash: Mapped[str | None] = mapped_column(String(64))
    reason: Mapped[str | None] = mapped_column(String)
    source: Mapped[str] = mapped_column(String, nullable=False)
    as_of: Mapped[date] = mapped_column(Date, nullable=False)
    import_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("imports.id"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                               default=lambda: datetime.now(timezone.utc))


class FolioFactHistory(Base):
    __tablename__ = "folio_fact_history"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    folio_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("folios.id"), nullable=False)
    fact: Mapped[str] = mapped_column(String, nullable=False)
    state: Mapped[str] = mapped_column(String, nullable=False)
    value: Mapped[dict | list | str | bool | int | None] = mapped_column(
        JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql"))
    value_encrypted: Mapped[str | None] = mapped_column(Text)
    value_hash: Mapped[str | None] = mapped_column(String(64))
    reason: Mapped[str | None] = mapped_column(String)
    source: Mapped[str] = mapped_column(String, nullable=False)
    as_of: Mapped[date] = mapped_column(Date, nullable=False)
    import_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("imports.id"))
    superseded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                                  default=lambda: datetime.now(timezone.utc))
