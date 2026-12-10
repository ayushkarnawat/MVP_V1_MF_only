"""SGB reference master and the gold holding's restricted series reference."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# NUMBERED AT MERGE
revision = "XXXX_gre_sgb"
down_revision = "0084"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sgb_series",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("tranche_code", sa.String(), nullable=False),
        sa.Column("isin", sa.String(12), nullable=False),
        sa.Column("subscription_from", sa.Date(), nullable=False),
        sa.Column("subscription_to", sa.Date(), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=False),
        sa.Column("issue_date_derived", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("issue_price", sa.Numeric(12, 4), nullable=False),
        sa.Column("online_price", sa.Numeric(12, 4)),
        sa.Column("rate_pct", sa.Numeric(9, 6), nullable=False),
        sa.Column("maturity_date", sa.Date(), nullable=False),
        sa.Column("first_premature_date", sa.Date(), nullable=False),
        sa.Column("interest_dates", sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False),
        sa.Column("source_url", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("tranche_code"),
        sa.UniqueConstraint("isin"),
        sa.CheckConstraint("issue_price > 0 AND (online_price IS NULL OR online_price > 0)", name="ck_sgb_series_prices"),
        sa.CheckConstraint("rate_pct > 0", name="ck_sgb_series_rate"),
        sa.CheckConstraint("subscription_from <= subscription_to AND subscription_to < issue_date", name="ck_sgb_series_subscription"),
        sa.CheckConstraint("issue_date < first_premature_date AND first_premature_date < maturity_date", name="ck_sgb_series_dates"),
    )
    with op.batch_alter_table("gold_details") as batch:
        batch.create_foreign_key("fk_gold_details_sgb_series", "sgb_series", ["sgb_series_id"], ["id"], ondelete="RESTRICT")


def downgrade() -> None:
    with op.batch_alter_table("gold_details") as batch:
        batch.drop_constraint("fk_gold_details_sgb_series", type_="foreignkey")
    op.drop_table("sgb_series")
