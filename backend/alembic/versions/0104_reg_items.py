"""Rule radar notices and the known statement-reader release."""
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa

revision = '0104'
down_revision = '0103'
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = op.create_table(
        'reg_items',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('source', sa.String(80), nullable=False),
        sa.Column('address', sa.String(1000), nullable=False),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('published', sa.Date()),
        sa.Column('first_seen', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('baseline', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('emailed_at', sa.DateTime(timezone=True)),
        sa.Column('words', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('areas', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('dates_found', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column('pdf_url', sa.String(1000)),
        sa.Column('pages', sa.Integer()),
        sa.Column('document_text', sa.Text()),
        sa.Column('status', sa.String(20), nullable=False, server_default='new'),
        sa.Column('deadline', sa.Date()),
        sa.Column('decided_by', sa.Uuid(), sa.ForeignKey('admin_users.id')),
        sa.Column('decided_at', sa.DateTime(timezone=True)),
        sa.Column('note', sa.Text()),
        sa.CheckConstraint("status IN ('new','not_relevant','noted','action','done')", name='ck_reg_items_status'),
    )
    op.create_index('ix_reg_items_address', 'reg_items', ['address'], unique=True)
    op.create_index('ix_reg_items_status_published', 'reg_items', ['status', 'published'])
    op.bulk_insert(table, [dict(source='package', address='pypi:casparser==1.5.0', title='casparser 1.5.0',
                               first_seen=datetime.now(timezone.utc), baseline=True, status='noted',
                               words=[], areas=[], dates_found=[], note='Tested on 26 Dec 2026: stay on 1.3.0')])


def downgrade() -> None:
    op.drop_table('reg_items')
