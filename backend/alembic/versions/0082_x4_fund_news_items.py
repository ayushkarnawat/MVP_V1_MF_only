"""Retain fund-matched news separately from the Home feed."""
from alembic import op
import sqlalchemy as sa

# Numbered 0082 at merge (8 Dec 2026).
revision = "0082"
down_revision = "0081"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("fund_news_items",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("family_key", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("matched_by", sa.Text(), nullable=False),
        sa.UniqueConstraint("family_key", "url", name="uq_fund_news_items_family_url"),
        sa.CheckConstraint("matched_by IN ('fund_name', 'house_and_manager')", name="ck_fund_news_items_matched_by"),
    )
    op.create_index("ix_fund_news_items_family_published", "fund_news_items", ["family_key", "published_at"])


def downgrade() -> None:
    op.drop_table("fund_news_items")
