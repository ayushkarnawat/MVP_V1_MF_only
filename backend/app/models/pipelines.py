from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import JSON, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Text, Uuid, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PipelineIntake(Base):
    __tablename__ = 'pipeline_intakes'
    __table_args__ = (
        CheckConstraint("kind IN ('holdings','factsheet')", name='ck_pipeline_intakes_kind'),
        CheckConstraint("source IN ('extension','admin_collect','admin_drop')", name='ck_pipeline_intakes_source'),
        CheckConstraint("status IN ('open','checking','ready','needs_look','saved','removed','cancelled')", name='ck_pipeline_intakes_status'),
        Index('ix_pipeline_intakes_kind_period_amc', 'kind', 'period', 'amc_name'),
        Index('uq_pipeline_intakes_active', 'kind', 'period', 'amc_name', unique=True,
              sqlite_where=text("status IN ('open','checking','ready','needs_look')"),
              postgresql_where=text("status IN ('open','checking','ready','needs_look')")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    kind: Mapped[str] = mapped_column(Text)
    amc_name: Mapped[str] = mapped_column(Text)
    period: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, default='open', server_default='open')
    files: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, server_default='[]')
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True))
    execution_id: Mapped[int | None] = mapped_column(Integer)
    created_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey('admin_users.id'))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    saved_by: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey('admin_users.id'))
    saved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_by: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey('admin_users.id'))
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_reason: Mapped[str | None] = mapped_column(Text)


class CollectorDevice(Base):
    __tablename__ = 'collector_devices'

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    admin_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey('admin_users.id'))
    name: Mapped[str] = mapped_column(Text)
    token_hash: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), server_default=func.now())
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
