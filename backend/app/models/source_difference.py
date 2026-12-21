"""Source mismatches held for review or recorded as informational links."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SourceDifference(Base):
    __tablename__ = "source_differences"
    __table_args__ = (Index(
        "uq_source_differences_folio_kind_row_hash", "folio_id", "kind", "row_hash", unique=True,
        sqlite_where=text("row_hash IS NOT NULL"), postgresql_where=text("row_hash IS NOT NULL"),
    ),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("household_members.id"), nullable=False)
    folio_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("folios.id"))
    import_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("imports.id"))
    kind: Mapped[str] = mapped_column(String, nullable=False)
    row_hash: Mapped[str | None] = mapped_column(String(64))
    detail: Mapped[dict] = mapped_column(JSON().with_variant(JSONB(), "postgresql"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                               default=lambda: datetime.now(timezone.utc))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution: Mapped[str | None] = mapped_column(String)
