from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SourceCheck(Base):
    __tablename__ = "source_checks"
    __table_args__ = (UniqueConstraint("source_name", name="uq_source_checks_source_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_name: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(16), nullable=False, default="ok")
    reason: Mapped[str | None] = mapped_column(String)
    last_status: Mapped[int | None] = mapped_column(Integer)
    last_host: Mapped[str | None] = mapped_column(String)
    last_kind: Mapped[str | None] = mapped_column(String)
    failures_in_a_row: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_ok_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_emailed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reminder_sent_on: Mapped[date | None] = mapped_column(Date)
    registry_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
