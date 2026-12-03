"""Harden Admin sign-in sources (additive security review fixes)."""
from alembic import op
import sqlalchemy as sa
from app.db.admin_audit_trigger_sql import install_admin_audit_triggers

revision = "p1ad1_security_fixes"
down_revision = "p1ad1_admin_core"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("admin_users", sa.Column("invited_at", sa.DateTime(timezone=True)))
    op.create_table("admin_signin_sources",
        sa.Column("admin_id", sa.Uuid(), sa.ForeignKey("admin_users.id"), primary_key=True),
        sa.Column("ip_hash", sa.String(64), primary_key=True),
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True)))

    op.create_table("admin_audit_verifications",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("head_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite")),
        sa.Column("head_hash", sa.String(64)),
        sa.Column("ok", sa.Boolean(), nullable=False))
    install_admin_audit_triggers(op.get_bind())
    install_admin_audit_triggers(op.get_bind(), table="admin_audit_verifications")


def downgrade():
    op.drop_table("admin_audit_verifications")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS admin_audit_log_no_truncate ON admin_audit_log")
    op.drop_table("admin_signin_sources")
    op.drop_column("admin_users", "invited_at")
