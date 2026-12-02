"""Add Vault tables; numbered and chained at merge."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "p2_b2_vault"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'vault_storing'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'vault_forwarding'")
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'vault_storing'")
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'vault_forwarding'")
    op.create_table(
        "vault_documents",
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('scope', sa.String(length=8), nullable=False, server_default='mf'),
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey('household_members.id', ondelete='SET NULL')),
        sa.Column('member_ids', sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column('folio_id', sa.Uuid(), sa.ForeignKey('folios.id', ondelete='SET NULL')),
        sa.Column('scheme_id', sa.Uuid(), sa.ForeignKey('schemes.id', ondelete='SET NULL')),
        sa.Column('stored_object_id', sa.Uuid(), sa.ForeignKey('stored_objects.id'), nullable=False),
        sa.Column('kind', sa.String(length=24), nullable=False),
        sa.Column('report_kind', sa.String(length=16)),
        sa.Column('report_params', sa.JSON().with_variant(postgresql.JSONB(), "postgresql")),
        sa.Column('source', sa.String(length=16), nullable=False),
        sa.Column('issuer', sa.String()),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('period_from', sa.Date()),
        sa.Column('period_to', sa.Date()),
        sa.Column('size', sa.Integer(), nullable=False),
        sa.Column('pages', sa.Integer()),
        sa.Column('status', sa.String(length=24), nullable=False, server_default='filed'),
        sa.Column('inbox_item_id', sa.Uuid(), sa.ForeignKey('statement_inbox_items.id', ondelete='SET NULL', use_alter=True, name='fk_vault_document_inbox_item')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('deleted_at', sa.DateTime(timezone=True)),
        sa.UniqueConstraint('stored_object_id', name=None),
        sa.CheckConstraint("kind IN ('soa','gains','confirmation','form','kyc_ack','nomination_ack','other','report')", name='ck_vault_document_kind'),
        sa.CheckConstraint("scope = 'mf'", name='ck_vault_document_scope'),
        sa.CheckConstraint("source IN ('forward','request','upload','created')", name='ck_vault_document_source'),
        sa.CheckConstraint("status IN ('filed','needs_password','needs_owner','rejected')", name='ck_vault_document_status'),
        sa.CheckConstraint("report_kind IS NULL OR report_kind IN ('tax','journal','what_if')", name='ck_vault_report_kind'),
    )
    op.create_index('ix_vault_documents_user_id', 'vault_documents', ['user_id'])
    op.create_table(
        "statement_requests",
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey('household_members.id', ondelete='CASCADE'), nullable=False),
        sa.Column('registrar', sa.String(length=16), nullable=False),
        sa.Column('folio_ids', sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column('period_from', sa.Date()),
        sa.Column('period_to', sa.Date()),
        sa.Column('status', sa.String(length=16), nullable=False, server_default='waiting'),
        sa.Column('requested_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('overdue_notified_at', sa.DateTime(timezone=True)),
        sa.Column('closed_at', sa.DateTime(timezone=True)),
        sa.Column('closed_by_document_id', sa.Uuid(), sa.ForeignKey('vault_documents.id', ondelete='SET NULL')),
        sa.CheckConstraint("registrar IN ('cams','kfintech')", name='ck_statement_request_registrar'),
        sa.CheckConstraint("status IN ('waiting','overdue','arrived','expired','cancelled')", name='ck_statement_request_status'),
    )
    op.create_index('ix_statement_requests_user_id', 'statement_requests', ['user_id'])
    op.create_table(
        "statement_inboxes",
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('token', sa.String(length=10), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True)),
        sa.Column('last_received_at', sa.DateTime(timezone=True)),
        sa.Column('gmail_code_enc', sa.String()),
        sa.Column('gmail_code_at', sa.DateTime(timezone=True)),
        sa.Column('notify_attention', sa.Boolean(), nullable=False, server_default='true'),
        sa.UniqueConstraint('token', name=None),
        sa.CheckConstraint("status IN ('active','paused','revoked')", name='ck_statement_inbox_status'),
    )
    op.create_index('ix_statement_inboxes_user_id', 'statement_inboxes', ['user_id'])
    op.create_table(
        "statement_inbox_items",
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('inbox_id', sa.Uuid(), sa.ForeignKey('statement_inboxes.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('received_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('sender_domain', sa.String(), nullable=False),
        sa.Column('sender_masked', sa.String(), nullable=False),
        sa.Column('subject', sa.String(length=200), nullable=False),
        sa.Column('attachment_name', sa.String()),
        sa.Column('outcome', sa.String(length=24), nullable=False),
        sa.Column('reasons', sa.JSON().with_variant(postgresql.JSONB(), "postgresql"), nullable=False),
        sa.Column('document_id', sa.Uuid(), sa.ForeignKey('vault_documents.id', ondelete='SET NULL', use_alter=True, name='fk_statement_item_document')),
        sa.Column('held_object_id', sa.Uuid(), sa.ForeignKey('stored_objects.id', ondelete='SET NULL')),
        sa.Column('held_until', sa.DateTime(timezone=True)),
        sa.Column('name_enc', sa.String()),
        sa.Column('dismissed_at', sa.DateTime(timezone=True)),
        sa.CheckConstraint("outcome IN ('filed','needs_password','needs_owner','cas_not_kept','rejected','storage_full','gmail_code')", name='ck_statement_inbox_item_outcome'),
    )
    op.create_index('ix_statement_inbox_items_user_id', 'statement_inbox_items', ['user_id'])
    op.create_table(
        "statement_passwords",
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('member_id', sa.Uuid(), sa.ForeignKey('household_members.id', ondelete='CASCADE'), nullable=False),
        sa.Column('registrar', sa.String(length=16), nullable=False),
        sa.Column('sender_domain', sa.String(), nullable=False),
        sa.Column('password_enc', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('last_used_at', sa.DateTime(timezone=True)),
        sa.CheckConstraint("registrar IN ('cams','kfintech')", name='ck_statement_password_registrar'),
        sa.UniqueConstraint('member_id', 'registrar', name='uq_statement_password_member_registrar'),
    )
    op.create_index('ix_statement_passwords_user_id', 'statement_passwords', ['user_id'])
    if op.get_bind().dialect.name == "postgresql":
        op.create_foreign_key("fk_vault_document_inbox_item", "vault_documents", "statement_inbox_items", ["inbox_item_id"], ["id"], ondelete="SET NULL")
        op.create_foreign_key("fk_statement_item_document", "statement_inbox_items", "vault_documents", ["document_id"], ["id"], ondelete="SET NULL")
        op.create_check_constraint("ck_statement_inbox_token", "statement_inboxes", "token ~ '^[a-z0-9]{10}$'")


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.drop_constraint("fk_statement_item_document", "statement_inbox_items", type_="foreignkey")
        op.drop_constraint("fk_vault_document_inbox_item", "vault_documents", type_="foreignkey")
    op.drop_table('statement_passwords')
    op.drop_table('statement_inbox_items')
    op.drop_table('statement_inboxes')
    op.drop_table('statement_requests')
    op.drop_table('vault_documents')
