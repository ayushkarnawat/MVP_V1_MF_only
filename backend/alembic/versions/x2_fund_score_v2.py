"""Empty monthly Scorer V2 reference table; Explore has no writer."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "x2_fund_score_v2"
down_revision = "0076"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fund_score_v2",
        sa.Column("scheme_id", sa.Uuid(), sa.ForeignKey("schemes.id"), primary_key=True),
        sa.Column("as_of", sa.Date(), primary_key=True),
        sa.Column("amfi_code", sa.String(), nullable=False),
        sa.Column("plan_type", sa.String(), nullable=False),
        sa.Column("sebi_category", sa.String(), nullable=False),
        sa.Column("tier", sa.Text(), nullable=False),
        *(sa.Column(name, sa.Numeric(14, 6), nullable=True) for name in (
            "median", "hit", "capture", "ir", "sortino", "relpe", "ter",
            "p_median", "p_hit", "p_capture", "p_ir", "p_sortino", "s_pe", "p_ter", "score",
        )),
        sa.Column("band", sa.Text(), nullable=True),
        sa.Column("rank", sa.Integer(), nullable=True),
        sa.Column("peer_count", sa.Integer(), nullable=True),
        sa.Column("flags", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("display_only", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("status", sa.Text(), nullable=False, server_default="DRAFT"),
        sa.Column("methodology_version", sa.Text(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.CheckConstraint("status IN ('DRAFT', 'PUBLISHED', 'HELD')", name="ck_fund_score_v2_status"),
        sa.CheckConstraint("tier IN ('FULL', 'PROVISIONAL')", name="ck_fund_score_v2_tier"),
    )


def downgrade() -> None:
    op.drop_table("fund_score_v2")
