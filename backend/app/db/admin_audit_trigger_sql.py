from sqlalchemy.engine import Connection


POSTGRES_FUNCTION = """
CREATE OR REPLACE FUNCTION admin_audit_log_reject_change() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'admin_audit_log_append_only';
END;
$$ LANGUAGE plpgsql
"""


def install_admin_audit_triggers(connection: Connection) -> None:
    if connection.dialect.name == "postgresql":
        connection.exec_driver_sql(POSTGRES_FUNCTION)
        connection.exec_driver_sql("DROP TRIGGER IF EXISTS admin_audit_log_append_only ON admin_audit_log")
        connection.exec_driver_sql(
            "CREATE TRIGGER admin_audit_log_append_only BEFORE UPDATE OR DELETE ON admin_audit_log "
            "FOR EACH ROW EXECUTE FUNCTION admin_audit_log_reject_change()"
        )
    elif connection.dialect.name == "sqlite":
        for operation in ("UPDATE", "DELETE"):
            connection.exec_driver_sql(
                f"CREATE TRIGGER IF NOT EXISTS admin_audit_log_no_{operation.lower()} "
                f"BEFORE {operation} ON admin_audit_log "
                "BEGIN SELECT RAISE(ABORT, 'admin_audit_log_append_only'); END"
            )
