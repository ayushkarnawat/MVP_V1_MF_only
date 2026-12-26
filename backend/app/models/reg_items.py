from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RegItem(Base):
    __tablename__ = 'reg_items'
    __table_args__ = (
        CheckConstraint("status IN ('new','not_relevant','noted','action','done')", name='ck_reg_items_status'),
        Index('ix_reg_items_address', 'address', unique=True),
        Index('ix_reg_items_status_published', 'status', 'published'),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(80))
    address: Mapped[str] = mapped_column(String(1000))
    title: Mapped[str] = mapped_column(Text)
    published: Mapped[date | None] = mapped_column(Date)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    baseline: Mapped[bool] = mapped_column(Boolean, default=False)
    emailed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    words: Mapped[list[str]] = mapped_column(JSON, default=list)
    areas: Mapped[list[str]] = mapped_column(JSON, default=list)
    dates_found: Mapped[list[dict]] = mapped_column(JSON, default=list)
    pdf_url: Mapped[str | None] = mapped_column(String(1000))
    pages: Mapped[int | None] = mapped_column(Integer)
    document_text: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default='new')
    deadline: Mapped[date | None] = mapped_column(Date)
    decided_by: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey('admin_users.id'))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    note: Mapped[str | None] = mapped_column(Text)
