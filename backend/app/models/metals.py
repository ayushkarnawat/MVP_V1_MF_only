"""Shared reference inputs and derived gold rates; no user data."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, UniqueConstraint, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MetalRate(Base):
    __tablename__ = 'metal_rates'
    __table_args__ = (
        CheckConstraint("metal IN ('gold','silver')", name='ck_metal_rates_metal'),
        CheckConstraint("purity_code IN ('24k','22k','18k','14k')", name='ck_metal_rates_purity'),
        CheckConstraint("method IN ('etf_nav_derived','ibja','admin_manual')", name='ck_metal_rates_method'),
    )
    rate_date: Mapped[date] = mapped_column(Date, primary_key=True)
    metal: Mapped[str] = mapped_column(String, primary_key=True)
    purity_code: Mapped[str] = mapped_column(String, primary_key=True)
    method: Mapped[str] = mapped_column(String, primary_key=True)
    price_per_g: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    inputs_count: Mapped[int] = mapped_column(Integer)
    spread_pct: Mapped[Decimal] = mapped_column(Numeric(12, 6))
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class MetalRateAnchor(Base):
    __tablename__ = 'metal_rate_anchors'
    __table_args__ = (
        CheckConstraint("metal IN ('gold','silver')", name='ck_metal_anchors_metal'),
        CheckConstraint("kind IN ('sgb_issue','sgb_premature_redemption','sgb_final_redemption','rbi_statistics','ibja_licensed')", name='ck_metal_anchors_kind'),
    )
    anchor_date: Mapped[date] = mapped_column(Date, primary_key=True)
    window_start: Mapped[date] = mapped_column(Date, primary_key=True)
    window_end: Mapped[date] = mapped_column(Date, primary_key=True)
    metal: Mapped[str] = mapped_column(String, primary_key=True)
    price_per_g_999: Mapped[Decimal] = mapped_column(Numeric(12, 4), primary_key=True)
    kind: Mapped[str] = mapped_column(String, primary_key=True)
    window_partial: Mapped[bool] = mapped_column(Boolean, default=False)
    sgb_series_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    source_url: Mapped[str] = mapped_column(String)


class GoldEtfBacking(Base):
    __tablename__ = 'gold_etf_backing'
    __table_args__ = (CheckConstraint("kind IN ('rbi_anchor','disclosure_check')", name='ck_gold_backing_kind'),)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('schemes.id'), primary_key=True)
    as_of_date: Mapped[date] = mapped_column(Date, primary_key=True)
    kind: Mapped[str] = mapped_column(String, primary_key=True)
    grams_held: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    fineness: Mapped[Decimal | None] = mapped_column(Numeric(8, 4))
    gold_value: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    nav_on_date: Mapped[Decimal | None] = mapped_column(Numeric(14, 4))
    ratio: Mapped[Decimal] = mapped_column(Numeric(20, 8))
    disclosure_batch_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('disclosure_batches.id', ondelete='SET NULL'))


class MetalRateCalibration(Base):
    __tablename__ = 'metal_rate_calibrations'
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    as_of: Mapped[date] = mapped_column(Date, index=True)
    drift: Mapped[Decimal] = mapped_column(Numeric(20, 12))
    fit_inputs: Mapped[dict] = mapped_column(JSON().with_variant(JSONB(), 'postgresql'))


class SgbSeries(Base):
    __tablename__ = "sgb_series"
    __table_args__ = (
        CheckConstraint("issue_price > 0 AND (online_price IS NULL OR online_price > 0)", name="ck_sgb_series_prices"),
        CheckConstraint("rate_pct > 0", name="ck_sgb_series_rate"),
        CheckConstraint("subscription_from <= subscription_to AND subscription_to < issue_date", name="ck_sgb_series_subscription"),
        CheckConstraint("issue_date < first_premature_date AND first_premature_date < maturity_date", name="ck_sgb_series_dates"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String)
    tranche_code: Mapped[str] = mapped_column(String, unique=True)
    isin: Mapped[str] = mapped_column(String(12), unique=True)
    subscription_from: Mapped[date] = mapped_column(Date)
    subscription_to: Mapped[date] = mapped_column(Date)
    issue_date: Mapped[date] = mapped_column(Date)
    issue_date_derived: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    issue_price: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    online_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    rate_pct: Mapped[Decimal] = mapped_column(Numeric(9, 6))
    maturity_date: Mapped[date] = mapped_column(Date)
    first_premature_date: Mapped[date] = mapped_column(Date)
    interest_dates: Mapped[list[str]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    source_url: Mapped[str] = mapped_column(String)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class SchemeCorporateAction(Base):
    __tablename__ = "scheme_corporate_actions"
    __table_args__ = (
        CheckConstraint("kind = 'split'", name="ck_scheme_actions_kind"),
        CheckConstraint("ratio_num > 0 AND ratio_den > 0 AND ratio_num <> ratio_den", name="ck_scheme_actions_ratio"),
        UniqueConstraint("scheme_id", "action_date", "kind", name="uq_scheme_actions_date_kind"),
        CheckConstraint("(confirmed_by IS NULL) = (confirmed_at IS NULL)", name="ck_scheme_actions_confirmation"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("schemes.id"), nullable=False)
    action_date: Mapped[date] = mapped_column(Date, nullable=False)
    kind: Mapped[str] = mapped_column(String, nullable=False, default="split", server_default="split")
    ratio_num: Mapped[int] = mapped_column(Integer, nullable=False)
    ratio_den: Mapped[int] = mapped_column(Integer, nullable=False)
    detected_by: Mapped[str] = mapped_column(String, nullable=False)
    confirmed_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("admin_users.id"), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
