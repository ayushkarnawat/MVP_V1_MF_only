"""Add the email-only admin foundation and job recording tables."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from app.db.admin_audit_trigger_sql import install_admin_audit_triggers


revision = "p1ad1_admin_core"
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    timestamp = sa.DateTime(timezone=True)
    json_type = sa.JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")
    bigint = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
    op.create_table(
        "admin_users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="invited"),
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", timestamp),
        sa.Column("last_sign_in_at", timestamp),
        sa.Column("invited_by", sa.Uuid(), sa.ForeignKey("admin_users.id")),
        sa.Column("created_at", timestamp, nullable=False),
        sa.Column("deactivated_at", timestamp),
        sa.UniqueConstraint("email"),
        sa.CheckConstraint("role IN ('owner','ops','support','reviewer')", name="ck_admin_users_role"),
        sa.CheckConstraint("status IN ('invited','active','deactivated')", name="ck_admin_users_status"),
        sa.CheckConstraint("email = lower(email)", name="ck_admin_users_email_lower"),
    )
    op.create_table(
        "admin_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("admin_id", sa.Uuid(), sa.ForeignKey("admin_users.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("stage", sa.String(), nullable=False, server_default="email"),
        sa.Column("code_hash", sa.String(64)),
        sa.Column("code_expires_at", timestamp),
        sa.Column("code_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_code_sent_at", timestamp),
        sa.Column("created_at", timestamp, nullable=False),
        sa.Column("last_seen_at", timestamp, nullable=False),
        sa.Column("expires_at", timestamp, nullable=False),
        sa.Column("ended_at", timestamp),
        sa.Column("end_reason", sa.String()),
        sa.Column("ip_hash", sa.String(64)),
        sa.Column("user_agent", sa.Text()),
        sa.UniqueConstraint("token_hash"),
        sa.CheckConstraint("stage IN ('email','active')", name="ck_admin_sessions_stage"),
    )
    op.create_index("ix_admin_sessions_admin_id", "admin_sessions", ["admin_id"])
    op.create_table(
        "admin_audit_log",
        sa.Column("id", bigint, primary_key=True, autoincrement=True),
        sa.Column("actor_id", sa.Uuid(), sa.ForeignKey("admin_users.id")),
        sa.Column("actor_label", sa.String(), nullable=False),
        sa.Column("action", sa.String(), nullable=False),
        sa.Column("target", sa.String(), nullable=False),
        sa.Column("before", json_type),
        sa.Column("after", json_type),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("at", timestamp, nullable=False),
        sa.Column("prev_hash", sa.String(64), nullable=False),
        sa.Column("hash", sa.String(64), nullable=False),
    )
    op.create_index("ix_admin_audit_log_at", "admin_audit_log", ["at"])
    op.create_index("ix_admin_audit_log_action", "admin_audit_log", ["action"])
    install_admin_audit_triggers(op.get_bind())
    op.create_table(
        "job_registry",
        sa.Column("name", sa.String(), primary_key=True),
        sa.Column("group", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("schedule", sa.String(), nullable=False),
        sa.Column("owner", sa.String(), nullable=False),
        sa.Column("expected_minutes", sa.Integer(), nullable=False),
        sa.Column("late_after_minutes", sa.Integer(), nullable=False),
        sa.Column("recorded", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", timestamp, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "job_executions",
        sa.Column("id", bigint, primary_key=True, autoincrement=True),
        sa.Column("job", sa.String(), sa.ForeignKey("job_registry.name"), nullable=False),
        sa.Column("started_at", timestamp, nullable=False),
        sa.Column("ended_at", timestamp),
        sa.Column("status", sa.String(), nullable=False, server_default="running"),
        sa.Column("exit_code", sa.Integer()),
        sa.Column("counts", json_type, nullable=False, server_default=sa.text("'{}'")),
        sa.Column("warnings", json_type, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("log_excerpt", sa.Text(), nullable=False, server_default=""),
        sa.Column("triggered_by", sa.String(), nullable=False),
        sa.Column("expected_at", timestamp),
        sa.Column("params", json_type, nullable=False, server_default=sa.text("'{}'")),
        sa.Column("dry_run", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.CheckConstraint("status IN ('running','ok','attention','failed','missed')", name="ck_job_executions_status"),
    )
    op.create_index("ix_job_executions_job_started_at", "job_executions", ["job", "started_at"])
    op.create_index("ix_job_executions_status_started_at", "job_executions", ["status", "started_at"])
    op.create_index("uq_job_executions_missed_slot", "job_executions", ["job", "expected_at"], unique=True,
                    sqlite_where=sa.text("status = 'missed'"), postgresql_where=sa.text("status = 'missed'"))


def downgrade() -> None:
    op.drop_table("job_executions")
    op.drop_table("job_registry")
    op.drop_table("admin_audit_log")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP FUNCTION IF EXISTS admin_audit_log_reject_change()")
    op.drop_table("admin_sessions")
    op.drop_table("admin_users")
