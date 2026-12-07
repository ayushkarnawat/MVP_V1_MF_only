"""Archive holdings independently of retained disclosure batches."""
from alembic import op
import sqlalchemy as sa

revision = "0073"
down_revision = "0072"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "scheme_holdings_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scheme_id", sa.Uuid(), sa.ForeignKey("schemes.id"), nullable=False),
        sa.Column("month", sa.Date(), nullable=False),
        sa.Column("isin", sa.String(), nullable=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("sector", sa.String(), nullable=True),
        sa.Column("weight_pct", sa.Numeric(6, 3), nullable=False),
        sa.Column("shares", sa.Numeric(20, 4), nullable=True),
        sa.Column("market_value", sa.Numeric(20, 2), nullable=False),
        sa.Column("rating_raw", sa.Text(), nullable=True),
        sa.Column("rating_bucket", sa.Text(), nullable=True),
        sa.Column("ytm", sa.Numeric(8, 4), nullable=True),
        sa.Column("maturity_date", sa.Date(), nullable=True),
        sa.Column("instrument_kind", sa.Text(), nullable=True),
        sa.Column("run_id", sa.Uuid(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scheme_id", "month", "isin", "name", name="uq_scheme_holdings_history_row"),
    )
    op.create_index("ix_scheme_holdings_history_scheme_month", "scheme_holdings_history", ["scheme_id", "month"])
    op.create_index("ix_scheme_holdings_history_run_id", "scheme_holdings_history", ["run_id"],
                    postgresql_where=sa.text("run_id IS NOT NULL"), sqlite_where=sa.text("run_id IS NOT NULL"))


def downgrade() -> None:
    op.drop_index("ix_scheme_holdings_history_run_id", table_name="scheme_holdings_history")
    op.drop_index("ix_scheme_holdings_history_scheme_month", table_name="scheme_holdings_history")
    op.drop_table("scheme_holdings_history")
