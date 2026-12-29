"""Mira: mira preferences."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0106"
down_revision = "0105"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'mira'")
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'mira_journal'")
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'mira_vault'")
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'mira_voice'")
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'mira_pictures'")
        op.execute("ALTER TYPE consentpurpose ADD VALUE IF NOT EXISTS 'mira_training'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'mira'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'mira_journal'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'mira_vault'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'mira_voice'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'mira_pictures'")
        op.execute("ALTER TYPE consentdocumenttype ADD VALUE IF NOT EXISTS 'mira_training'")
    op.create_table("mira_preferences",
        sa.Column('user_id', sa.Uuid(), sa.ForeignKey("users.id", ondelete='CASCADE'), primary_key=True, nullable=False),
        sa.Column('language', sa.String(8), nullable=False, server_default='en'),
        sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('show_popup', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('saved_chats_days', sa.Integer(), nullable=True),
        sa.Column('remember_facts', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('busy_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table("mira_library_sections",
        sa.Column('content_version_id', sa.Uuid(), sa.ForeignKey("content_versions.id", ondelete='CASCADE'), nullable=False),
        sa.Column('topic_key', sa.String(), nullable=False),
        sa.Column('heading', sa.Text(), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('language', sa.String(8), nullable=False),
        sa.Column('review_due_on', sa.Date(), nullable=True),
        sa.Column('search_vector', sa.Text(), nullable=True),
        sa.Column('id', sa.Uuid(), primary_key=True, nullable=False),
    )
    if op.get_bind().dialect.name == "postgresql":
        op.create_index("ix_mira_library_fts", "mira_library_sections", [sa.text("to_tsvector('simple', coalesce(heading,'')||' '||coalesce(body,''))")], postgresql_using="gin")
    _content_kinds("kind IN ('consent','tutorial','email_template','registrar_steps','mira_explainer')")


def _content_kinds(rule: str) -> None:
    with op.batch_alter_table("content_versions") as batch:
        batch.drop_constraint("ck_content_versions_kind", type_="check")
        batch.create_check_constraint("ck_content_versions_kind", rule)


def downgrade() -> None:
    # PostgreSQL enum values stay to preserve historical consent evidence.
    op.drop_table("mira_library_sections")
    op.execute("DELETE FROM content_versions WHERE kind = 'mira_explainer'")
    _content_kinds("kind IN ('consent','tutorial','email_template','registrar_steps')")
    op.drop_table("mira_preferences")
