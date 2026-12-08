"""Index fund-level watchlist alert lookups."""
from alembic import op

# Numbered 0083 at merge (8 Dec 2026).
revision = "0083"
down_revision = "0082"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_user_watchlist_scheme_id", "user_watchlist", ["scheme_id"])


def downgrade() -> None:
    op.drop_index("ix_user_watchlist_scheme_id", table_name="user_watchlist")
