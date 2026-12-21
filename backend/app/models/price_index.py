from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, Numeric, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PriceIndexSeries(Base):
    __tablename__ = "price_index_series"
    __table_args__ = (
        CheckConstraint("geo_level IN ('city', 'all_india')", name="ck_price_index_geo_level"),
        CheckConstraint("value > 0", name="ck_price_index_positive_value"),
    )

    index_code: Mapped[str] = mapped_column(String(40), primary_key=True)
    geo_code: Mapped[str] = mapped_column(String(40), primary_key=True)
    period_end: Mapped[date] = mapped_column(Date, primary_key=True)
    vintage: Mapped[date] = mapped_column(Date, primary_key=True)
    geo_name: Mapped[str] = mapped_column(String(100), nullable=False)
    geo_level: Mapped[str] = mapped_column(String(20), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    base_period: Mapped[str] = mapped_column(String(20), nullable=False)
    is_provisional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    raw_payload: Mapped[dict[str, Any]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"), nullable=False)
    loaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
