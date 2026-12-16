"""Dated stamp-duty rule provenance and sign-off gate."""
from alembic import op
import sqlalchemy as sa

revision = "0099"
down_revision = "0098"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("stamp_duty_rules", sa.Column(
        "needs_signoff", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("stamp_duty_rules", sa.Column(
        "source_kind", sa.Text(), nullable=False, server_default="third_party"))


def downgrade() -> None:
    op.drop_column("stamp_duty_rules", "source_kind")
    op.drop_column("stamp_duty_rules", "needs_signoff")
