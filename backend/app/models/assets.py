"""Shared gold and property spine. Valuation and balance histories are append-only."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, Numeric, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint("\"asset_class\" IN ('gold', 'real_estate')", name="ck_assets_asset_class"),
        CheckConstraint("\"status\" IN ('active', 'past')", name="ck_assets_status"),
        CheckConstraint("\"acquired_on_precision\" IN ('day', 'month', 'year')", name="ck_assets_acquired_on_precision"),
        CheckConstraint("\"cost_basis_kind\" IN ('purchase', 'estimated_from_rate', 'gift_or_inheritance', 'unknown')", name="ck_assets_cost_basis_kind"),
        CheckConstraint("\"entry_precision\" IN ('exact', 'rough')", name="ck_assets_entry_precision"),
        CheckConstraint("\"source\" IN ('manual', 'import', 'mf_link', 'quick_capture')", name="ck_assets_source"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    asset_class: Mapped[str] = mapped_column(String, nullable=False)
    subtype: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    acquired_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    acquired_on_precision: Mapped[str] = mapped_column(String, nullable=False)
    cost_basis_kind: Mapped[str] = mapped_column(String, nullable=False)
    entry_precision: Mapped[str] = mapped_column(String, nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), server_default=text("CURRENT_TIMESTAMP"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), server_default=text("CURRENT_TIMESTAMP"), onupdate=lambda: datetime.now(timezone.utc))


class AssetOwner(Base):
    __tablename__ = "asset_owners"
    __table_args__ = (
        UniqueConstraint("asset_id", "household_member_id", name="uq_asset_owners_member"),
        CheckConstraint("share_pct > 0 AND share_pct <= 100", name="ck_asset_owners_share"),
        CheckConstraint("household_member_id IS NOT NULL OR (external_label IS NOT NULL AND length(trim(external_label)) > 0)", name="ck_asset_owners_identity"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), nullable=False, index=True)
    household_member_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("household_members.id", ondelete="RESTRICT"), nullable=True, index=True)
    external_label: Mapped[str | None] = mapped_column(String, nullable=True)
    share_pct: Mapped[Decimal] = mapped_column(Numeric(7, 4), nullable=False)


class AssetCashFlow(Base):
    __tablename__ = "asset_cash_flows"
    __table_args__ = (
        CheckConstraint("\"kind\" IN ('purchase', 'sale', 'income', 'capital_cost', 'charge', 'redemption', 'exchange_out', 'exchange_in')", name="ck_asset_cash_flows_kind"),
        CheckConstraint("\"source\" IN ('manual', 'import', 'schedule', 'rbi_notice', 'rent_ledger', 'estimate')", name="ck_asset_cash_flows_source"),
        Index("ix_asset_cash_flows_asset_date", "asset_id", "flow_date"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), nullable=False)
    flow_date: Mapped[date] = mapped_column(Date, nullable=False)
    kind: Mapped[str] = mapped_column(String, nullable=False)
    item_label: Mapped[str | None] = mapped_column(String, nullable=True)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    charges: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    source: Mapped[str] = mapped_column(String, nullable=False)
    is_estimate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    note: Mapped[str | None] = mapped_column(String, nullable=True)


class AssetValuation(Base):
    __tablename__ = "asset_valuations"
    __table_args__ = (
        CheckConstraint("\"source\" IN ('purchase', 'self', 'broker', 'valuation_report', 'ready_reckoner', 'index_estimate_accepted', 'rate_per_sqft', 'jeweller_quote', 'manual_override')", name="ck_asset_valuations_source"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), nullable=False, index=True)
    as_of: Mapped[date] = mapped_column(Date, nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)
    note: Mapped[str | None] = mapped_column(String, nullable=True)
    entered_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), server_default=text("CURRENT_TIMESTAMP"))


class AssetLiability(Base):
    __tablename__ = "asset_liabilities"
    __table_args__ = (
        CheckConstraint("\"kind\" IN ('home_loan', 'top_up', 'lap', 'gold_loan')", name="ck_asset_liabilities_kind"),
        CheckConstraint("borrower_share_pct >= 0 AND borrower_share_pct <= 100", name="ck_asset_liabilities_borrower_share"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), nullable=False, index=True)
    borrower_share_pct: Mapped[Decimal | None] = mapped_column(Numeric(7, 4), nullable=True)
    lender: Mapped[str | None] = mapped_column(String, nullable=True)
    original_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    rate_pct: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    tenure_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    emi: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    kind: Mapped[str] = mapped_column(String, nullable=False)
    closed_on: Mapped[date | None] = mapped_column(Date, nullable=True)


class LiabilityBalance(Base):
    __tablename__ = "liability_balances"
    __table_args__ = (
        CheckConstraint("\"source\" IN ('manual', 'estimate', 'certificate', 'bank_feed')", name="ck_liability_balances_source"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    liability_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("asset_liabilities.id"), nullable=False, index=True)
    as_on: Mapped[date] = mapped_column(Date, nullable=False)
    outstanding: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    source: Mapped[str] = mapped_column(String, nullable=False)


class GoldDetail(Base):
    __tablename__ = "gold_details"
    __table_args__ = (
        CheckConstraint("\"held_in\" IN ('demat', 'rbi_retail_direct', 'bank', 'mf_folio', 'locker_home', 'bank_locker')", name="ck_gold_details_held_in"),
        CheckConstraint("\"form\" IN ('jewellery', 'coin', 'bar', 'mixed')", name="ck_gold_details_form"),
        CheckConstraint("\"purity_code\" IN ('24k', '22k', '18k', '14k')", name="ck_gold_details_purity_code"),
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), primary_key=True)
    gold_type: Mapped[str] = mapped_column(String, nullable=False)
    scheme_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("schemes.id"), nullable=True)
    isin: Mapped[str | None] = mapped_column(String, nullable=True)
    sgb_series_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("sgb_series.id", ondelete="RESTRICT"), nullable=True)
    held_in: Mapped[str | None] = mapped_column(String, nullable=True)
    form: Mapped[str | None] = mapped_column(String, nullable=True)
    purity_code: Mapped[str | None] = mapped_column(String, nullable=True)
    gross_weight_g: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    fine_weight_g: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    making_charges: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    huid: Mapped[str | None] = mapped_column(String, nullable=True)
    item_preset: Mapped[str | None] = mapped_column(String, nullable=True)
    bought_online_discount: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    pledged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    joint_note: Mapped[str | None] = mapped_column(String, nullable=True)


class PropertyDetail(Base):
    __tablename__ = "property_details"
    __table_args__ = (
        CheckConstraint("\"area_basis\" IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_property_details_area_basis"),
        CheckConstraint("\"tenure\" IN ('freehold', 'leasehold')", name="ck_property_details_tenure"),
        CheckConstraint("\"value_mode\" IN ('follow_index', 'fixed')", name="ck_property_details_value_mode"),
    )
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), primary_key=True)
    group: Mapped[str | None] = mapped_column(String, nullable=True)
    type: Mapped[str | None] = mapped_column(String, nullable=True)
    occupancy: Mapped[str | None] = mapped_column(String, nullable=True)
    pin: Mapped[str | None] = mapped_column(String, nullable=True)
    locality: Mapped[str | None] = mapped_column(String, nullable=True)
    city: Mapped[str | None] = mapped_column(String, nullable=True)
    district: Mapped[str | None] = mapped_column(String, nullable=True)
    state_code: Mapped[str | None] = mapped_column(String, nullable=True)
    area_sqft: Mapped[Decimal | None] = mapped_column(Numeric(18, 4), nullable=True)
    area_basis: Mapped[str | None] = mapped_column(String, nullable=True)
    display_unit: Mapped[str | None] = mapped_column(String, nullable=True)
    possession_status: Mapped[str | None] = mapped_column(String, nullable=True)
    tenure: Mapped[str | None] = mapped_column(String, nullable=True)
    rr_zone_ref: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("rr_rates.id", name="fk_property_rr_zone_ref", ondelete="SET NULL"), nullable=True)
    value_mode: Mapped[str | None] = mapped_column(String, nullable=True)


class PropertyRecurringItem(Base):
    __tablename__ = "property_recurring_items"
    __table_args__ = (
        CheckConstraint("\"kind\" IN ('rent', 'maintenance', 'property_tax', 'insurance', 'repairs')", name="ck_property_recurring_items_kind"),
        CheckConstraint("\"frequency\" IN ('monthly', 'annual')", name="ck_property_recurring_items_frequency"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    frequency: Mapped[str] = mapped_column(String, nullable=False)
    from_date: Mapped[date] = mapped_column(Date, nullable=False)
    to_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    deposit: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    escalation_pct: Mapped[Decimal | None] = mapped_column(Numeric(9, 6), nullable=True)
    renewal_months: Mapped[int] = mapped_column(Integer, nullable=False, default=11, server_default="11")
    vacancy_months_per_year: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")


class PropertyReferenceValue(Base):
    __tablename__ = "property_reference_values"
    __table_args__ = (
        CheckConstraint("\"area_basis\" IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_property_reference_values_area_basis"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id"), nullable=False, index=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    unit: Mapped[str] = mapped_column(String, nullable=False)
    area_basis: Mapped[str] = mapped_column(String, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    zone_label: Mapped[str | None] = mapped_column(String, nullable=True)
    source_label: Mapped[str | None] = mapped_column(String, nullable=True)


class AssetReminderState(Base):
    __tablename__ = "asset_reminder_state"
    __table_args__ = (
        CheckConstraint("kind IN ('redemption_asked', 'sgb_early_exit_opt_in', 'snooze')", name="ck_asset_reminder_state_kind"),
        UniqueConstraint("asset_id", "kind", name="uq_asset_reminder_state_asset_kind"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False, index=True)
    asset_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String, nullable=False)
    value_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), server_default=text("CURRENT_TIMESTAMP"))
