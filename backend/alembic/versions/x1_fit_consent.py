"""Add the Explore fit purpose and document type without rewriting consent."""
from alembic import op

revision = "x1_fit_consent"  # NUMBERED AT MERGE
down_revision = "0076"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'explore_portfolio_fit'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'explore_portfolio_fit'")


def downgrade() -> None:
    # PostgreSQL enum values cannot be dropped; preserve historical consent rows.
    pass
