"""Check that next year's partitions are attached to their parent tables."""
from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session


def missing_partitions(db: Session, today: date) -> list[str]:
    if db.get_bind().dialect.name != "postgresql":
        return []
    missing: list[str] = []
    for parent in ("nav_history", "transactions"):
        partition = f"{parent}_{today.year + 1}"
        present = db.scalar(text(
            "SELECT EXISTS (SELECT 1 FROM pg_inherits i "
            "JOIN pg_class child ON child.oid = i.inhrelid "
            "WHERE i.inhparent = to_regclass(:parent) AND child.relname = :partition)"),
            {"parent": parent, "partition": partition})
        if not present:
            missing.append(partition)
    return missing
