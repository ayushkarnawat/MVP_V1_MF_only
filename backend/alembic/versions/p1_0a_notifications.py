"""Add notification catalogue, records, deliveries, preferences and suppressions."""

from alembic import op
import sqlalchemy as sa

revision = "p1_0a_notifications"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None

# Frozen migration data, independent of the running application's catalogue.
_KIND_SEED = [{'key': 'monthly_reminder',
  'label': 'Monthly update reminder',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'immediate',
  'template_key': 'monthly_reminder',
  'sort_order': 1},
 {'key': 'statement_imported',
  'label': 'Statement imported',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'immediate',
  'template_key': 'statement_imported',
  'sort_order': 2},
 {'key': 'import_needs_you',
  'label': 'Import needs you',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': False,
  'email_mode': 'immediate',
  'template_key': 'import_needs_you',
  'sort_order': 3},
 {'key': 'cas_forwarded',
  'label': 'A CAS was forwarded to the Vault',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': False,
  'email_mode': 'immediate',
  'template_key': 'cas_forwarded',
  'sort_order': 4},
 {'key': 'registrar_request_update',
  'label': 'Registrar request overdue / statement arrived',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'weekly_capped',
  'template_key': 'registrar_request_update',
  'sort_order': 5},
 {'key': 'report_ready',
  'label': 'Report ready',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'immediate',
  'template_key': 'report_ready',
  'sort_order': 6},
 {'key': 'journal_review_due',
  'label': 'Journal review date reached',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'weekly_capped',
  'template_key': 'journal_review_due',
  'sort_order': 7},
 {'key': 'folio_health_change',
  'label': 'Folio health issue found or fixed',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'digest',
  'template_key': 'folio_health_change',
  'sort_order': 8},
 {'key': 'tax_lot_turning_long_term',
  'label': 'Tax reminders',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': False},
  'can_turn_off': True,
  'email_mode': 'weekly_capped',
  'template_key': 'tax_lot_turning_long_term',
  'sort_order': 9},
 {'key': 'xray_changes',
  'label': 'Top-3 fund changes published',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'digest',
  'template_key': 'xray_changes',
  'sort_order': 10},
 {'key': 'vault_storage_full',
  'label': 'Vault storage nearly full',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': False,
  'email_mode': 'immediate',
  'template_key': 'vault_storage_full',
  'sort_order': 11},
 {'key': 'product_notice',
  'label': 'Product notices',
  'channels': ['in_app'],
  'default_on': {'in_app': True, 'email': False},
  'can_turn_off': False,
  'email_mode': 'none',
  'template_key': 'product_notice',
  'sort_order': 12},
 {'key': 'security_account',
  'label': 'Security and account',
  'channels': ['email'],
  'default_on': {'in_app': False, 'email': True},
  'can_turn_off': False,
  'email_mode': 'immediate',
  'template_key': 'security_account',
  'sort_order': 13},
 {'key': 'no_statement_member',
  'label': 'Members with no statement yet',
  'channels': ['in_app', 'email'],
  'default_on': {'in_app': True, 'email': True},
  'can_turn_off': True,
  'email_mode': 'digest',
  'template_key': 'no_statement_member',
  'sort_order': 14}]


def upgrade() -> None:
    kinds = op.create_table(
        "notification_kinds",
        sa.Column("key", sa.String(100), primary_key=True),
        sa.Column("label", sa.String(), nullable=False),
        sa.Column("channels", sa.JSON(), nullable=False),
        sa.Column("default_on", sa.JSON(), nullable=False),
        sa.Column("can_turn_off", sa.Boolean(), nullable=False),
        sa.Column("email_mode", sa.String(20), nullable=False),
        sa.Column("template_key", sa.String(100), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("account_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(100), sa.ForeignKey("notification_kinds.key"), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("body", sa.String(), nullable=False),
        sa.Column("link", sa.String(), nullable=True),
        sa.Column("facts", sa.JSON(), nullable=False),
        sa.Column("dedupe_key", sa.String(), nullable=False),
        sa.Column("show_in_app", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("account_id", "dedupe_key", name="uq_notifications_account_dedupe"),
    )
    op.create_index("ix_notifications_account_id", "notifications", ["account_id"])
    op.create_table(
        "notification_deliveries",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("notification_id", sa.Uuid(), sa.ForeignKey("notifications.id"), nullable=True),
        sa.Column("account_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("kind", sa.String(100), sa.ForeignKey("notification_kinds.key"), nullable=False),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("send_after", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_id", sa.String(), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.String(), nullable=True),
        sa.Column("to_hash", sa.String(64), nullable=True),
        sa.Column("to_masked", sa.String(), nullable=True),
        sa.Column("dedupe_key", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_notification_deliveries_notification_id", "notification_deliveries", ["notification_id"])
    op.create_index("ix_notification_deliveries_account_id", "notification_deliveries", ["account_id"])
    op.create_index("ix_notification_deliveries_dedupe_key", "notification_deliveries", ["dedupe_key"])
    op.create_index("ix_notification_deliveries_status_next_attempt", "notification_deliveries", ["status", "next_attempt_at"])
    op.create_table(
        "notification_preferences",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("account_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(100), nullable=False),
        sa.Column("channel", sa.String(), nullable=False),
        sa.Column("on", sa.Boolean(), nullable=False),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id"), nullable=True),
        sa.Column("snooze_until", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("account_id", "kind", "channel", "member_id", name="uq_notification_preferences_scope"),
    )
    op.create_index("uq_notification_preferences_account_scope", "notification_preferences", ["account_id", "kind", "channel"], unique=True,
                    sqlite_where=sa.text("member_id IS NULL"), postgresql_where=sa.text("member_id IS NULL"))
    op.create_table(
        "email_suppressions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("address_hash", sa.String(64), unique=True, nullable=False),
        sa.Column("address_masked", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("source_provider_id", sa.String(), nullable=True),
    )
    op.bulk_insert(kinds, _KIND_SEED)


def downgrade() -> None:
    op.drop_index("uq_notification_preferences_account_scope", table_name="notification_preferences")
    op.drop_table("notification_preferences")
    op.drop_index("ix_notification_deliveries_status_next_attempt", table_name="notification_deliveries")
    op.drop_index("ix_notification_deliveries_dedupe_key", table_name="notification_deliveries")
    op.drop_index("ix_notification_deliveries_account_id", table_name="notification_deliveries")
    op.drop_index("ix_notification_deliveries_notification_id", table_name="notification_deliveries")
    op.drop_table("notification_deliveries")
    op.drop_index("ix_notifications_account_id", table_name="notifications")
    op.drop_table("notifications")
    op.drop_table("email_suppressions")
    op.drop_table("notification_kinds")
