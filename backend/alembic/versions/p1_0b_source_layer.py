"""Add the shared CAS and MF Central source layer."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "p1_0b_source_layer"  # NUMBERED AT MERGE
down_revision = "0054"  # NUMBERED AT MERGE
branch_labels = None
depends_on = None


def _fact_columns() -> list[sa.Column]:
    return [
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("value", sa.JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")),
        sa.Column("value_encrypted", sa.Text()),
        sa.Column("value_hash", sa.String(64)),
        sa.Column("reason", sa.String()),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("import_id", sa.Uuid(), sa.ForeignKey("imports.id")),
    ]


def upgrade() -> None:
    postgres = op.get_bind().dialect.name == "postgresql"
    if postgres:
        with op.get_context().autocommit_block():
            op.execute("ALTER TYPE sourcecastype ADD VALUE IF NOT EXISTS 'mfcentral'")

    op.create_table(
        "folio_facts",
        sa.Column("folio_id", sa.Uuid(), sa.ForeignKey("folios.id"), primary_key=True),
        sa.Column("fact", sa.String(), primary_key=True),
        *_fact_columns(),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "folio_fact_history",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("folio_id", sa.Uuid(), sa.ForeignKey("folios.id"), nullable=False),
        sa.Column("fact", sa.String(), nullable=False),
        *_fact_columns(),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "member_coverage",
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id"), primary_key=True),
        sa.Column("source", sa.String(), primary_key=True),
        sa.Column("first_date", sa.Date()),
        sa.Column("covered_to", sa.Date()),
        sa.Column("last_import_id", sa.Uuid(), sa.ForeignKey("imports.id")),
        sa.Column("folios_seen", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "folio_sightings",
        sa.Column("folio_id", sa.Uuid(), sa.ForeignKey("folios.id"), primary_key=True),
        sa.Column("source", sa.String(), primary_key=True),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("import_id", sa.Uuid(), sa.ForeignKey("imports.id"), nullable=False),
    )
    op.create_table(
        "source_differences",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id"), nullable=False),
        sa.Column("folio_id", sa.Uuid(), sa.ForeignKey("folios.id")),
        sa.Column("import_id", sa.Uuid(), sa.ForeignKey("imports.id")),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("row_hash", sa.String(64)),
        sa.Column("detail", sa.JSON().with_variant(JSONB(), "postgresql"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("resolution", sa.String()),
    )
    op.create_index(
        "uq_source_differences_folio_kind_row_hash", "source_differences",
        ["folio_id", "kind", "row_hash"], unique=True,
        sqlite_where=sa.text("row_hash IS NOT NULL"), postgresql_where=sa.text("row_hash IS NOT NULL"),
    )
    op.create_table(
        "mfc_hits",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("member_id", sa.Uuid(), sa.ForeignKey("household_members.id"), nullable=False),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("request_ref", sa.String(), nullable=False),
        sa.Column("reserved_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("member_id", "request_ref", name="uq_mfc_hits_member_request_ref"),
    )
    with op.batch_alter_table("folios") as batch:
        batch.add_column(sa.Column("last_seen_as_of", sa.Date()))
        batch.add_column(sa.Column("last_seen_source", sa.String()))
        batch.add_column(sa.Column("units_check", sa.String(), nullable=False, server_default="not_checked"))
        batch.add_column(sa.Column("units_check_diff", sa.Numeric(14, 3)))
        batch.add_column(sa.Column("units_check_on", sa.Date()))
    if postgres:
        # Alter the partitioned parent so existing partitions receive the column.
        op.add_column("transactions", sa.Column("external_ref", sa.String()))
    else:
        with op.batch_alter_table("transactions") as batch:
            batch.add_column(sa.Column("external_ref", sa.String()))
    op.create_index(
        "uq_transactions_folio_external_ref", "transactions", ["folio_id", "external_ref", "date"],
        unique=True, sqlite_where=sa.text("external_ref IS NOT NULL"),
        postgresql_where=sa.text("external_ref IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_transactions_folio_external_ref", table_name="transactions")
    if op.get_bind().dialect.name == "postgresql":
        op.drop_column("transactions", "external_ref")
    else:
        with op.batch_alter_table("transactions") as batch:
            batch.drop_column("external_ref")
    with op.batch_alter_table("folios") as batch:
        for column in ("units_check_on", "units_check_diff", "units_check", "last_seen_source", "last_seen_as_of"):
            batch.drop_column(column)
    op.drop_table("mfc_hits")
    op.drop_index("uq_source_differences_folio_kind_row_hash", table_name="source_differences")
    op.drop_table("source_differences")
    op.drop_table("folio_sightings")
    op.drop_table("member_coverage")
    op.drop_table("folio_fact_history")
    op.drop_table("folio_facts")
    # PostgreSQL cannot remove enum values; mfcentral remains after downgrade.
