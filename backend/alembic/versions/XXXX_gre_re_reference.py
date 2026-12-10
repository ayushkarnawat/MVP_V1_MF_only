"""Gold and real estate reference tables and provisional Maharashtra duty seed."""
import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "XXXX_gre_re_reference"
down_revision = "0084"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pin_directory",
        sa.Column("pin", sa.String(6), primary_key=True),
        sa.Column("office_name", sa.String(), primary_key=True),
        sa.Column("office_type", sa.String(), nullable=False),
        sa.Column("district", sa.String(), nullable=False),
        sa.Column("state_code", sa.String(2), nullable=False),
        sa.Column("lat", sa.Numeric(10, 7)),
        sa.Column("lng", sa.Numeric(10, 7)),
        sa.Column("lgd_district_code", sa.String()),
        sa.Column("lgd_subdistrict_code", sa.String()),
        sa.Column("index_geo_code", sa.String()),
    )
    rules = op.create_table(
        "stamp_duty_rules",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("state_code", sa.String(2), nullable=False),
        sa.Column("property_kind", sa.String(), nullable=False),
        sa.Column("area_kind", sa.String(), nullable=False),
        sa.Column("buyer_kind", sa.String(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("duty_pct", sa.Numeric(9, 6), nullable=False),
        sa.Column("cess_pct", sa.Numeric(9, 6), nullable=False),
        sa.Column("registration_pct", sa.Numeric(9, 6), nullable=False),
        sa.Column("registration_cap", sa.Numeric(20, 4)),
        sa.Column("source_notification_url", sa.Text()),
        sa.Column("note", sa.Text(), nullable=False),
        sa.UniqueConstraint("state_code", "property_kind", "area_kind", "buyer_kind", "effective_from", name="uq_stamp_duty_rule_key"),
        sa.CheckConstraint("property_kind IN ('residential', 'commercial', 'land')", name="ck_stamp_duty_property_kind"),
        sa.CheckConstraint("area_kind IN ('urban', 'rural', 'metro_cess')", name="ck_stamp_duty_area_kind"),
        sa.CheckConstraint("buyer_kind IN ('male', 'female', 'joint')", name="ck_stamp_duty_buyer_kind"),
        sa.CheckConstraint("duty_pct >= 0 AND cess_pct >= 0 AND registration_pct >= 0 AND (registration_cap IS NULL OR registration_cap >= 0)", name="ck_stamp_duty_nonnegative"),
    )
    seed_path = Path(__file__).resolve().parents[2] / "data" / "stamp_duty_rules.json"
    records = []
    for row in json.loads(seed_path.read_text(encoding="utf-8")):
        record = {column.name: row[column.name] for column in rules.columns if column.name != "id"}
        record["id"] = uuid4()
        record["effective_from"] = date.fromisoformat(record["effective_from"])
        for key in ("duty_pct", "cess_pct", "registration_pct", "registration_cap"):
            record[key] = Decimal(record[key]) if record[key] is not None else None
        records.append(record)
    op.bulk_insert(rules, records)


def downgrade() -> None:
    op.drop_table("stamp_duty_rules")
    op.drop_table("pin_directory")
