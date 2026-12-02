"""Add the encrypted object store; numbered and chained at merge."""

from alembic import op
import sqlalchemy as sa

revision = "p1_0a_stored_objects"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "stored_objects",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("owner_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id", ondelete="SET NULL")),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("mime", sa.String(), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("storage_ref", sa.String()),
        sa.Column("wrapped_key", sa.LargeBinary()),
        sa.Column("key_version", sa.Integer(), nullable=False),
        sa.Column("nonce", sa.LargeBinary()),
        sa.Column("content_hmac", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("kind IN ('vault_document', 'journal_attachment', 'report')", name="ck_stored_objects_kind"),
        sa.CheckConstraint("size_bytes >= 0", name="ck_stored_objects_size"),
    )
    op.create_index("ix_stored_objects_owner_user_id", "stored_objects", ["owner_user_id"])
    op.create_index("ix_stored_objects_owner_kind_deleted", "stored_objects", ["owner_user_id", "kind", "deleted_at"])
    op.create_index("ix_stored_objects_owner_content_hmac", "stored_objects", ["owner_user_id", "content_hmac"])


def downgrade() -> None:
    op.drop_index("ix_stored_objects_owner_content_hmac", table_name="stored_objects")
    op.drop_index("ix_stored_objects_owner_kind_deleted", table_name="stored_objects")
    op.drop_index("ix_stored_objects_owner_user_id", table_name="stored_objects")
    op.drop_table("stored_objects")
