"""Add human-confirmed gold scheme split proposals."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "XXXX_gre_gold_splits"
down_revision = "0094"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scheme_corporate_actions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("scheme_id", sa.Uuid(), nullable=False),
        sa.Column("action_date", sa.Date(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False, server_default="split"),
        sa.Column("ratio_num", sa.Integer(), nullable=False),
        sa.Column("ratio_den", sa.Integer(), nullable=False),
        sa.Column("detected_by", sa.String(), nullable=False),
        sa.Column("confirmed_by", sa.Uuid(), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["scheme_id"], ["schemes.id"]),
        sa.ForeignKeyConstraint(["confirmed_by"], ["admin_users.id"]),
        sa.CheckConstraint("kind = 'split'", name="ck_scheme_actions_kind"),
        sa.CheckConstraint("ratio_num > 0 AND ratio_den > 0 AND ratio_num <> ratio_den", name="ck_scheme_actions_ratio"),
        sa.CheckConstraint("(confirmed_by IS NULL) = (confirmed_at IS NULL)", name="ck_scheme_actions_confirmation"),
        sa.UniqueConstraint("scheme_id", "action_date", "kind", name="uq_scheme_actions_date_kind"),
    )


def downgrade():
    op.drop_table("scheme_corporate_actions")
