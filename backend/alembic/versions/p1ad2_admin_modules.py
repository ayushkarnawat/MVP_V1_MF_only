"""Add five tables for the admin modules."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB


revision = "p1ad2_admin_modules"
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    timestamp = sa.DateTime(timezone=True)
    json_type = sa.JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")
    op.create_table(
        "admin_notes",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("account_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("note", sa.String(2000), nullable=False),
        sa.Column("by_admin_id", sa.Uuid(), sa.ForeignKey("admin_users.id"), nullable=False),
        sa.Column("at", timestamp, nullable=False),
        sa.CheckConstraint("length(note) <= 2000", name="ck_admin_notes_length"),
    )
    op.create_index("ix_admin_notes_account_id", "admin_notes", ["account_id"])
    op.create_table(
        "content_versions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("body", json_type, nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="draft"),
        sa.Column("needs_legal_ok", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("admin_users.id"), nullable=False),
        sa.Column("approved_by", sa.Uuid(), sa.ForeignKey("admin_users.id")),
        sa.Column("published_at", timestamp),
        sa.UniqueConstraint("kind", "key", "version", name="uq_content_versions_kind_key_version"),
        sa.CheckConstraint("kind IN ('consent','tutorial','email_template','registrar_steps')", name="ck_content_versions_kind"),
        sa.CheckConstraint("status IN ('draft','approved','published','retired')", name="ck_content_versions_status"),
    )
    op.create_table(
        "privacy_requests",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("account_id", sa.Uuid(), nullable=False),
        sa.Column("account_label", sa.String(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("detail", sa.String(), nullable=False),
        sa.Column("received_at", timestamp, nullable=False),
        sa.Column("due_at", timestamp, nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="open"),
        sa.Column("closed_at", timestamp),
        sa.Column("record", json_type, nullable=False, server_default=sa.text("'{}'")),
        sa.CheckConstraint("kind IN ('access','correction','erasure','consent_withdrawal','grievance')", name="ck_privacy_requests_kind"),
        sa.CheckConstraint("status IN ('open','export_ready','in_grace','done','rejected')", name="ck_privacy_requests_status"),
    )
    op.create_index("ix_privacy_requests_account_id", "privacy_requests", ["account_id"])
    op.create_table(
        "email_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("provider_id", sa.String(), nullable=False),
        sa.Column("delivery_id", sa.Uuid(), sa.ForeignKey("notification_deliveries.id")),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("permanent", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("at", timestamp, nullable=False),
        sa.UniqueConstraint("provider_id", "kind", "at", name="uq_email_events_provider_kind_at"),
        sa.CheckConstraint("kind IN ('delivered','bounce','complaint')", name="ck_email_events_kind"),
    )
    op.create_index("ix_email_events_delivery_id", "email_events", ["delivery_id"])
    op.create_table(
        "site_banners",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("text", sa.String(300), nullable=False),
        sa.Column("tone", sa.String(), nullable=False),
        sa.Column("starts_at", timestamp, nullable=False),
        sa.Column("ends_at", timestamp),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("admin_users.id"), nullable=False),
        sa.Column("ended_at", timestamp),
        sa.CheckConstraint("length(text) <= 300", name="ck_site_banners_length"),
        sa.CheckConstraint("tone IN ('info','warn')", name="ck_site_banners_tone"),
    )


def downgrade() -> None:
    for table in ("site_banners", "email_events", "privacy_requests", "content_versions", "admin_notes"):
        op.drop_table(table)
