"""Debt peer thresholds and fund classification history.

Revision ID: 0071
Revises: 0070
"""
from alembic import op
import sqlalchemy as sa

revision = "0071"
down_revision = "0070"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "debt_peer_stats",
        sa.Column("debt_type", sa.Text(), primary_key=True),
        sa.Column("plan_type", sa.Text(), primary_key=True),
        sa.Column("metric", sa.Text(), primary_key=True),
        sa.Column("p33", sa.Numeric(14, 6), nullable=False),
        sa.Column("p67", sa.Numeric(14, 6), nullable=False),
        sa.Column("funds", sa.Integer(), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
    )
    op.create_table(
        "fund_class_log",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("scheme_id", sa.Uuid(), sa.ForeignKey("schemes.id"), nullable=False),
        sa.Column("asset_class", sa.Text(), nullable=False),
        sa.Column("debt_type", sa.Text(), nullable=True),
        sa.Column("tax_class", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("seen_on", sa.Date(), nullable=False),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_fund_class_log_scheme_id_seen_on", "fund_class_log", ["scheme_id", "seen_on"])


def downgrade():
    op.drop_index("ix_fund_class_log_scheme_id_seen_on", table_name="fund_class_log")
    op.drop_table("fund_class_log")
    op.drop_table("debt_peer_stats")
