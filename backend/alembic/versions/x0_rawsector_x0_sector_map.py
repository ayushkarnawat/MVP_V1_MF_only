"""Sector names and their reviewed canonical mapping."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "x0_rawsector_sector_map"
down_revision = "0071"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "sector_map",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("raw_sector", sa.Text(), nullable=False),
        sa.Column("canonical_sector", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="unmapped"),
        sa.UniqueConstraint("raw_sector"),
    )


def downgrade():
    op.drop_table("sector_map")
