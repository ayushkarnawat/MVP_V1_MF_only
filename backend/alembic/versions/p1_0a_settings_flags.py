"""Add effective-dated settings and environment-scoped feature flags."""

from alembic import op
import sqlalchemy as sa

revision = "p1_0a_settings_flags"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "app_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", sa.JSON(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("set_by", sa.String(), nullable=True),
        sa.Column("approved_by", sa.String(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_app_settings_key_effective_from", "app_settings", ["key", "effective_from"])
    op.create_table(
        "feature_flags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("environment", sa.String(32), nullable=False),
        sa.Column("on", sa.Boolean(), nullable=False),
        sa.Column("allow_list", sa.JSON(), nullable=False),
        sa.Column("set_by", sa.String(), nullable=True),
        sa.Column("approved_by", sa.String(), nullable=True),
        sa.Column("at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_feature_flags_key_environment_at", "feature_flags", ["key", "environment", "at"])


def downgrade() -> None:
    op.drop_index("ix_feature_flags_key_environment_at", table_name="feature_flags")
    op.drop_table("feature_flags")
    op.drop_index("ix_app_settings_key_effective_from", table_name="app_settings")
    op.drop_table("app_settings")
