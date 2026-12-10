from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Date, Numeric, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PinDirectory(Base):
    __tablename__ = "pin_directory"

    pin: Mapped[str] = mapped_column(String(6), primary_key=True)
    office_name: Mapped[str] = mapped_column(String, primary_key=True)
    office_type: Mapped[str] = mapped_column(String, nullable=False)
    district: Mapped[str] = mapped_column(String, nullable=False)
    state_code: Mapped[str] = mapped_column(String(2), nullable=False)
    lat: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    lng: Mapped[Decimal | None] = mapped_column(Numeric(10, 7))
    lgd_district_code: Mapped[str | None] = mapped_column(String)
    lgd_subdistrict_code: Mapped[str | None] = mapped_column(String)
    index_geo_code: Mapped[str | None] = mapped_column(String)


class StampDutyRule(Base):
    __tablename__ = "stamp_duty_rules"
    __table_args__ = (
        UniqueConstraint("state_code", "property_kind", "area_kind", "buyer_kind", "effective_from", name="uq_stamp_duty_rule_key"),
        CheckConstraint("property_kind IN ('residential', 'commercial', 'land')", name="ck_stamp_duty_property_kind"),
        CheckConstraint("area_kind IN ('urban', 'rural', 'metro_cess')", name="ck_stamp_duty_area_kind"),
        CheckConstraint("buyer_kind IN ('male', 'female', 'joint')", name="ck_stamp_duty_buyer_kind"),
        CheckConstraint("duty_pct >= 0 AND cess_pct >= 0 AND registration_pct >= 0 AND (registration_cap IS NULL OR registration_cap >= 0)", name="ck_stamp_duty_nonnegative"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    state_code: Mapped[str] = mapped_column(String(2), nullable=False)
    property_kind: Mapped[str] = mapped_column(String, nullable=False)
    area_kind: Mapped[str] = mapped_column(String, nullable=False)
    buyer_kind: Mapped[str] = mapped_column(String, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    duty_pct: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    cess_pct: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    registration_pct: Mapped[Decimal] = mapped_column(Numeric(9, 6), nullable=False)
    registration_cap: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    source_notification_url: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
