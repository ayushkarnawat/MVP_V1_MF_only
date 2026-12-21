from datetime import datetime, timezone

from sqlalchemy import BigInteger, DateTime, Index, Integer, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DegradedPart(Base):
    """One part of the app that is quietly failing: it was skipped or caught, so the page still works.

    Never holds a person's data: only the feature, the kind of error, a scope key such as a fund id, and a short
    technical detail (21 Dec 2026 QA: the PDF export and Explore overview failed for weeks without anyone knowing)."""

    __tablename__ = "degraded_parts"
    __table_args__ = (UniqueConstraint("feature", "kind", "scope_key", name="uq_degraded_parts_feature_kind_scope"),
                      Index("ix_degraded_parts_last_seen", "last_seen"))

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    feature: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    scope_key: Mapped[str] = mapped_column(Text, default="", server_default="")
    count: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                                                 server_default=func.now())
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                                                server_default=func.now())
    last_detail: Mapped[str] = mapped_column(Text, default="", server_default="")
    last_emailed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    count_at_email: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
