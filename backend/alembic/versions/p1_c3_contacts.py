"""Add contact directory models and extend the shared ARN cache."""

from alembic import op
import sqlalchemy as sa

revision = "p1_c3_contacts"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "intermediary_register",
        sa.Column("reg_no", sa.String(), primary_key=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("phone", sa.String(), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("contact_person", sa.String(), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "escalation_directory",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("ref_key", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column("phone", sa.String(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="draft"),
        sa.Column("fetched_value", sa.JSON(none_as_null=True), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by", sa.String(), nullable=True),
        sa.Column("verified_on", sa.Date(), nullable=True),
        sa.UniqueConstraint("kind", "ref_key", name="uq_escalation_directory_kind_ref_key"),
    )
    op.create_table(
        "contacts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("household_member_id", sa.Uuid(), sa.ForeignKey("household_members.id"), nullable=True),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("firm", sa.String(), nullable=True),
        sa.Column("phone_encrypted", sa.Text(), nullable=True),
        sa.Column("phone_hash", sa.String(64), nullable=True),
        sa.Column("whatsapp_encrypted", sa.Text(), nullable=True),
        sa.Column("whatsapp_hash", sa.String(64), nullable=True),
        sa.Column("email_encrypted", sa.Text(), nullable=True),
        sa.Column("email_hash", sa.String(64), nullable=True),
        sa.Column("office_address", sa.Text(), nullable=True),
        sa.Column("registration_id", sa.String(), nullable=True),
        sa.Column("escalation_id", sa.Uuid(), sa.ForeignKey("escalation_directory.id"), nullable=True),
        sa.Column("grievance_email_encrypted", sa.Text(), nullable=True),
        sa.Column("grievance_email_hash", sa.String(64), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("source", sa.String(), nullable=False, server_default="manual"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_contacts_user_id_deleted_at", "contacts", ["user_id", "deleted_at"])
    for name, column_type in (
        ("address", sa.Text()), ("city", sa.String()), ("pin", sa.String()),
        ("phone", sa.String()), ("email", sa.String()), ("valid_till", sa.Date()),
        ("euin", sa.String()), ("details_checked_at", sa.DateTime(timezone=True)),
    ):
        op.add_column("arn_directory", sa.Column(name, column_type, nullable=True))
    op.add_column(
        "users", sa.Column("contact_suggestions_dismissed", sa.JSON(none_as_null=True), nullable=True, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("users", "contact_suggestions_dismissed")
    for name in ("details_checked_at", "euin", "valid_till", "email", "phone", "pin", "city", "address"):
        op.drop_column("arn_directory", name)
    op.drop_index("ix_contacts_user_id_deleted_at", table_name="contacts")
    op.drop_table("contacts")
    op.drop_table("escalation_directory")
    op.drop_table("intermediary_register")
