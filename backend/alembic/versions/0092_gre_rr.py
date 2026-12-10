"""Ready Reckoner reference rates and nullable property linkage."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0092"
down_revision = "0091"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rr_rates",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("state_code", sa.String(2), nullable=False),
        sa.Column("fy", sa.String(9), nullable=False),
        sa.Column("district", sa.String(), nullable=False),
        sa.Column("zone_code", sa.String(), nullable=False),
        sa.Column("zone_label", sa.String(), nullable=False),
        sa.Column("property_kind", sa.String(), nullable=False),
        sa.Column("rate", sa.Numeric(20, 4), nullable=False),
        sa.Column("unit", sa.String(), nullable=False),
        sa.Column("area_basis", sa.String(), nullable=False),
        sa.Column("adjustments_json", sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_note", sa.Text(), nullable=False),
        sa.UniqueConstraint("state_code", "fy", "district", "zone_code", "property_kind", name="uq_rr_rate_key"),
        sa.CheckConstraint("property_kind IN ('residential', 'commercial', 'land')", name="ck_rr_property_kind"),
        sa.CheckConstraint("unit IN ('sqft', 'sqm', 'sqyd', 'acre', 'guntha')", name="ck_rr_unit"),
        sa.CheckConstraint("area_basis IN ('carpet', 'built_up', 'super_built_up', 'plot')", name="ck_rr_area_basis"),
        sa.CheckConstraint("rate > 0", name="ck_rr_positive_rate"),
    )
    with op.batch_alter_table("property_details") as batch:
        batch.create_foreign_key("fk_property_rr_zone_ref", "rr_rates", ["rr_zone_ref"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    with op.batch_alter_table("property_details") as batch:
        batch.drop_constraint("fk_property_rr_zone_ref", type_="foreignkey")
    op.drop_table("rr_rates")
