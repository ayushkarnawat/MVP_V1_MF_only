"""Add Journal tables; numbered and chained by the orchestrator at merge."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "p1c2_journal"  # NUMBERED AT MERGE
down_revision = "0054"  # CHAINED AT MERGE
branch_labels = None
depends_on = None

JSON = sa.JSON().with_variant(JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "journal_note_types",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("colour", sa.String(32), nullable=False),
        sa.Column("template", JSON, nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("user_id", "name", name="uq_journal_type_user_name"),
    )
    op.create_table(
        "journal_notes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("custom_type_id", sa.Uuid(), sa.ForeignKey("journal_note_types.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body_json", JSON, nullable=False),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("note_date", sa.Date(), nullable=False),
        sa.Column("tags", JSON, server_default="[]", nullable=False),
        sa.Column("pinned", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("review_on", sa.Date()),
        sa.Column("snapshots", JSON),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("version >= 1", name="ck_journal_note_version"),
    )
    op.create_index("ix_journal_notes_user_deleted_date", "journal_notes", ["user_id", "deleted_at", "note_date"])
    if op.get_bind().dialect.name == "postgresql":
        op.create_index("ix_journal_notes_fts", "journal_notes", [sa.text(
            "to_tsvector('simple', coalesce(title,'')||' '||coalesce(body_text,''))"
        )], postgresql_using="gin")
    op.create_table(
        "journal_note_links",
        sa.Column("note_id", sa.Uuid(), sa.ForeignKey("journal_notes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("kind", sa.String(32), primary_key=True),
        sa.Column("target_id", sa.String(64), primary_key=True),
        sa.Column("is_explicit", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("kind IN ('scheme','member','goal','folio','transaction','contact','vault_document','event','tax_year')", name="ck_journal_link_kind"),
    )
    op.create_index("ix_journal_links_kind_target", "journal_note_links", ["kind", "target_id"])
    op.create_table(
        "journal_note_versions",
        sa.Column("note_id", sa.Uuid(), sa.ForeignKey("journal_notes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("version", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("body_json", JSON, nullable=False),
        sa.Column("saved_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "journal_collections",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("filter", JSON, nullable=False),
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
    )
    op.create_table(
        "journal_attachments",
        sa.Column("note_id", sa.Uuid(), sa.ForeignKey("journal_notes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("stored_object_id", sa.Uuid(), sa.ForeignKey("stored_objects.id"), primary_key=True),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("bytes", sa.BigInteger(), nullable=False),
    )
    op.create_table(
        "portfolio_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id", ondelete="CASCADE")),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("subject", sa.String(), nullable=False),
        sa.Column("occurred_on", sa.Date(), nullable=False),
        sa.Column("facts", JSON, nullable=False),
        sa.Column("dedupe_key", sa.String(), nullable=False),
        sa.Column("from_history", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("dismissed_at", sa.DateTime(timezone=True)),
        sa.Column("noted_by_note_id", sa.Uuid(), sa.ForeignKey("journal_notes.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("dedupe_key", name="uq_portfolio_event_dedupe_key"),
    )
    op.create_index("ix_portfolio_events_user_history_dismissed_date", "portfolio_events",
                    ["user_id", "from_history", "dismissed_at", "occurred_on"])


def downgrade() -> None:
    for name in ("portfolio_events", "journal_attachments", "journal_collections",
                 "journal_note_versions", "journal_note_links", "journal_notes", "journal_note_types"):
        op.drop_table(name)
