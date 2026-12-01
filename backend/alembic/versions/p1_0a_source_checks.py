"""Add the outside-source check state table."""

from alembic import op
import sqlalchemy as sa

revision = "p1_0a_source_checks"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "source_checks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_name", sa.String(100), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("last_status", sa.Integer(), nullable=True),
        sa.Column("last_host", sa.String(), nullable=True),
        sa.Column("last_kind", sa.String(), nullable=True),
        sa.Column("failures_in_a_row", sa.Integer(), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_ok_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_emailed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reminder_sent_on", sa.Date(), nullable=True),
        sa.Column("registry_fingerprint", sa.String(64), nullable=False),
        sa.UniqueConstraint("source_name", name="uq_source_checks_source_name"),
    )


def downgrade() -> None:
    op.drop_table("source_checks")
