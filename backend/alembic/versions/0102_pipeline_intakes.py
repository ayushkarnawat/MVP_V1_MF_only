"""Stored AMC uploads and Collector devices."""
from alembic import op
import sqlalchemy as sa

revision = '0102'
down_revision = '0101'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'pipeline_intakes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('amc_name', sa.Text(), nullable=False),
        sa.Column('period', sa.Date(), nullable=False),
        sa.Column('source', sa.Text(), nullable=False),
        sa.Column('status', sa.Text(), nullable=False, server_default='open'),
        sa.Column('files', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('result', sa.JSON(none_as_null=True), nullable=True),
        sa.Column('execution_id', sa.Integer(), nullable=True),
        sa.Column('created_by', sa.Uuid(), sa.ForeignKey('admin_users.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('saved_by', sa.Uuid(), sa.ForeignKey('admin_users.id'), nullable=True),
        sa.Column('saved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('removed_by', sa.Uuid(), sa.ForeignKey('admin_users.id'), nullable=True),
        sa.Column('removed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('removed_reason', sa.Text(), nullable=True),
        sa.CheckConstraint("kind IN ('holdings','factsheet')", name='ck_pipeline_intakes_kind'),
        sa.CheckConstraint("source IN ('extension','admin_collect','admin_drop')", name='ck_pipeline_intakes_source'),
        sa.CheckConstraint("status IN ('open','checking','ready','needs_look','saved','removed','cancelled')", name='ck_pipeline_intakes_status'),
    )
    op.create_index('ix_pipeline_intakes_kind_period_amc', 'pipeline_intakes', ['kind', 'period', 'amc_name'])
    op.create_index('uq_pipeline_intakes_active', 'pipeline_intakes', ['kind', 'period', 'amc_name'], unique=True,
                    sqlite_where=sa.text("status IN ('open','checking','ready','needs_look')"),
                    postgresql_where=sa.text("status IN ('open','checking','ready','needs_look')"))
    op.create_table(
        'collector_devices',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('admin_id', sa.Uuid(), sa.ForeignKey('admin_users.id'), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.Column('token_hash', sa.Text(), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table('collector_devices')
    op.drop_index('uq_pipeline_intakes_active', table_name='pipeline_intakes')
    op.drop_index('ix_pipeline_intakes_kind_period_amc', table_name='pipeline_intakes')
    op.drop_table('pipeline_intakes')
