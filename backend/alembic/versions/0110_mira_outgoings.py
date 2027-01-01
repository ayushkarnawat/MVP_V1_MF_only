"""Mira: mira outgoings."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0110"
down_revision = "0109"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("mira_outgoings",
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('label', sa.String(), nullable=False),
        sa.Column('amount_encrypted', sa.Text(), nullable=False),
        sa.Column('frequency', sa.String(), nullable=False),
        sa.Column('next_date', sa.Date(), nullable=False),
        sa.Column('source', sa.String(), nullable=True),
        sa.Column('document_id', sa.Uuid(), sa.ForeignKey("vault_documents.id", ondelete='SET NULL'), nullable=True),
        sa.Column('ended_on', sa.Date(), nullable=True),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), nullable=False),
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey("household_members.id", ondelete='CASCADE'), nullable=True),
    )
    op.create_index('ix_mira_outgoings_user_id', 'mira_outgoings', ['user_id'])


def downgrade() -> None:
    op.drop_table("mira_outgoings")
