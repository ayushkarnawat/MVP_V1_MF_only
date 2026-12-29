"""Mira: mira jobs."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0109"
down_revision = "0108"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("mira_pitches",
        sa.Column('source_kind', sa.String(), nullable=False),
        sa.Column('text_encrypted', sa.Text(), nullable=False),
        sa.Column('claims', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='[]'),
        sa.Column('checks', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='[]'),
        sa.Column('rule_version', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), nullable=False),
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey("household_members.id", ondelete='CASCADE'), nullable=True),
    )
    op.create_index('ix_mira_pitches_user_id', 'mira_pitches', ['user_id'])
    op.create_table("mira_promises",
        sa.Column('pitch_id', sa.Uuid(), sa.ForeignKey("mira_pitches.id", ondelete='CASCADE'), nullable=False),
        sa.Column('claim_key', sa.String(), nullable=False),
        sa.Column('promised', sa.Text(), nullable=True),
        sa.Column('told_on', sa.Date(), nullable=True),
        sa.Column('told_by_encrypted', sa.Text(), nullable=True),
        sa.Column('vault_document_id', sa.Uuid(), sa.ForeignKey("vault_documents.id", ondelete='SET NULL'), nullable=True),
        sa.Column('found', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=True),
        sa.Column('status', sa.String(), nullable=False, server_default='open'),
        sa.Column('return_by', sa.Date(), nullable=True),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), nullable=False),
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey("household_members.id", ondelete='CASCADE'), nullable=True),
    )
    op.create_index('ix_mira_promises_user_id', 'mira_promises', ['user_id'])
    op.create_table("mira_jobs",
        sa.Column('kind', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('preview_encrypted', sa.Text(), nullable=True),
        sa.Column('preview_hash', sa.String(64), nullable=True),
        sa.Column('source', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('confirmed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), nullable=False),
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey("household_members.id", ondelete='CASCADE'), nullable=True),
    )
    op.create_index('ix_mira_jobs_user_id', 'mira_jobs', ['user_id'])
    op.create_table("mira_job_steps",
        sa.Column('job_id', sa.Uuid(), sa.ForeignKey("mira_jobs.id", ondelete='CASCADE'), nullable=False),
        sa.Column('step_no', sa.Integer(), nullable=False),
        sa.Column('action', sa.String(), nullable=False),
        sa.Column('target_kind', sa.String(), nullable=False),
        sa.Column('target_id', sa.String(), nullable=True),
        sa.Column('before_encrypted', sa.Text(), nullable=True),
        sa.Column('done_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('undone_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
    )
    op.create_index('ix_mira_job_steps_job_id', 'mira_job_steps', ['job_id'])


def downgrade() -> None:
    op.drop_table("mira_job_steps")
    op.drop_table("mira_jobs")
    op.drop_table("mira_promises")
    op.drop_table("mira_pitches")
