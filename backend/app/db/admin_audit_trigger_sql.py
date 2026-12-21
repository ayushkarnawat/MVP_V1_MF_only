from sqlalchemy.engine import Connection


POSTGRES_FUNCTION = """
CREATE OR REPLACE FUNCTION admin_audit_log_reject_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'admin_audit_log_append_only';
END;
$$ LANGUAGE plpgsql
"""


def install_admin_audit_triggers(connection: Connection, *, table: str = "admin_audit_log") -> None:
    if table not in {"admin_audit_log", "admin_audit_verifications"}:
        raise ValueError("Unsupported append-only table")
    if connection.dialect.name == "postgresql":
        connection.exec_driver_sql(POSTGRES_FUNCTION)
        connection.exec_driver_sql(f"DROP TRIGGER IF EXISTS {table}_append_only ON {table}")
        connection.exec_driver_sql(
            f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION admin_audit_log_reject_change()"
        )
        connection.exec_driver_sql(f"DROP TRIGGER IF EXISTS {table}_no_truncate ON {table}")
        connection.exec_driver_sql(
            f"CREATE TRIGGER {table}_no_truncate BEFORE TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION admin_audit_log_reject_change()"
        )
    elif connection.dialect.name == "sqlite":
        for operation in ("UPDATE", "DELETE"):
            connection.exec_driver_sql(
                f"CREATE TRIGGER IF NOT EXISTS {table}_no_{operation.lower()} "
                f"BEFORE {operation} ON {table} "
                "BEGIN SELECT RAISE(ABORT, 'admin_audit_log_append_only'); END"
            )
