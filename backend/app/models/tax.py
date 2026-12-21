"""Dated tax reference rules and per-member tax inputs. No PAN."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Integer, JSON, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TaxRuleStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    ACTIVE = "active"
    RETIRED = "retired"


class TaxRuleRow(Base):
    __tablename__ = "tax_rules"
    __table_args__ = (
        CheckConstraint("tax_class IN ('equity_oriented','specified','other_debt','hybrid','fof','gold','international','other','income')", name="ck_tax_rules_class"),
        CheckConstraint("effective_to IS NULL OR effective_to >= effective_from", name="ck_tax_rules_dates"),
        CheckConstraint("bought_before IS NULL OR bought_from IS NULL OR bought_before > bought_from", name="ck_tax_rules_purchase_dates"),
    )
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    tax_class: Mapped[str] = mapped_column(String(32), nullable=False)
    tax_year: Mapped[str] = mapped_column(String(9), nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    version_label: Mapped[str] = mapped_column(String(32), nullable=False)
    effective_from: Mapped[date] = mapped_column(nullable=False)
    effective_to: Mapped[date | None]
    bought_from: Mapped[date | None]
    bought_before: Mapped[date | None]
    long_term_after_months: Mapped[int | None]
    stcg_rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    ltcg_rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    exemption_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    grandfather_date: Mapped[date | None]
    surcharge_cap: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    cess: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    stt_rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    stamp_duty_rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    elss_lock_in_years: Mapped[int | None]
    stcg_section: Mapped[str | None] = mapped_column(String(32))
    ltcg_section: Mapped[str | None] = mapped_column(String(32))
    surcharge_bands: Mapped[dict | None] = mapped_column(JSON)
    slab_choices: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[TaxRuleStatus] = mapped_column(Enum(TaxRuleStatus, native_enum=False, create_constraint=True, name="ck_tax_rules_status", values_callable=lambda cls: [x.value for x in cls]), nullable=False)
    drafted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id"))
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id"))
    approved_on: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approval_note: Mapped[str | None] = mapped_column(String)
    send_back_note: Mapped[str | None] = mapped_column(String)
    activated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id"))
    activated_on: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class MemberTaxProfile(Base):
    __tablename__ = "member_tax_profiles"
    __table_args__ = (
        CheckConstraint("regime IN ('new','old')", name="ck_tax_profiles_regime"),
        CheckConstraint("income_band IN ('up_to_50l','50l_1cr','1cr_2cr','2cr_5cr','above_5cr')", name="ck_tax_profiles_band"),
        CheckConstraint("residency IN ('resident','nri')", name="ck_tax_profiles_residency"),
    )
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("household_members.id", ondelete="CASCADE"), primary_key=True)
    regime: Mapped[str | None] = mapped_column(String(3))
    slab_rate: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    income_band: Mapped[str | None] = mapped_column(String(16))
    residency: Mapped[str | None] = mapped_column(String(8))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
