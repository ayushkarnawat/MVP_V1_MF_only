"""Add the Scorer V2 review reason and publication timestamp."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = 'pipeline_sv2_score_hold_columns'
down_revision = '0083'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('fund_score_v2', sa.Column('held_reason', sa.Text(), nullable=True))
    op.add_column('fund_score_v2', sa.Column('published_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('fund_score_v2', 'published_at')
    op.drop_column('fund_score_v2', 'held_reason')
