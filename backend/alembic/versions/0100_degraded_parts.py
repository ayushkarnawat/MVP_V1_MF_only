"""Record of parts of the app that fail quietly (skipped tiles, failed exports), for the daily admin email."""
from alembic import op
import sqlalchemy as sa

revision = "0100"
down_revision = "0099"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "degraded_parts",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("feature", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("scope_key", sa.Text(), nullable=False, server_default=""),
        sa.Column("count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("last_detail", sa.Text(), nullable=False, server_default=""),
        sa.Column("last_emailed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("count_at_email", sa.Integer(), nullable=False, server_default="0"),
        sa.UniqueConstraint("feature", "kind", "scope_key", name="uq_degraded_parts_feature_kind_scope"),
    )
    op.create_index("ix_degraded_parts_last_seen", "degraded_parts", ["last_seen"])


def downgrade() -> None:
    op.drop_index("ix_degraded_parts_last_seen", table_name="degraded_parts")
    op.drop_table("degraded_parts")
