"""Add the 2027 and 2028 NAV and transaction partitions."""
from alembic import op
from sqlalchemy import text

revision = "0072"
down_revision = "0071"
branch_labels = None
depends_on = None

_TABLES = ("nav_history", "transactions")
_YEARS = (2027, 2028)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    # Prevent inserts between the default-row checks and attaching partitions.
    # Fail cleanly (nothing created, safe to re-run) instead of queueing every NAV and
    # transaction read behind a lock that an open transaction is holding (Opus review, 7 Dec).
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("LOCK TABLE nav_history, transactions IN ACCESS EXCLUSIVE MODE")
    for table in _TABLES:
        count = bind.scalar(text(
            f"SELECT count(*) FROM {table}_default "
            "WHERE date >= '2027-01-01' AND date < '2029-01-01'"))
        if count:
            raise RuntimeError(
                f"Cannot create partitions: {table}_default holds {count} rows dated 2027 or 2028; "
                "manual resolution required")
    for table in _TABLES:
        for year in _YEARS:
            op.execute(
                f"CREATE TABLE IF NOT EXISTS {table}_{year} PARTITION OF {table} "
                f"FOR VALUES FROM ('{year}-01-01') TO ('{year + 1}-01-01')")
    # IF NOT EXISTS silently skips a stray standalone table of the same name; make sure all four
    # are really attached partitions, or fail now instead of at the first 2027 insert.
    for table in _TABLES:
        for year in _YEARS:
            attached = bind.scalar(text(
                "SELECT count(*) FROM pg_inherits i JOIN pg_class c ON c.oid = i.inhrelid "
                "WHERE i.inhparent = to_regclass(:parent) AND c.relname = :child"),
                {"parent": table, "child": f"{table}_{year}"})
            if not attached:
                raise RuntimeError(f"{table}_{year} exists but is not a partition of {table}; manual resolution required")


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return
    # Fail cleanly (nothing created, safe to re-run) instead of queueing every NAV and
    # transaction read behind a lock that an open transaction is holding (Opus review, 7 Dec).
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("LOCK TABLE nav_history, transactions IN ACCESS EXCLUSIVE MODE")
    # Check every partition before dropping any, including on a caught exception.
    for table in _TABLES:
        for year in _YEARS:
            partition = f"{table}_{year}"
            count = bind.scalar(text(f"SELECT count(*) FROM {partition}"))
            if count:
                raise RuntimeError(f"Cannot drop {partition}: holds {count} rows; manual resolution required")
    # Detach before dropping: transaction_imports has a foreign key to the partitioned
    # transactions table, and Postgres clones it onto every partition. A plain DROP TABLE of a
    # partition fails ("other objects depend on it"); DETACH removes only that partition's clone
    # and leaves the parent-level foreign key intact (the partitions are empty, checked above).
    for table in reversed(_TABLES):
        for year in reversed(_YEARS):
            op.execute(f"ALTER TABLE {table} DETACH PARTITION {table}_{year}")
            op.execute(f"DROP TABLE {table}_{year}")
