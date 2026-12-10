# NUMBERED AT MERGE
"""Durable per-asset reminder choices and redemption question state."""
from alembic import op
import sqlalchemy as sa

revision = "XXXX_gre_reminder_state"
down_revision = "0095"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "asset_reminder_state",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("value_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.CheckConstraint("kind IN ('redemption_asked', 'sgb_early_exit_opt_in', 'snooze')", name="ck_asset_reminder_state_kind"),
        sa.UniqueConstraint("asset_id", "kind", name="uq_asset_reminder_state_asset_kind"),
    )
    op.create_index("ix_asset_reminder_state_user_id", "asset_reminder_state", ["user_id"])
    op.create_index("ix_asset_reminder_state_asset_id", "asset_reminder_state", ["asset_id"])


def downgrade():
    op.drop_index("ix_asset_reminder_state_asset_id", table_name="asset_reminder_state")
    op.drop_index("ix_asset_reminder_state_user_id", table_name="asset_reminder_state")
    op.drop_table("asset_reminder_state")
