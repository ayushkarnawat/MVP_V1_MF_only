"""Add nullable folio health and member reminder columns."""

from alembic import op
import sqlalchemy as sa

revision = "p1b_folio_health_and_reminder_columns"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("folios") as batch:
        batch.add_column(sa.Column("fix_marked_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("last_seen_import_id", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("missing_dismissed_at", sa.DateTime(timezone=True), nullable=True))
        batch.create_foreign_key("fk_folios_last_seen_import_id", "imports", ["last_seen_import_id"], ["id"], ondelete="SET NULL")
    with op.batch_alter_table("household_members") as batch:
        batch.add_column(sa.Column("reminders_off_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("household_members") as batch:
        batch.drop_column("reminders_off_at")
    with op.batch_alter_table("folios") as batch:
        batch.drop_constraint("fk_folios_last_seen_import_id", type_="foreignkey")
        for column in ("missing_dismissed_at", "last_seen_import_id", "fix_marked_at"):
            batch.drop_column(column)
