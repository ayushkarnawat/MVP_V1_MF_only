"""Mira: mira core."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0105"
down_revision = "0104"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("mira_threads",
        sa.Column('member_scope', sa.String(), nullable=True),
        sa.Column('page_context', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='{}'),
        sa.Column('slots', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='{}'),
        sa.Column('saved', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('last_turn_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), nullable=False),
    )
    op.create_index('ix_mira_threads_user_id', 'mira_threads', ['user_id'])
    op.create_table("mira_turns",
        sa.Column('thread_id', sa.Uuid(), sa.ForeignKey("mira_threads.id", ondelete='CASCADE'), nullable=False),
        sa.Column('question_encrypted', sa.Text(), nullable=False),
        sa.Column('language', sa.String(8), nullable=False),
        sa.Column('route_step', sa.String(32), nullable=False),
        sa.Column('skill_keys', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='[]'),
        sa.Column('blocks', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='[]'),
        sa.Column('outcome', sa.String(), nullable=True),
        sa.Column('model_version', sa.String(), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), nullable=False),
    )
    op.create_index('ix_mira_turns_thread_id', 'mira_turns', ['thread_id'])
    op.create_index('ix_mira_turns_user_id', 'mira_turns', ['user_id'])
    op.create_table("mira_receipts",
        sa.Column('turn_id', sa.Uuid(), sa.ForeignKey("mira_turns.id", ondelete='CASCADE'), nullable=False),
        sa.Column('skill_key', sa.String(), nullable=False),
        sa.Column('skill_version', sa.Integer(), nullable=False),
        sa.Column('inputs', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='{}'),
        sa.Column('figures', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='[]'),
        sa.Column('data_dates', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='{}'),
        sa.Column('missing', sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False, server_default='[]'),
        sa.Column('rule_version', sa.String(), nullable=False),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), nullable=False),
    )
    op.create_index('ix_mira_receipts_turn_id', 'mira_receipts', ['turn_id'])
    op.create_index('ix_mira_receipts_user_id', 'mira_receipts', ['user_id'])
    op.create_table("mira_feedback",
        sa.Column('turn_id', sa.Uuid(), sa.ForeignKey("mira_turns.id", ondelete='CASCADE'), nullable=False),
        sa.Column('helpful', sa.Boolean(), nullable=False),
        sa.Column('reason_code', sa.String(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
    )
    op.create_index('ix_mira_feedback_turn_id', 'mira_feedback', ['turn_id'])
    op.create_table("mira_usage_daily",
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), primary_key=True, nullable=False),
        sa.Column('day', sa.Date(), primary_key=True, nullable=False),
        sa.Column('questions', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('model_questions', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('model_ms', sa.Integer(), nullable=False, server_default='0'),
    )
    with op.batch_alter_table("vault_documents") as batch:
        batch.drop_constraint("ck_vault_report_kind", type_="check")
        batch.create_check_constraint("ck_vault_report_kind", "report_kind IS NULL OR report_kind IN ('tax','journal','what_if','mira_receipt')")


def downgrade() -> None:
    op.execute("UPDATE vault_documents SET report_kind = NULL WHERE report_kind = 'mira_receipt'")
    with op.batch_alter_table("vault_documents") as batch:
        batch.drop_constraint("ck_vault_report_kind", type_="check")
        batch.create_check_constraint("ck_vault_report_kind", "report_kind IS NULL OR report_kind IN ('tax','journal','what_if')")
    op.drop_table("mira_usage_daily")
    op.drop_table("mira_feedback")
    op.drop_table("mira_receipts")
    op.drop_table("mira_turns")
    op.drop_table("mira_threads")
