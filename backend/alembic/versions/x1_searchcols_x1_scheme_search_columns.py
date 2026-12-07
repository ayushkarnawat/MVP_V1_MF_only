"""Add nullable Explore scheme identity and search columns."""
from alembic import op
import sqlalchemy as sa

# NUMBERED AT MERGE
revision = "x1_searchcols"
down_revision = "0071"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("schemes") as batch:
        for name in ("option_kind", "family_key", "search_key"):
            batch.add_column(sa.Column(name, sa.String(), nullable=True))
        batch.create_check_constraint(
            "ck_schemes_option_kind",
            "option_kind IN ('growth', 'idcw_payout', 'idcw_reinvest', 'bonus', 'other')",
        )
        batch.create_index("ix_schemes_option_kind", ["option_kind"])
        batch.create_index("ix_schemes_family_key", ["family_key"])
        batch.create_index("ix_schemes_search_key", ["search_key"],
                           postgresql_ops={"search_key": "text_pattern_ops"})
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        op.create_index("ix_schemes_search_key_trgm", "schemes", ["search_key"],
                        postgresql_using="gin", postgresql_ops={"search_key": "gin_trgm_ops"})


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.drop_index("ix_schemes_search_key_trgm", table_name="schemes")
    with op.batch_alter_table("schemes") as batch:
        for name in ("search_key", "family_key", "option_kind"):
            batch.drop_index(f"ix_schemes_{name}")
        batch.drop_constraint("ck_schemes_option_kind", type_="check")
        for name in ("search_key", "family_key", "option_kind"):
            batch.drop_column(name)
