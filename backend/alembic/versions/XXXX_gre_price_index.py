"""Append-only property price-index reference data."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# NUMBERED AT MERGE
revision = "XXXX_gre_price_index"
down_revision = "0084"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "price_index_series",
        sa.Column("index_code", sa.String(40), nullable=False),
        sa.Column("geo_code", sa.String(40), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("vintage", sa.Date(), nullable=False),
        sa.Column("geo_name", sa.String(100), nullable=False),
        sa.Column("geo_level", sa.String(20), nullable=False),
        sa.Column("value", sa.Numeric(24, 10), nullable=False),
        sa.Column("base_period", sa.String(20), nullable=False),
        sa.Column("is_provisional", sa.Boolean(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("raw_payload", sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False),
        sa.Column("loaded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("index_code", "geo_code", "period_end", "vintage"),
        sa.CheckConstraint("geo_level IN ('city', 'all_india')", name="ck_price_index_geo_level"),
        sa.CheckConstraint("value > 0", name="ck_price_index_positive_value"),
    )


def downgrade() -> None:
    op.drop_table("price_index_series")
