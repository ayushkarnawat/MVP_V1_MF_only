"""Add the asset tracking consent document type (the purpose was added in 0088)."""
from alembic import op

revision = "0091"
down_revision = "0090"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'asset_tracking'")


def downgrade() -> None:
    # PostgreSQL enum values cannot be dropped; preserve historical consent rows.
    pass
