"""Per-source member coverage and the latest folio sightings."""

import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MemberCoverage(Base):
    __tablename__ = "member_coverage"

    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("household_members.id"), primary_key=True)
    source: Mapped[str] = mapped_column(String, primary_key=True)
    first_date: Mapped[date | None] = mapped_column(Date)
    covered_to: Mapped[date | None] = mapped_column(Date)
    last_import_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("imports.id"))
    folios_seen: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                               default=lambda: datetime.now(timezone.utc))


class FolioSighting(Base):
    __tablename__ = "folio_sightings"

    folio_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("folios.id"), primary_key=True)
    source: Mapped[str] = mapped_column(String, primary_key=True)
    as_of: Mapped[date] = mapped_column(Date, nullable=False)
    import_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("imports.id"), nullable=False)
