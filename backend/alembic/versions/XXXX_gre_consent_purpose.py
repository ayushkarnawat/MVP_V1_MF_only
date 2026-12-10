"""Add the separate asset tracking consent purpose."""
from alembic import op

# NUMBERED AT MERGE
revision = "XXXX_gre_consent_purpose"
down_revision = "0084"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'asset_tracking'")


def downgrade() -> None:
    # PostgreSQL enum values cannot be dropped; preserve historical consent rows.
    pass
