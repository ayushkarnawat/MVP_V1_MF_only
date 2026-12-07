"""Scheme facts extracted from retained reference documents."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "x0_scheme_facts"
down_revision = "0071"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scheme_facts",
        sa.Column("scheme_id", sa.Uuid(), sa.ForeignKey("schemes.id"), primary_key=True),
        sa.Column("launch_date", sa.Date(), nullable=True),
        sa.Column("objective", sa.Text(), nullable=True),
        sa.Column("min_lumpsum", sa.Numeric(18, 2), nullable=True),
        sa.Column("min_sip", sa.Numeric(18, 2), nullable=True),
        sa.Column("lock_in_months", sa.Integer(), nullable=True),
        sa.Column("exit_load", sa.JSON(), nullable=True),
        sa.Column("redemption_days", sa.Integer(), nullable=True),
        sa.Column("riskometer", sa.Text(), nullable=True),
        sa.Column("benchmark_name", sa.Text(), nullable=True),
        sa.Column("manager_quals", sa.JSON(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("as_of", sa.Date(), nullable=True),
        sa.Column("extraction_status", sa.Text(), nullable=False, server_default="no_source"),
    )


def downgrade():
    op.drop_table("scheme_facts")
