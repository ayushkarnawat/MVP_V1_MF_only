"""Monthly reference valuations; writers normalise months to their first day."""
from alembic import op
import sqlalchemy as sa

# Numbered 0081 at merge (8 Dec 2026).
revision = "0081"
down_revision = "0080"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stock_valuation_monthly",
        sa.Column("isin", sa.String(12), primary_key=True),
        sa.Column("month", sa.Date(), primary_key=True),
        sa.Column("pe", sa.Numeric(18, 6), nullable=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("pe IS NULL OR pe > 0", name="ck_stock_valuation_monthly_pe"),
    )
    op.create_table(
        "fund_pe_monthly",
        sa.Column("scheme_id", sa.Uuid(), sa.ForeignKey("schemes.id"), primary_key=True),
        sa.Column("month", sa.Date(), primary_key=True),
        sa.Column("pe", sa.Numeric(18, 6), nullable=True),
        sa.Column("coverage_pct", sa.Numeric(10, 6), nullable=False),
        sa.Column("basis", sa.Text(), nullable=False, server_default="computed"),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("pe IS NULL OR pe > 0", name="ck_fund_pe_monthly_pe"),
        sa.CheckConstraint("coverage_pct >= 0 AND coverage_pct <= 100", name="ck_fund_pe_monthly_coverage"),
        sa.CheckConstraint("basis = 'computed'", name="ck_fund_pe_monthly_basis"),
    )
    op.create_table(
        "index_pe_monthly",
        sa.Column("index_key", sa.Text(), primary_key=True),
        sa.Column("month", sa.Date(), primary_key=True),
        sa.Column("pe", sa.Numeric(18, 6), nullable=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("pe IS NULL OR pe > 0", name="ck_index_pe_monthly_pe"),
    )
    for table in ("stock_valuation_monthly", "fund_pe_monthly", "index_pe_monthly"):
        op.create_index(f"ix_{table}_month", table, ["month"])


def downgrade() -> None:
    for table in ("index_pe_monthly", "fund_pe_monthly", "stock_valuation_monthly"):
        op.drop_index(f"ix_{table}_month", table_name=table)
    for table in ("index_pe_monthly", "fund_pe_monthly", "stock_valuation_monthly"):
        op.drop_table(table)
