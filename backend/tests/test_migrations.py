import subprocess
import sys
from pathlib import Path

import pytest

HEAD_REVISION = "0111"


def test_pipeline_intakes_0102_upgrade_downgrade(monkeypatch):
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.exc import IntegrityError

    path = Path(__file__).resolve().parents[1] / 'alembic/versions/0102_pipeline_intakes.py'
    assert path.exists()
    spec = importlib.util.spec_from_file_location('pipeline_migration', path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert (migration.revision, migration.down_revision) == ('0102', '0101')
    engine = create_engine('sqlite://')
    with engine.begin() as conn:
        monkeypatch.setattr(migration, 'op', Operations(MigrationContext.configure(conn)))
        migration.upgrade()
        assert 'collector_devices' in inspect(conn).get_table_names()
        insert = "INSERT INTO pipeline_intakes (kind,amc_name,period,source,created_by,status) VALUES ('holdings','Synthetic','2026-11-30','admin_drop','abc',:status)"
        conn.execute(text(insert), {'status': 'open'})
        with pytest.raises(IntegrityError):
            conn.execute(text(insert), {'status': 'ready'})
        conn.execute(text(insert), {'status': 'saved'})
        with pytest.raises(IntegrityError):
            conn.execute(text(insert), {'status': 'invalid'})
        migration.downgrade()
        assert not {'pipeline_intakes', 'collector_devices'} & set(inspect(conn).get_table_names())
    engine.dispose()


def test_migration_adds_seven_rows_and_downgrade_removes_only_them(monkeypatch):
    import importlib.util
    import re
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, text

    root = Path(__file__).resolve().parents[1]

    def load(name):
        spec = importlib.util.spec_from_file_location(name, root / "alembic/versions" / name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    migration = load("0101_january_reminders.py")
    assert (migration.revision, migration.down_revision) == ("0101", "0100")
    previous = load("0098_admin_reminders.py")
    plan = (root.parent / "Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md").read_text(encoding="utf-8")
    appendix = plan.split("## Appendix: reminder text for Task R1-5", 1)[1]
    approved = re.findall(r"\*\*(\d{4}-\d{2}-\d{2})\*\* ([^\n]+)\n\n```text\n(.*?)\n```", appendix, re.S)
    assert len(approved) == 7
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            operations = Operations(MigrationContext.configure(connection))
            monkeypatch.setattr(previous, "op", operations)
            previous.upgrade()
            connection.execute(text("INSERT INTO admin_reminders (key, message, earliest_date, condition_key, recipient) "
                                    "VALUES ('amc-unrelated', 'Keep me', '2027-03-01', 'always', 'team')"))
            before = connection.execute(text("SELECT * FROM admin_reminders ORDER BY key")).all()
            monkeypatch.setattr(migration, "op", operations)
            migration.upgrade()
            rows = connection.execute(text("SELECT key, message, earliest_date, condition_key, recipient, sent_at "
                                           "FROM admin_reminders WHERE key != 'amc-unrelated' AND key LIKE 'amc-%' ORDER BY key")).all()
            assert rows == [(f"amc-{day}", f"{subject}\n{body}\n", day, "always", "team", None)
                            for day, subject, body in approved]
            migration.downgrade()
            assert connection.execute(text("SELECT * FROM admin_reminders ORDER BY key")).all() == before
    finally:
        engine.dispose()


DEBT_P1_COLUMNS = {"rating_raw", "rating_bucket", "ytm", "maturity_date", "instrument_kind"}
DEBT_P1_METRICS = (
    "portfolio_ytm", "modified_duration", "macaulay_duration", "average_maturity",
    "prc_rate_class", "prc_credit_class", "riskometer",
)


@pytest.fixture
def debt_p1_db(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, text

    path = tmp_path / "debt-p1.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    result = _alembic("upgrade", "0069")
    assert result.returncode == 0, result.stderr
    engine = create_engine(f"sqlite:///{path}")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO schemes (id, name, amc_name, sebi_category) "
                          "VALUES (:id, 'Synthetic Fund', 'Synthetic AMC', 'Debt')"),
                     {"id": "1" * 32})
        conn.execute(text("INSERT INTO disclosure_batches "
                          "(id, scheme_id, as_of_date, amc_name, status) "
                          "VALUES (:id, :scheme, '2026-09-30', 'Synthetic AMC', 'written')"),
                     {"id": "2" * 32, "scheme": "1" * 32})
        conn.execute(text("INSERT INTO scheme_holdings "
                          "(id, batch_id, instrument_name, sector_raw, asset_type, market_value, pct_to_nav) "
                          "VALUES (:id, :batch, 'Synthetic Bond', 'CRISIL AAA', 'debt', 100, 100)"),
                     {"id": "3" * 32, "batch": "2" * 32})
        for metric in ("pe", "pb"):
            _debt_p1_insert_metric(conn, metric, "harmonic")
    result = _alembic("upgrade", "head")
    assert result.returncode == 0, result.stderr
    try:
        yield engine
    finally:
        engine.dispose()



@pytest.fixture
def debt_p3_database(monkeypatch):
    import importlib.util

    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import Column, MetaData, Table, Uuid, create_engine, text

    path = BACKEND_DIR / "alembic/versions/0071_debt_p3_peer_stats_class_log.py"
    spec = importlib.util.spec_from_file_location("debt_p3_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.revision == "0071"
    assert migration.down_revision == "0070"
    assert "NUMBERED AT MERGE" not in path.read_text(encoding="utf-8")
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            connection.execute(text("PRAGMA foreign_keys=ON"))
            Table("schemes", MetaData(), Column("id", Uuid, primary_key=True)).create(connection)
            connection.execute(text("CREATE TABLE debt_p3_sentinel (value TEXT)"))
            connection.execute(text("INSERT INTO debt_p3_sentinel VALUES ('preserved')"))
            monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
            yield connection, migration
    finally:
        engine.dispose()


def _debt_p1_insert_metric(conn, metric, method):
    import uuid
    from sqlalchemy import text

    conn.execute(text("INSERT INTO scheme_reported_valuation "
                      "(id, scheme_id, reference_period, metric, value, basis, method, source_file, page, parsed_at) "
                      "VALUES (:id, :scheme, '2026-09-30', :metric, '6.4200', 'not_stated', "
                      ":method, 'synthetic.xlsx', 0, '2026-10-01 00:00:00')"),
                 {"id": uuid.uuid4().hex, "scheme": "1" * 32, "metric": metric, "method": method})


class Test_debt_p1:
    def test_upgrade_adds_five_nullable_columns_and_keeps_rows(self, debt_p1_db):
        from sqlalchemy import inspect, text
        from app.models.reference import SchemeHolding, SchemeReportedValuation

        columns = {c["name"]: c for c in inspect(debt_p1_db).get_columns("scheme_holdings")}
        for name in DEBT_P1_COLUMNS:
            assert name in columns
            assert columns[name]["nullable"] is True
            assert str(columns[name]["type"]) == str(SchemeHolding.__table__.c[name].type)
        assert (columns["ytm"]["type"].precision, columns["ytm"]["type"].scale) == (8, 4)
        with debt_p1_db.connect() as conn:
            row = conn.execute(text("SELECT * FROM scheme_holdings")).mappings().one()
            assert row["sector_raw"] == "CRISIL AAA"
            assert all(row[name] is None for name in DEBT_P1_COLUMNS)
        model_checks = {c.name: str(c.sqltext) for c in SchemeReportedValuation.__table__.constraints
                        if hasattr(c, "sqltext")}
        assert {c["name"]: c["sqltext"] for c in inspect(debt_p1_db).get_check_constraints(
            "scheme_reported_valuation")} == model_checks

    def test_old_pe_pb_rows_still_insert_and_read(self, debt_p1_db):
        from sqlalchemy import text

        with debt_p1_db.begin() as conn:
            assert conn.execute(text("SELECT metric FROM scheme_reported_valuation ORDER BY metric")).scalars().all() == ["pb", "pe"]
            conn.execute(text("DELETE FROM scheme_reported_valuation"))
            for metric in ("pe", "pb"):
                _debt_p1_insert_metric(conn, metric, "weighted_average")
            assert conn.execute(text("SELECT count(*) FROM scheme_reported_valuation")).scalar_one() == 2

    @pytest.mark.parametrize("metric", DEBT_P1_METRICS)
    @pytest.mark.parametrize("method", ("file_footer", "factsheet", "computed"))
    def test_debt_metric_row_inserts_with_method_file_footer(self, debt_p1_db, metric, method):
        from decimal import Decimal
        from sqlalchemy import select
        from app.models.reference import SchemeReportedValuation

        table = SchemeReportedValuation.__table__
        with debt_p1_db.begin() as conn:
            _debt_p1_insert_metric(conn, metric, method)
            row = conn.execute(select(table).where(table.c.metric == metric)).one()
            assert (row.value, row.basis, row.method, row.page) == (Decimal("6.4200"), "not_stated", method, 0)

    def test_unknown_metric_still_rejected(self, debt_p1_db):
        from sqlalchemy.exc import IntegrityError

        with debt_p1_db.begin() as conn:
            with pytest.raises(IntegrityError), conn.begin_nested():
                _debt_p1_insert_metric(conn, "unknown_metric", "file_footer")
            with pytest.raises(IntegrityError), conn.begin_nested():
                _debt_p1_insert_metric(conn, "portfolio_ytm", "unknown_method")

    def test_downgrade_removes_columns(self, debt_p1_db):
        from sqlalchemy import inspect, text

        result = _alembic("downgrade", "0069")
        assert result.returncode == 0, result.stderr
        assert not DEBT_P1_COLUMNS & {c["name"] for c in inspect(debt_p1_db).get_columns("scheme_holdings")}
        with debt_p1_db.begin() as conn:
            assert conn.execute(text("SELECT sector_raw FROM scheme_holdings")).scalar_one() == "CRISIL AAA"
            assert conn.execute(text("SELECT count(*) FROM scheme_reported_valuation")).scalar_one() == 2
            from sqlalchemy.exc import IntegrityError
            with pytest.raises(IntegrityError), conn.begin_nested():
                _debt_p1_insert_metric(conn, "portfolio_ytm", "file_footer")
        result = _alembic("upgrade", "head")
        assert result.returncode == 0, result.stderr


def test_debt_p3_tables_created_and_old_rows_untouched(debt_p3_database):
    from datetime import date
    from decimal import Decimal

    from sqlalchemy import inspect, select, text
    from sqlalchemy.exc import IntegrityError
    from app.models.reference import DebtPeerStats, FundClassLog

    connection, migration = debt_p3_database
    before = connection.execute(text("SELECT type,name,sql FROM sqlite_master ORDER BY type,name")).all()
    migration.upgrade()
    inspector = inspect(connection)
    assert set(inspector.get_table_names()) == {
        "schemes", "debt_p3_sentinel", "debt_peer_stats", "fund_class_log",
    }
    for model in (DebtPeerStats, FundClassLog):
        table = model.__table__
        columns = {c["name"]: c for c in inspector.get_columns(table.name)}
        assert set(columns) == set(table.columns.keys())
        for column in table.columns:
            assert columns[column.name]["nullable"] == column.nullable
            assert str(columns[column.name]["type"]) == str(column.type.compile(connection.dialect))
        assert inspector.get_pk_constraint(table.name)["constrained_columns"] == list(table.primary_key.columns.keys())
    assert inspector.get_pk_constraint("debt_peer_stats")["constrained_columns"] == [
        "debt_type", "plan_type", "metric",
    ]
    assert inspector.get_foreign_keys("fund_class_log")[0]["referred_table"] == "schemes"
    seen_at = {c["name"]: c for c in inspector.get_columns("fund_class_log")}["seen_at"]
    assert seen_at["nullable"] is True
    assert FundClassLog.__table__.c.seen_at.type.timezone is True
    assert [i["column_names"] for i in inspector.get_indexes("fund_class_log")] == [["scheme_id", "seen_on"]]
    table = DebtPeerStats.__table__
    row = dict(debt_type="GILT", plan_type="direct", metric="volatility",
               p33=Decimal("1.123456"), p67=Decimal("2.654321"), funds=6, as_of=date(2026, 11, 30))
    connection.execute(table.insert().values(**row))
    stored = connection.execute(select(table)).one()
    assert stored.p33 == row["p33"] and stored.p67 == row["p67"]
    with pytest.raises(IntegrityError), connection.begin_nested():
        connection.execute(table.insert().values(**row))
    migration.downgrade()
    assert connection.execute(text("SELECT type,name,sql FROM sqlite_master ORDER BY type,name")).all() == before
    assert connection.execute(text("SELECT value FROM debt_p3_sentinel")).scalar_one() == "preserved"


def test_class_log_requires_scheme(debt_p3_database):
    import uuid
    from datetime import date

    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError
    from app.models.reference import FundClassLog

    connection, migration = debt_p3_database
    migration.upgrade()
    table = FundClassLog.__table__
    scheme_id = uuid.uuid4()
    row = dict(asset_class="DEBT", debt_type=None, tax_class="specified_mf",
               source="category", seen_on=date(2026, 11, 30))
    for missing in (None, scheme_id):
        with pytest.raises(IntegrityError), connection.begin_nested():
            connection.execute(table.insert().values(scheme_id=missing, **row))
    connection.execute(text("INSERT INTO schemes (id) VALUES (:id)"), {"id": scheme_id.hex})
    connection.execute(table.insert().values(scheme_id=scheme_id, **row))
    stored = connection.execute(table.select()).one()
    assert isinstance(stored.id, uuid.UUID)
    assert stored.scheme_id == scheme_id and stored.debt_type is None


def test_mf_migrations_form_single_numbered_chain():
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    config = Config(str(BACKEND_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(config)
    assert script.get_heads() == [HEAD_REVISION]
    for number in range(55, 72):
        revision = script.get_revision(f"{number:04d}")
        assert revision.down_revision == f"{number - 1:04d}"
        assert revision.dependencies is None


def test_p2_b2_migration_is_additive_on_sqlite(monkeypatch):
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text

    path = Path(__file__).resolve().parents[1] / "alembic/versions/0068_vault.py"
    spec = importlib.util.spec_from_file_location("vault_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.down_revision == "0067"
    assert 'NUMBERED AT MERGE' not in path.read_text(encoding="utf-8")
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE users (id CHAR(32) PRIMARY KEY, legacy TEXT)"))
        connection.execute(text("INSERT INTO users VALUES ('invented', 'kept')"))
        before = connection.execute(text("PRAGMA table_info(users)")).all()
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
        migration.upgrade()
        expected = {"vault_documents", "statement_requests", "statement_inboxes", "statement_inbox_items", "statement_passwords"}
        assert set(inspect(connection).get_table_names()) == {"users"} | expected
        assert connection.execute(text("PRAGMA table_info(users)")).all() == before
        assert connection.execute(text("SELECT legacy FROM users")).scalar_one() == "kept"
        assert "stored_object_id" in {c["name"] for c in inspect(connection).get_columns("vault_documents")}
        inbox_columns = {c["name"] for c in inspect(connection).get_columns("statement_inbox_items")}
        assert "name_enc" in inbox_columns
        assert not any("pan" in name.lower() for name in inbox_columns)
        migration.downgrade()
        assert inspect(connection).get_table_names() == ["users"]
    engine.dispose()


def test_p1_c3_migration_is_additive_on_sqlite(tmp_path, monkeypatch):
    import sqlite3
    import uuid

    path = tmp_path / "contacts.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0061")
    assert up.returncode == 0, up.stderr
    added = {
        "arn_directory": {"address", "city", "pin", "phone", "email", "valid_till", "euin", "details_checked_at"},
        "users": {"contact_suggestions_dismissed"},
    }
    new_tables = {"contacts", "intermediary_register", "escalation_directory"}
    with sqlite3.connect(path) as conn:
        before = {
            table: {r[1]: r for r in conn.execute(f"PRAGMA table_info({table})")}
            for table in added
        }
        old_tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        conn.execute(
            "INSERT INTO arn_directory(arn_code, distributor_name, status) VALUES(?, ?, ?)",
            ("ARN-112233", "Alpha Services", "active"),
        )
    up = _alembic("upgrade", "0062")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert tables == old_tables | new_tables
        for table, old_columns in before.items():
            after = {r[1]: r for r in conn.execute(f"PRAGMA table_info({table})")}
            assert set(after) == set(old_columns) | added[table]
            for name, old in old_columns.items():
                assert after[name] == old
            assert all(after[name][3] == 0 for name in added[table])
        assert conn.execute("SELECT distributor_name, phone, email FROM arn_directory").fetchone() == (
            "Alpha Services", None, None,
        )
        columns = {r[1]: r for r in conn.execute("PRAGMA table_info(contacts)")}
        for field in ("phone", "whatsapp", "email", "grievance_email"):
            assert field not in columns
            assert columns[f"{field}_encrypted"][3] == 0
            assert columns[f"{field}_hash"][3] == 0
        assert columns["household_member_id"][3] == 0
        assert columns["source"][4] == "'manual'"
        indexes = {r[1] for r in conn.execute("PRAGMA index_list(contacts)")}
        assert "ix_contacts_user_id_deleted_at" in indexes
        assert [r[2] for r in conn.execute("PRAGMA index_info(ix_contacts_user_id_deleted_at)")] == ["user_id", "deleted_at"]
        fks = {r[3]: (r[2], r[4]) for r in conn.execute("PRAGMA foreign_key_list(contacts)")}
        assert fks == {
            "user_id": ("users", "id"), "household_member_id": ("household_members", "id"),
            "escalation_id": ("escalation_directory", "id"),
        }
        pk = [r[1] for r in conn.execute("PRAGMA table_info(intermediary_register)") if r[5]]
        assert pk == ["reg_no"]
        values = (uuid.uuid4().hex, "amc", "Alpha Mutual Fund", "Alpha Mutual Fund", "https://alpha.example/grievance")
        conn.execute("INSERT INTO escalation_directory(id, kind, ref_key, name, source_url) VALUES(?, ?, ?, ?, ?)", values)
        assert conn.execute("SELECT status FROM escalation_directory").fetchone() == ("draft",)
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO escalation_directory(id, kind, ref_key, name, source_url) VALUES(?, ?, ?, ?, ?)",
                (uuid.uuid4().hex, *values[1:]),
            )
    down = _alembic("downgrade", "0061")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert tables == old_tables
        for table, old_columns in before.items():
            assert {r[1]: r for r in conn.execute(f"PRAGMA table_info({table})")} == old_columns
        assert conn.execute("SELECT distributor_name FROM arn_directory").fetchone() == ("Alpha Services",)
    again = _alembic("upgrade", "0062")
    assert again.returncode == 0, again.stderr


def test_admin_modules_migration_adds_five_tables_and_roundtrips(monkeypatch):
    import importlib.util

    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text
    from app.db.base import Base
    from app.models.admin_modules import AdminNote, ContentVersion, PrivacyRequest, EmailEvent, SiteBanner

    path = Path(__file__).resolve().parents[1] / "alembic/versions/0064_admin_modules.py"
    spec = importlib.util.spec_from_file_location("admin_modules_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.revision == "0064"
    assert migration.down_revision == "0063"
    assert 'NUMBERED AT MERGE' not in path.read_text(encoding="utf-8")
    models = (AdminNote, ContentVersion, PrivacyRequest, EmailEvent, SiteBanner)
    names = {model.__tablename__ for model in models}
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            connection.execute(text("PRAGMA foreign_keys=ON"))
            Base.metadata.create_all(connection, tables=[t for t in Base.metadata.sorted_tables if t.name not in names])
            connection.execute(text("CREATE TABLE ad2_sentinel (value TEXT)"))
            connection.execute(text("INSERT INTO ad2_sentinel VALUES ('preserved')"))
            before = connection.execute(text("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name")).fetchall()
            monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
            migration.upgrade()
            after = connection.execute(text("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name")).fetchall()
            assert set(before) <= set(after)
            assert {r[1] for r in after if r[0] == "table"} - {r[1] for r in before if r[0] == "table"} == names
            inspector = inspect(connection)
            for model in models:
                table = model.__table__
                actual = {c["name"]: c for c in inspector.get_columns(table.name)}
                assert set(actual) == set(table.columns.keys())
                for column in table.columns:
                    assert actual[column.name]["nullable"] == column.nullable
                    assert str(actual[column.name]["type"]) == str(column.type.compile(engine.dialect))
                assert {c["sqltext"] for c in inspector.get_check_constraints(table.name)} == {
                    str(c.sqltext).replace(",'mira_explainer'", "") for c in table.constraints if hasattr(c, "sqltext")}
                assert {tuple(c["column_names"]) for c in inspector.get_unique_constraints(table.name)} == {
                    tuple(c.columns.keys()) for c in table.constraints if c.__class__.__name__ == "UniqueConstraint"}
                assert {(tuple(f["constrained_columns"]), f["referred_table"], tuple(f["referred_columns"]))
                        for f in inspector.get_foreign_keys(table.name)} == {
                    ((f.parent.name,), f.column.table.name, (f.column.name,)) for f in table.foreign_keys}
            migration.downgrade()
            assert connection.execute(text("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name")).fetchall() == before
            assert connection.execute(text("SELECT value FROM ad2_sentinel")).scalar_one() == "preserved"
    finally:
        engine.dispose()


def test_admin_migration_adds_only_new_tables(tmp_path, monkeypatch):
    import sqlite3

    path = tmp_path / "admin-core.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    baseline = _alembic("upgrade", "0059")
    assert baseline.returncode == 0, baseline.stderr
    with sqlite3.connect(path) as connection:
        before = connection.execute(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
        ).fetchall()
        connection.execute("CREATE TABLE admin_migration_sentinel (value TEXT)")
        connection.execute("INSERT INTO admin_migration_sentinel VALUES ('preserved')")
    up = _alembic("upgrade", "0060")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as connection:
        after = connection.execute(
            "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
        ).fetchall()
        assert set(before) <= set(after)
        assert connection.execute("SELECT value FROM admin_migration_sentinel").fetchone() == ("preserved",)
        assert {row[1] for row in after if row[0] == "table"} - {row[1] for row in before if row[0] == "table"} == {
            "admin_users", "admin_sessions", "admin_audit_log", "job_registry", "job_executions", "admin_migration_sentinel"
        }
        columns = {row[1] for row in connection.execute("PRAGMA table_info(admin_users)")}
        assert not any(name.startswith("totp_") or name in {"last_totp_step", "recovery_code_hashes"} for name in columns)
        registry_columns = {row[1]: row for row in connection.execute("PRAGMA table_info(job_registry)")}
        assert registry_columns["created_at"][3] == 1
        assert registry_columns["created_at"][4] is not None
        connection.execute("INSERT INTO admin_audit_log (actor_label,action,target,reason,at,prev_hash,hash) "
                           "VALUES ('system','test.created','test','Test','2026-12-01','genesis','test')")
        for statement in ("UPDATE admin_audit_log SET reason='changed'", "DELETE FROM admin_audit_log"):
            with pytest.raises(sqlite3.IntegrityError, match="admin_audit_log_append_only"):
                connection.execute(statement)
    down = _alembic("downgrade", "0059")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT value FROM admin_migration_sentinel").fetchone() == ("preserved",)
        assert not connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN "
                                      "('admin_users','admin_sessions','admin_audit_log','job_registry','job_executions')").fetchall()


def test_admin_registry_creation_timestamp_server_default_and_not_null(monkeypatch):
    import importlib.util

    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.exc import IntegrityError

    path = Path(__file__).resolve().parents[1] / "alembic/versions/0060_admin_core.py"
    spec = importlib.util.spec_from_file_location("admin_registry_timestamp_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE timestamp_sentinel (value TEXT)"))
            connection.execute(text("INSERT INTO timestamp_sentinel VALUES ('preserved')"))
            monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
            migration.upgrade()
            columns = {column["name"]: column for column in inspect(connection).get_columns("job_registry")}
            assert columns["created_at"]["nullable"] is False
            assert columns["created_at"]["default"] is not None
            connection.execute(text('INSERT INTO job_registry(name,"group",display_name,schedule,owner,expected_minutes,late_after_minutes) '
                                    "VALUES ('test','test','Test','0 6 * * *','ops',5,15)"))
            assert connection.execute(text("SELECT created_at FROM job_registry WHERE name='test'")).scalar_one() is not None
            with pytest.raises(IntegrityError):
                with connection.begin_nested():
                    connection.execute(text('INSERT INTO job_registry(name,"group",display_name,schedule,owner,expected_minutes,late_after_minutes,created_at) '
                                            "VALUES ('null-test','test','Test','0 6 * * *','ops',5,15,NULL)"))
            migration.downgrade()
            assert connection.execute(text("SELECT value FROM timestamp_sentinel")).scalar_one() == "preserved"
    finally:
        engine.dispose()


def test_p1_0b_migration_is_additive_on_sqlite(tmp_path, monkeypatch):
    import sqlite3

    path = tmp_path / "source-layer.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    tables = ("imports", "folios", "transactions", "transaction_imports")
    new_tables = {"folio_facts", "folio_fact_history", "member_coverage", "folio_sightings",
                  "source_differences", "mfc_hits"}
    base = _alembic("upgrade", "0058")
    assert base.returncode == 0, base.stderr
    with sqlite3.connect(path) as conn:
        before = {table: {r[1]: r for r in conn.execute(f"PRAGMA table_info({table})")} for table in tables}
    upgraded = _alembic("upgrade", "0059")
    assert upgraded.returncode == 0, upgraded.stderr
    with sqlite3.connect(path) as conn:
        after = {table: {r[1]: r for r in conn.execute(f"PRAGMA table_info({table})")} for table in tables}
        for table, columns in before.items():
            for name, column in columns.items():
                assert name in after[table]
                assert after[table][name][2:4] == column[2:4]
            for name in after[table].keys() - columns.keys():
                column = after[table][name]
                assert column[3] == 0 or column[4] is not None
        assert set(after["folios"]) - set(before["folios"]) == {
            "last_seen_as_of", "last_seen_source", "units_check", "units_check_diff", "units_check_on",
        }
        assert set(after["transactions"]) - set(before["transactions"]) == {"external_ref"}
        found = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert new_tables <= found
        index = conn.execute("SELECT sql FROM sqlite_master WHERE name='uq_transactions_folio_external_ref'").fetchone()
        assert index and "UNIQUE" in index[0] and "external_ref IS NOT NULL" in index[0]
        assert "date" in index[0]
    down = _alembic("downgrade", "0058")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        found = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert new_tables.isdisjoint(found)
        for table, columns in before.items():
            assert {r[1]: r for r in conn.execute(f"PRAGMA table_info({table})")} == columns


def test_0045_is_in_the_chain_and_sqlite_upgrade_then_downgrade_to_0043(tmp_path, monkeypatch):
    path = tmp_path / "benchmark-index-0045.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")

    heads = _alembic("heads")
    assert heads.returncode == 0, heads.stderr
    assert heads.stdout.strip() == f"{HEAD_REVISION} (head)"

    up = _alembic("upgrade", "head")
    assert up.returncode == 0, up.stderr
    down = _alembic("downgrade", "0043")
    assert down.returncode == 0, down.stderr




def test_0045_is_in_the_chain_and_sqlite_upgrade_then_downgrade_to_0043_contacts_lane(tmp_path, monkeypatch):
    path = tmp_path / "benchmark-index-0045.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")

    heads = _alembic("heads")
    assert heads.returncode == 0, heads.stderr
    assert heads.stdout.strip() == f"{HEAD_REVISION} (head)"

    up = _alembic("upgrade", "head")
    assert up.returncode == 0, up.stderr
    down = _alembic("downgrade", "0043")
    assert down.returncode == 0, down.stderr


def test_0046_job_runs_table_roundtrip(tmp_path, monkeypatch):
    import sqlite3

    path = tmp_path / "job-runs-0046.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "head")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        columns = {r[1]: r for r in conn.execute("PRAGMA table_info(job_runs)")}
        assert set(columns) == {"job_name", "last_success_at"}
        assert columns["job_name"][5] == 1  # primary key
        assert columns["last_success_at"][3] == 1  # NOT NULL
    down = _alembic("downgrade", "0044")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "job_runs" not in tables and "news_items" in tables
    again = _alembic("upgrade", "head")
    assert again.returncode == 0, again.stderr


def test_0044_news_items_table_and_nse_symbol_column_roundtrip(tmp_path, monkeypatch):
    """0044 chains after 0045 (0043 -> 0045 -> 0044); alembic follows
    down_revision, not file order, so the head is 0044 even though 0045's
    file sorts first alphabetically."""
    import sqlite3

    from alembic.config import Config
    from alembic.script import ScriptDirectory

    path = tmp_path / "news-0044.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    script = ScriptDirectory.from_config(cfg)
    assert script.get_revision("0044").down_revision == "0045"
    assert script.get_revision("0045").down_revision == "0043"

    up = _alembic("upgrade", "head")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        columns = {r[1]: r for r in conn.execute("PRAGMA table_info(news_items)")}
        assert set(columns) == {
            "id", "source", "title", "url", "published_at", "ingested_at",
            "language", "entity_tags", "tier",
        }
        assert columns["id"][5] == 1  # primary key
        for not_null_col in ("source", "title", "url", "published_at", "ingested_at", "language", "entity_tags", "tier"):
            assert columns[not_null_col][3] == 1, not_null_col
        indexes = {r[1] for r in conn.execute("PRAGMA index_list(news_items)")}
        assert "ix_news_items_published_at" in indexes
        table_sql = conn.execute("SELECT sql FROM sqlite_master WHERE name='news_items'").fetchone()[0]
        assert "uq_news_items_url" in table_sql
        assert "CHECK" in table_sql.upper() and "tier" in table_sql

        stock_master_columns = {r[1] for r in conn.execute("PRAGMA table_info(stock_master)")}
        assert "nse_symbol" in stock_master_columns

    down = _alembic("downgrade", "0045")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "news_items" not in tables
        stock_master_columns = {r[1] for r in conn.execute("PRAGMA table_info(stock_master)")}
        assert "nse_symbol" not in stock_master_columns

    down_further = _alembic("downgrade", "0043")
    assert down_further.returncode == 0, down_further.stderr

    up_again = _alembic("upgrade", "head")
    assert up_again.returncode == 0, up_again.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "news_items" in tables


def test_0043_unique_top_level_name_roundtrip(tmp_path, monkeypatch):
    import sqlite3
    import uuid

    path = tmp_path / "unique-scenarios.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0043")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        parents = [row[0] for row in conn.execute("SELECT id FROM scenarios WHERE parent_scenario_id IS NULL LIMIT 2")]
        name = conn.execute("SELECT name FROM scenarios WHERE id=?", (parents[0],)).fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO scenarios(id,name,description) VALUES(?,?, 'duplicate')", (uuid.uuid4().hex, name))
        for parent in parents:
            conn.execute("INSERT INTO scenarios(id,name,description,parent_scenario_id) VALUES(?,?,'phase',?)", (uuid.uuid4().hex, name, parent))
        sql = conn.execute("SELECT sql FROM sqlite_master WHERE name='uq_scenarios_top_level_name'").fetchone()[0]
        assert "UNIQUE" in sql and "WHERE parent_scenario_id IS NULL" in sql
    down = _alembic("downgrade", "0042")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        assert not conn.execute("SELECT name FROM sqlite_master WHERE name='uq_scenarios_top_level_name'").fetchall()
        conn.execute("INSERT INTO scenarios(id,name,description) VALUES(?,?, 'allowed after downgrade')", (uuid.uuid4().hex, name))


def test_0043_refuses_to_run_while_duplicates_exist(tmp_path, monkeypatch):
    import sqlite3
    import uuid

    path = tmp_path / "duplicate-scenarios.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0042")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        name = conn.execute("SELECT name FROM scenarios WHERE parent_scenario_id IS NULL LIMIT 1").fetchone()[0]
        conn.execute("INSERT INTO scenarios(id,name,description) VALUES(?,?, 'duplicate')", (uuid.uuid4().hex, name))
    up = _alembic("upgrade", "0043")
    assert up.returncode != 0
    assert "Duplicate top-level scenario names exist; run scripts/dedupe_scenarios.py --apply first" in up.stderr
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0042"
        assert not conn.execute("SELECT name FROM sqlite_master WHERE name='uq_scenarios_top_level_name'").fetchall()


@pytest.mark.postgres
def test_0043_postgres_unique_top_level_name_roundtrip(monkeypatch):
    import os
    import uuid

    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    import psycopg2

    monkeypatch.setenv("DATABASE_URL", url)
    up = _alembic("upgrade", "head")
    assert up.returncode == 0, up.stderr
    ids = [str(uuid.uuid4()) for _ in range(4)]
    name = f"0043 roundtrip {ids[0]}"
    conn = psycopg2.connect(url.replace("postgresql+psycopg2://", "postgresql://"))
    try:
        with conn.cursor() as cur:
            for index in range(2):
                cur.execute("INSERT INTO scenarios(id,name,description) VALUES(%s,%s,'test')", (ids[index], f"{name} {index}"))
            cur.execute("SAVEPOINT duplicate_name")
            with pytest.raises(psycopg2.IntegrityError):
                cur.execute("INSERT INTO scenarios(id,name,description) VALUES(%s,%s,'duplicate')", (str(uuid.uuid4()), f"{name} 0"))
            cur.execute("ROLLBACK TO SAVEPOINT duplicate_name")
            for index in range(2):
                cur.execute("INSERT INTO scenarios(id,name,description,parent_scenario_id) VALUES(%s,%s,'phase',%s)", (ids[index + 2], name, ids[index]))
            cur.execute("SELECT indexdef FROM pg_indexes WHERE indexname='uq_scenarios_top_level_name'")
            definition = cur.fetchone()[0]
            assert "UNIQUE" in definition and "parent_scenario_id IS NULL" in definition
        conn.commit()
    finally:
        conn.rollback()
        with conn.cursor() as cur:
            cur.execute("DELETE FROM scenarios WHERE id IN (%s,%s)", tuple(ids[2:]))
            cur.execute("DELETE FROM scenarios WHERE id IN (%s,%s)", tuple(ids[:2]))
        conn.commit()
        conn.close()
    down = _alembic("downgrade", "0042")
    assert down.returncode == 0, down.stderr
    conn = psycopg2.connect(url.replace("postgresql+psycopg2://", "postgresql://"))
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_indexes WHERE indexname='uq_scenarios_top_level_name'")
            assert cur.fetchone() is None
    finally:
        conn.close()
    assert _alembic("upgrade", "head").returncode == 0


def test_0042_us_iran_phase_dates_roundtrip(tmp_path, monkeypatch):
    import sqlite3
    import uuid

    path = tmp_path / "phase-dates.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0041")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        parent = conn.execute("SELECT id FROM scenarios WHERE name='US-Iran war (2026)'").fetchone()[0]
        before = conn.execute("SELECT start_date,end_date,is_ongoing FROM scenarios WHERE id=?", (parent,)).fetchone()
        duplicate = uuid.uuid4().hex
        conn.execute("INSERT INTO scenarios(id,name,description,start_date,end_date,parent_scenario_id) VALUES(?, 'US-Iran war -- Shock', 'duplicate', '2026-02-28', '2026-04-02', ?)", (duplicate, parent))
        top_level = uuid.uuid4().hex
        conn.execute("INSERT INTO scenarios(id,name,description,end_date) VALUES(?, 'US-Iran war -- Partial recovery', 'not a phase', '2026-01-01')", (top_level,))
        top_shock = uuid.uuid4().hex
        conn.execute("INSERT INTO scenarios(id,name,description,end_date) VALUES(?, 'US-Iran war -- Shock', 'not a phase', '2026-01-02')", (top_shock,))
    up = _alembic("upgrade", "0042")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        assert {row[0] for row in conn.execute("SELECT end_date FROM scenarios WHERE name='US-Iran war -- Shock' AND parent_scenario_id IS NOT NULL")} == {"2026-04-01"}
        assert conn.execute("SELECT end_date FROM scenarios WHERE name='US-Iran war -- Partial recovery' AND parent_scenario_id IS NOT NULL").fetchone()[0] == "2026-07-07"
        assert conn.execute("SELECT start_date,end_date FROM scenarios WHERE name='US-Iran war -- Relapse'").fetchone() == ("2026-07-08", None)
        assert conn.execute("SELECT start_date,end_date,is_ongoing FROM scenarios WHERE id=?", (parent,)).fetchone() == before
        assert conn.execute("SELECT end_date FROM scenarios WHERE id=?", (top_level,)).fetchone()[0] == "2026-01-01"
        assert conn.execute("SELECT end_date FROM scenarios WHERE id=?", (top_shock,)).fetchone()[0] == "2026-01-02"
    down = _alembic("downgrade", "0041")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        assert {row[0] for row in conn.execute("SELECT end_date FROM scenarios WHERE name='US-Iran war -- Shock' AND parent_scenario_id IS NOT NULL")} == {"2026-04-02"}
        assert conn.execute("SELECT end_date FROM scenarios WHERE name='US-Iran war -- Partial recovery' AND parent_scenario_id IS NOT NULL").fetchone()[0] == "2026-07-08"
        assert conn.execute("SELECT end_date FROM scenarios WHERE id=?", (top_level,)).fetchone()[0] == "2026-01-01"
        assert conn.execute("SELECT end_date FROM scenarios WHERE id=?", (top_shock,)).fetchone()[0] == "2026-01-02"


def test_phases_of_every_scenario_never_overlap_after_0042(tmp_path, monkeypatch):
    import sqlite3
    from datetime import date, timedelta

    path = tmp_path / "non-overlapping-phases.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0042")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        parents = conn.execute("SELECT DISTINCT parent_scenario_id FROM scenarios WHERE parent_scenario_id IS NOT NULL").fetchall()
        assert parents
        for (parent,) in parents:
            phases = conn.execute("SELECT start_date,end_date FROM scenarios WHERE parent_scenario_id=? ORDER BY phase_order", (parent,)).fetchall()
            for previous, following in zip(phases, phases[1:]):
                assert previous[1] is not None
                assert date.fromisoformat(previous[1]) + timedelta(days=1) == date.fromisoformat(following[0])  # contiguous, no shared day


def test_0036_0037_scenarios_seed_roundtrip(tmp_path, monkeypatch):
    import json
    import sqlite3

    path = tmp_path / "scenarios.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0037")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT count(*) FROM scenarios").fetchone()[0] == 34
        assert conn.execute("SELECT count(*) FROM scenarios WHERE parent_scenario_id IS NULL").fetchone()[0] == 31
        assert conn.execute("SELECT count(*) FROM scenarios WHERE display_rank IS NOT NULL").fetchone()[0] == 8
        assert conn.execute("SELECT count(*) FROM scenario_hypothetical_assumptions").fetchone()[0] == 45
        frozen = conn.execute("SELECT had_redemption_freeze_schemes FROM scenarios WHERE had_redemption_freeze_schemes IS NOT NULL").fetchone()[0]
        assert len(json.loads(frozen)) == 6
    down = _alembic("downgrade", "0036")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT count(*) FROM scenarios").fetchone()[0] == 0
    down = _alembic("downgrade", "0035")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "scenarios" not in tables

BACKEND_DIR = Path(__file__).resolve().parent.parent


def test_0040_market_cap_schema_roundtrip(tmp_path, monkeypatch):
    import sqlite3
    path = tmp_path / "market-cap.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0040")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        columns = {r[1] for r in conn.execute("PRAGMA table_info(market_cap_classifications)")}
        assert columns == {"id", "isin", "rank", "bucket", "effective_date", "source_period"}
        assert not list(conn.execute("PRAGMA foreign_key_list(market_cap_classifications)"))
        conn.execute("INSERT INTO market_cap_classifications VALUES ('one','INE002A01018',1,'LARGE','2026-07-01','2026-06-30')")
        import pytest
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO market_cap_classifications VALUES ('two','INE002A01018',2,'MID','2026-07-01','2026-06-30')")
    down = _alembic("downgrade", "0039")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        assert not conn.execute("SELECT name FROM sqlite_master WHERE name='market_cap_classifications'").fetchall()


def test_0039_disclosure_schema_roundtrip(tmp_path, monkeypatch):
    import sqlite3

    path = tmp_path / "disclosure.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0039")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"disclosure_batches", "scheme_holdings"} <= tables
        columns = {r[1]: r for r in conn.execute("PRAGMA table_info(scheme_holdings)")}
        assert columns["asset_type"][3] == 1
        indexes = list(conn.execute("PRAGMA index_list(disclosure_batches)"))
        assert any(r[2] and [c[2] for c in conn.execute(f'PRAGMA index_info("{r[1]}")')]
                   == ["scheme_id", "as_of_date"] for r in indexes)
        sql = conn.execute("SELECT sql FROM sqlite_master WHERE name='disclosure_batches'").fetchone()[0]
        assert "uq_disclosure_batches_scheme_date" in sql
    down = _alembic("downgrade", "0038")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert not ({"disclosure_batches", "scheme_holdings"} & tables)
    assert _alembic("upgrade", "0039").returncode == 0


def test_alembic_upgrade_and_downgrade_round_trip(tmp_path, monkeypatch):
    db_path = tmp_path / "alembic_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    upgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert upgrade.returncode == 0, upgrade.stderr

    downgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert downgrade.returncode == 0, downgrade.stderr


def test_alembic_upgrade_creates_all_tables(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "full_schema.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr

    conn = sqlite3.connect(db_path)
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    expected = {
        "users", "household_members", "imports", "schemes", "folios",
        "transactions", "nav_history", "scheme_ter", "scheme_aaum",
        "benchmark_index_history", "arn_directory", "portfolio_snapshots",
        "otp_requests", "sessions",
        "auth_identities", "pending_identity_verifications",
        "account_deletion_surveys",
        "disclosure_batches", "scheme_holdings",
        "market_cap_classifications", "stock_master",
    }
    assert expected.issubset(tables)
    user_columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
    assert {"pending_deletion", "deletion_scheduled_at"}.issubset(user_columns)
    recompute_columns = {
        row[1] for row in conn.execute("PRAGMA table_info(analytics_recompute_status)")
    }
    assert "generation" in recompute_columns
    # email_confirmation_tokens is dropped outright by 0007 -- the
    # link-based email confirmation mechanism it backed no longer exists.
    assert "email_confirmation_tokens" not in tables
    # password_reset_tokens is dropped outright by 0008 -- password auth
    # itself no longer exists (remove-password-auth handoff spec Â§1).
    assert "password_reset_tokens" not in tables


def test_transaction_dedupe_constraint_includes_type_after_upgrade(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "dedupe_migration_test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    upgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert upgrade.returncode == 0, upgrade.stderr

    def _unique_constraint_columns(conn) -> set[str]:
        for row in conn.execute("PRAGMA index_list('transactions')").fetchall():
            # row: (seq, name, unique, origin, partial) â€” origin 'u' means
            # the index backs a UNIQUE constraint (not a plain CREATE INDEX
            # or the PRIMARY KEY).
            if row[2] == 1 and row[3] == "u":
                index_name = row[1]
                return {r[2] for r in conn.execute(f"PRAGMA index_info('{index_name}')").fetchall()}
        return set()

    conn = sqlite3.connect(db_path)
    assert _unique_constraint_columns(conn) == {"folio_id", "date", "amount", "units", "type", "occurrence"}
    conn.close()

    downgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "0001"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert downgrade.returncode == 0, downgrade.stderr

    conn = sqlite3.connect(db_path)
    assert _unique_constraint_columns(conn) == {"folio_id", "date", "amount", "units"}
    conn.close()


def test_alembic_handles_percent_in_database_url(tmp_path, monkeypatch):
    """configparser interpolates '%' â€” a URL-encoded credential (e.g. %40 for
    '@') must not crash env.py with ValueError: invalid interpolation syntax."""
    db_path = tmp_path / "pct%40db.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    upgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert upgrade.returncode == 0, upgrade.stderr
    assert "interpolation" not in upgrade.stderr

    downgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "base"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert downgrade.returncode == 0, downgrade.stderr


def test_multi_method_auth_migration_round_trip(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "multi_method_auth.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    upgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert upgrade.returncode == 0, upgrade.stderr

    conn = sqlite3.connect(db_path)
    otp_columns = {row[1] for row in conn.execute("PRAGMA table_info(otp_requests)")}
    # At head (0007), email is back (re-widened for the email-OTP signup
    # step) â€” this test only checks the 0004 shape, so stop at 0006 first
    # for the "narrowed" assertion below instead of asserting against head.
    assert "phone_number" in otp_columns
    session_columns = {row[1] for row in conn.execute("PRAGMA table_info(sessions)")}
    assert "auth_method" in session_columns
    conn.close()

    at_0006 = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "0006"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert at_0006.returncode == 0, at_0006.stderr

    conn = sqlite3.connect(db_path)
    otp_columns_at_0006 = {row[1] for row in conn.execute("PRAGMA table_info(otp_requests)")}
    # At 0006, email column is narrowed back out â€” only phone_number remains
    assert "email" not in otp_columns_at_0006
    conn.close()

    downgrade = subprocess.run(
        [sys.executable, "-m", "alembic", "downgrade", "0005"],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )
    assert downgrade.returncode == 0, downgrade.stderr


def _alembic(*args):
    """DATABASE_URL comes from the monkeypatched env, same as the tests above."""
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR, capture_output=True, text=True,
    )


def test_backfill_migration_creates_phone_otp_identity_for_preexisting_users(tmp_path, monkeypatch):
    """Migration 0005 (Design Spec Â§1's Migration note). Without this backfill,
    a `users` row that predates multi-method auth has no `auth_identities` row,
    so the login path reads it as brand-new and tries to INSERT a second `User`
    with the same UNIQUE phone number â€” an unhandled 500 on an ordinary login."""
    import sqlite3
    import uuid

    db_path = tmp_path / "backfill.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    # Stop at 0004 â€” schema in place, backfill not yet run â€” so the row below
    # is created in exactly the state a pre-existing production row is in.
    up_to_0004 = _alembic("upgrade", "0004")
    assert up_to_0004.returncode == 0, up_to_0004.stderr

    legacy_id = uuid.uuid4()
    already_linked_id = uuid.uuid4()
    conn = sqlite3.connect(db_path)
    # sa.Uuid() is CHAR(32) hex on SQLite; DateTime(timezone=True) is a
    # 'YYYY-MM-DD HH:MM:SS.ffffff' string. Raw table access on purpose â€” the
    # ORM models describe today's schema, not the schema at revision 0004.
    conn.executemany(
        "INSERT INTO users (id, phone_number, created_at) VALUES (?, ?, ?)",
        [
            (legacy_id.hex, "+919876500001", "2026-01-02 03:04:05.000000"),
            (already_linked_id.hex, "+919876500002", "2026-02-03 04:05:06.000000"),
        ],
    )
    # Second user already has its identity â€” proves upgrade() is re-runnable
    # and does not create a duplicate (which the (provider, provider_subject)
    # UNIQUE constraint would reject anyway).
    conn.execute(
        "INSERT INTO auth_identities"
        " (id, user_id, provider, provider_subject, email, identifier_verified_at, created_at, last_used_at)"
        " VALUES (?, ?, 'phone_otp', ?, NULL, ?, ?, ?)",
        (
            uuid.uuid4().hex, already_linked_id.hex, "+919876500002",
            "2026-02-03 04:05:06.000000", "2026-02-03 04:05:06.000000", "2026-02-03 04:05:06.000000",
        ),
    )
    conn.commit()
    conn.close()

    upgrade = _alembic("upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr

    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT user_id, provider, provider_subject, email, identifier_verified_at, created_at, last_used_at"
        " FROM auth_identities ORDER BY provider_subject"
    ).fetchall()
    conn.close()

    assert len(rows) == 2  # one backfilled, one pre-existing and untouched
    backfilled = rows[0]
    assert backfilled[0] == legacy_id.hex
    assert backfilled[1] == "phone_otp"
    assert backfilled[2] == "+919876500001"
    assert backfilled[3] is None  # never users.email â€” a phone identity has no email claim
    # All three timestamps come from users.created_at, per the spec's note that
    # a verified phone was always a precondition for the User row existing.
    assert backfilled[4] == "2026-01-02 03:04:05.000000"
    assert backfilled[5] == "2026-01-02 03:04:05.000000"
    assert backfilled[6] == "2026-01-02 03:04:05.000000"


def test_backfill_migration_upgrade_is_idempotent(tmp_path, monkeypatch):
    """A second run must be a no-op, not a UNIQUE violation â€” the migration is
    re-runnable by design (see 0005's downgrade() docstring for why downgrade
    deliberately leaves the rows in place, which makes re-upgrade a real path)."""
    import sqlite3
    import uuid

    db_path = tmp_path / "backfill_idempotent.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    assert _alembic("upgrade", "0004").returncode == 0
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO users (id, phone_number, created_at) VALUES (?, ?, ?)",
        (uuid.uuid4().hex, "+919876500003", "2026-03-04 05:06:07.000000"),
    )
    conn.commit()
    conn.close()

    assert _alembic("upgrade", "head").returncode == 0
    down = _alembic("downgrade", "0004")
    assert down.returncode == 0, down.stderr
    second = _alembic("upgrade", "head")
    assert second.returncode == 0, second.stderr

    conn = sqlite3.connect(db_path)
    count = conn.execute(
        "SELECT COUNT(*) FROM auth_identities WHERE provider_subject = '+919876500003'"
    ).fetchone()[0]
    conn.close()
    assert count == 1


def test_email_password_auth_migration_upgrade_downgrade_upgrade(tmp_path, monkeypatch):
    """0006 â†’ 0005 â†’ 0006 round-trip: email+password auth schema changes."""
    import sqlite3

    db_path = tmp_path / "email_password_auth.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    # Pinned to 0006 (not head) â€” this test asserts 0006's own shape
    # (otp_requests narrowed, email_confirmation_tokens present), which 0007
    # deliberately changes again. See test_email_otp_signup_migration_round_trip
    # for 0007's own shape.
    upgrade = _alembic("upgrade", "0006")
    assert upgrade.returncode == 0, upgrade.stderr

    conn = sqlite3.connect(db_path)
    # Verify 0006 changes are applied: password_hash, email_confirmed_at on
    # auth_identities; password_hash on pending_identity_verifications; new
    # password_reset_tokens and email_confirmation_tokens tables; email
    # column removed from otp_requests.
    auth_id_columns = {row[1] for row in conn.execute("PRAGMA table_info(auth_identities)")}
    assert "password_hash" in auth_id_columns
    assert "email_confirmed_at" in auth_id_columns

    pending_columns = {row[1] for row in conn.execute("PRAGMA table_info(pending_identity_verifications)")}
    assert "password_hash" in pending_columns

    otp_columns = {row[1] for row in conn.execute("PRAGMA table_info(otp_requests)")}
    assert "email" not in otp_columns

    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "password_reset_tokens" in tables
    assert "email_confirmation_tokens" in tables
    conn.close()

    downgrade = _alembic("downgrade", "0005")
    assert downgrade.returncode == 0, downgrade.stderr

    conn = sqlite3.connect(db_path)
    # At 0005, columns should be gone, email restored to otp_requests
    auth_id_columns = {row[1] for row in conn.execute("PRAGMA table_info(auth_identities)")}
    assert "password_hash" not in auth_id_columns
    assert "email_confirmed_at" not in auth_id_columns

    otp_columns = {row[1] for row in conn.execute("PRAGMA table_info(otp_requests)")}
    assert "email" in otp_columns

    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "password_reset_tokens" not in tables
    assert "email_confirmation_tokens" not in tables
    conn.close()

    re_upgrade = _alembic("upgrade", "0006")
    assert re_upgrade.returncode == 0, re_upgrade.stderr

    conn = sqlite3.connect(db_path)
    # Re-applying 0006 should succeed without errors
    auth_id_columns = {row[1] for row in conn.execute("PRAGMA table_info(auth_identities)")}
    assert "password_hash" in auth_id_columns
    assert "email_confirmed_at" in auth_id_columns
    conn.close()


def test_email_otp_signup_migration_round_trip(tmp_path, monkeypatch):
    """0007 -> 0006 -> 0007 round-trip (2026-08-17 email-otp-signup handoff
    spec Â§1): otp_requests re-widened to accept email again, plus its CHECK
    constraint, and email_confirmation_tokens dropped outright."""
    import sqlite3

    db_path = tmp_path / "email_otp_signup.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    upgrade = _alembic("upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr

    conn = sqlite3.connect(db_path)
    otp_columns = {row[1] for row in conn.execute("PRAGMA table_info(otp_requests)")}
    assert "email" in otp_columns
    assert "phone_number" in otp_columns

    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "email_confirmation_tokens" not in tables
    conn.close()

    # CHECK constraint behavior: exactly one of phone_number/email must be set.
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys=ON")
    import uuid as uuid_module
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc).isoformat()

    def _insert_otp_request(phone_number, email):
        conn.execute(
            "INSERT INTO otp_requests (id, phone_number, email, otp_hash, expires_at, created_at, attempt_count)"
            " VALUES (?, ?, ?, 'hash', ?, ?, 0)",
            (uuid_module.uuid4().hex, phone_number, email, now, now),
        )

    _insert_otp_request("+919999999999", None)  # phone-only: allowed
    conn.commit()
    _insert_otp_request(None, "a@example.com")  # email-only: allowed
    conn.commit()

    with pytest.raises(sqlite3.IntegrityError):
        _insert_otp_request(None, None)  # neither: rejected
    conn.rollback()

    with pytest.raises(sqlite3.IntegrityError):
        _insert_otp_request("+919999999998", "b@example.com")  # both: rejected
    conn.rollback()
    # Clean up the email-only row before downgrading -- 0007's downgrade
    # re-narrows phone_number back to NOT NULL (mirrors 0006's own narrowing),
    # which a real deploy would pre-check for non-empty emails the same way
    # 0006's upgrade() does; this test only exercises the schema round-trip.
    conn.execute("DELETE FROM otp_requests WHERE phone_number IS NULL")
    conn.commit()
    conn.close()

    downgrade = _alembic("downgrade", "0006")
    assert downgrade.returncode == 0, downgrade.stderr

    conn = sqlite3.connect(db_path)
    otp_columns = {row[1] for row in conn.execute("PRAGMA table_info(otp_requests)")}
    assert "email" not in otp_columns

    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "email_confirmation_tokens" in tables
    conn.close()

    re_upgrade = _alembic("upgrade", "head")
    assert re_upgrade.returncode == 0, re_upgrade.stderr

    conn = sqlite3.connect(db_path)
    otp_columns = {row[1] for row in conn.execute("PRAGMA table_info(otp_requests)")}
    assert "email" in otp_columns
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "email_confirmation_tokens" not in tables
    conn.close()


def test_remove_password_auth_migration_round_trip(tmp_path, monkeypatch):
    """0008 -> 0007 -> 0008 round-trip (remove-password-auth handoff spec
    Â§1): password auth is removed entirely -- auth_identities.password_hash,
    auth_identities.email_confirmed_at, pending_identity_verifications.
    password_hash, and the password_reset_tokens table are all dropped.
    EMAIL_PASSWORD stays defined in the enum (not exercised at the schema
    level -- Postgres-only, and this test runs on SQLite)."""
    import sqlite3

    db_path = tmp_path / "remove_password_auth.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    upgrade = _alembic("upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr

    conn = sqlite3.connect(db_path)
    auth_id_columns = {row[1] for row in conn.execute("PRAGMA table_info(auth_identities)")}
    assert "password_hash" not in auth_id_columns
    assert "email_confirmed_at" not in auth_id_columns

    pending_columns = {row[1] for row in conn.execute("PRAGMA table_info(pending_identity_verifications)")}
    assert "password_hash" not in pending_columns

    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "password_reset_tokens" not in tables
    conn.close()

    downgrade = _alembic("downgrade", "0007")
    assert downgrade.returncode == 0, downgrade.stderr

    conn = sqlite3.connect(db_path)
    auth_id_columns = {row[1] for row in conn.execute("PRAGMA table_info(auth_identities)")}
    assert "password_hash" in auth_id_columns
    assert "email_confirmed_at" in auth_id_columns

    pending_columns = {row[1] for row in conn.execute("PRAGMA table_info(pending_identity_verifications)")}
    assert "password_hash" in pending_columns

    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "password_reset_tokens" in tables
    conn.close()

    re_upgrade = _alembic("upgrade", "head")
    assert re_upgrade.returncode == 0, re_upgrade.stderr

    conn = sqlite3.connect(db_path)
    auth_id_columns = {row[1] for row in conn.execute("PRAGMA table_info(auth_identities)")}
    assert "password_hash" not in auth_id_columns
    assert "email_confirmed_at" not in auth_id_columns
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "password_reset_tokens" not in tables
    conn.close()


def test_0018_backfills_preexisting_members_as_unlocked(tmp_path, monkeypatch):
    """Staging has household_members rows from before 0018. Without a backfill
    the lock CHECK constraints reject them (details_completed_at NULL with
    lock_reason NULL) and the upgrade fails on Postgres."""
    import sqlite3

    db_path = tmp_path / "member_backfill.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    up_to_0017 = _alembic("upgrade", "0017")
    assert up_to_0017.returncode == 0, up_to_0017.stderr

    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800000018', '2026-09-01 10:00:00.000000')"
    )
    conn.executemany(
        "INSERT INTO household_members"
        " (id, user_id, name, relationship, created_at, pan_encrypted, pan_lookup_hash, pan_pending_until)"
        " VALUES (?, 'u1', ?, ?, ?, ?, ?, ?)",
        [
            # Self with a permanent PAN claimed from a CAS.
            ("m_self", "Asha Rao", "self", "2026-09-01 10:00:00.000000", "enc1", "hash1", None),
            # Spouse with no PAN.
            ("m_spouse", "Ravi Rao", "spouse", "2026-09-02 11:00:00.000000", None, None, None),
            # Child with a still-pending claim: not a verified PAN yet.
            ("m_child", "Kiran Rao", "child", "2026-09-03 12:00:00.000000", "enc3", "hash3", "2026-09-03 13:05:00.000000"),
        ],
    )
    conn.commit()
    conn.close()

    upgrade = _alembic("upgrade", "0022")  # 0023 drops the lock columns/trigger
    assert upgrade.returncode == 0, upgrade.stderr

    conn = sqlite3.connect(db_path)
    rows = {
        r[0]: r[1:]
        for r in conn.execute(
            "SELECT id, origin, name_source, details_completed_at, lock_reason, pan_source, pan_verified_at"
            " FROM household_members"
        )
    }
    conn.close()

    assert rows["m_self"] == ("onboarding", "user_entered", "2026-09-01 10:00:00.000000", None, "cas", "2026-09-01 10:00:00.000000")
    assert rows["m_spouse"] == ("manual", "user_entered", "2026-09-02 11:00:00.000000", None, None, None)
    assert rows["m_child"] == ("manual", "user_entered", "2026-09-03 12:00:00.000000", None, None, None)


def test_0018_upgrade_creates_trigger_and_downgrade_removes_it(tmp_path, monkeypatch):
    """0018 (CAS member detection): the never-relock trigger must survive the
    batch rebuild of household_members (batch mode drops triggers on SQLite,
    so 0018 creates it after the batch block), and the pre-existing indexes
    on household_members must survive the rebuild too."""
    import sqlite3

    db_path = tmp_path / "member_detection.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    upgrade = _alembic("upgrade", "0022")  # 0023 drops the lock columns/trigger
    assert upgrade.returncode == 0, upgrade.stderr

    def _objects(kind):
        conn = sqlite3.connect(db_path)
        names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type=?", (kind,))}
        conn.close()
        return names

    assert "trg_member_never_relock" in _objects("trigger")
    assert {"household_member_name_changes", "household_member_merges"}.issubset(_objects("table"))
    indexes = _objects("index")
    assert {
        "ix_member_user_detected_pan_hash",
        "ix_imports_upload_group_id",
        "ix_household_members_pan_lookup_hash",
        "ix_household_members_one_self_per_user",
    }.issubset(indexes)

    conn = sqlite3.connect(db_path)
    # The batch rebuild must keep 0011's partial WHERE clause, otherwise the
    # index would allow only one household member per user.
    self_index_sql = conn.execute(
        "SELECT sql FROM sqlite_master WHERE name='ix_household_members_one_self_per_user'"
    ).fetchone()[0]
    assert "WHERE" in self_index_sql.upper()
    fk_targets = {row[2] for row in conn.execute("PRAGMA foreign_key_list(household_members)")}
    assert "imports" in fk_targets  # F3: FK must exist on SQLite, not be skipped

    # Exercise the migration's own frozen trigger copy (the model tests only
    # cover the create_all copy from app/db/member_trigger_sql.py).
    conn.execute(
        "INSERT INTO users (id, phone_number, created_at) VALUES ('u0018', '+919800001818', '2026-09-29 10:00:00.000000')"
    )
    conn.execute(
        "INSERT INTO household_members (id, user_id, name, relationship, created_at, details_completed_at)"
        " VALUES ('m0018', 'u0018', 'Asha Rao', 'spouse', '2026-09-29 10:00:00.000000', '2026-09-29 10:00:00.000000')"
    )
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError, match="member_already_unlocked"):
        conn.execute(
            "UPDATE household_members SET details_completed_at = NULL, lock_reason = 'details_needed'"
            " WHERE id = 'm0018'"
        )
    conn.rollback()
    conn.execute("DELETE FROM household_members")
    conn.execute("DELETE FROM users")
    conn.commit()
    conn.close()

    downgrade = _alembic("downgrade", "0017")
    assert downgrade.returncode == 0, downgrade.stderr

    assert "trg_member_never_relock" not in _objects("trigger")
    tables = _objects("table")
    assert "household_member_name_changes" not in tables
    assert "household_member_merges" not in tables
    conn = sqlite3.connect(db_path)
    member_columns = {row[1] for row in conn.execute("PRAGMA table_info(household_members)")}
    import_columns = {row[1] for row in conn.execute("PRAGMA table_info(imports)")}
    conn.close()
    assert "details_completed_at" not in member_columns
    assert "upload_group_id" not in import_columns

    re_upgrade = _alembic("upgrade", "0022")  # 0023 drops the lock columns/trigger
    assert re_upgrade.returncode == 0, re_upgrade.stderr
    assert "trg_member_never_relock" in _objects("trigger")


def test_0019_backfills_primary_goals_and_keeps_old_column(tmp_path, monkeypatch):
    import json
    import sqlite3

    db_path = tmp_path / "goals.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0018").returncode == 0
    conn = sqlite3.connect(db_path)
    conn.executemany(
        "INSERT INTO users (id, phone_number, created_at, primary_goal) VALUES (?, ?, '2026-09-01 10:00:00.000000', ?)",
        [("u1", "+919800000191", "family_management"), ("u2", "+919800000192", None)],
    )
    conn.commit()
    conn.close()

    up = _alembic("upgrade", "0019")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    rows = dict(conn.execute("SELECT id, primary_goals FROM users"))
    old = dict(conn.execute("SELECT id, primary_goal FROM users"))
    conn.close()
    assert json.loads(rows["u1"]) == ["family_management"]
    assert rows["u2"] is None
    assert old["u1"] == "family_management"  # contract phase (0021) drops it, not 0019

    down = _alembic("downgrade", "0018")
    assert down.returncode == 0, down.stderr


def test_0020_backfills_statement_period_from_raw_parser_output(tmp_path, monkeypatch):
    """Staging-QA fix 6: no import path ever wrote the statement dates; they
    are recovered from raw_parser_output's statement_period."""
    import sqlite3

    db_path = tmp_path / "period.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    up_0019 = _alembic("upgrade", "0019")
    assert up_0019.returncode == 0, up_0019.stderr
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800002001', '2026-09-01 10:00:00.000000')")
    conn.execute(
        "INSERT INTO household_members (id, user_id, name, relationship, created_at, details_completed_at, origin, name_source)"
        " VALUES ('m1', 'u1', 'A', 'self', '2026-09-01 10:00:00.000000', '2026-09-01 10:00:00.000000', 'onboarding', 'user_entered')"
    )
    rows = [
        ("i1", '{"statement_period": {"from_": "01-Apr-2025", "to": "30-Sep-2025"}}'),
        ("i2", '{"statement_period": {"from": "01-Oct-2025", "to": "31-Dec-2025"}}'),
        ("i3", '{"folios": []}'),
        ("i4", "not json"),
    ]
    for iid, raw in rows:
        conn.execute(
            "INSERT INTO imports (id, household_member_id, status, uploaded_at, raw_parser_output)"
            " VALUES (?, 'm1', 'import_successful', '2026-09-01 10:00:00.000000', ?)", (iid, raw),
        )
    conn.commit()
    conn.close()

    up = _alembic("upgrade", "0020")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    got = {r[0]: r[1:] for r in conn.execute("SELECT id, statement_from_date, statement_to_date FROM imports")}
    conn.close()
    assert got["i1"] == ("2025-04-01", "2025-09-30")
    assert got["i2"] == ("2025-10-01", "2025-12-31")
    assert got["i3"] == (None, None)
    assert got["i4"] == (None, None)


def test_0021_adds_and_removes_member_contact_columns(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "contact.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0020").returncode == 0

    def cols():
        conn = sqlite3.connect(db_path)
        try:
            return {r[1]: r[3] for r in conn.execute("PRAGMA table_info(household_members)")}
        finally:
            conn.close()

    assert "phone_number" not in cols()
    up = _alembic("upgrade", "0021")
    assert up.returncode == 0, up.stderr
    c = cols()
    assert c["phone_number"] == 0 and c["email"] == 0  # present, nullable
    down = _alembic("downgrade", "0020")
    assert down.returncode == 0, down.stderr
    c = cols()
    assert "phone_number" not in c and "email" not in c
    conn = sqlite3.connect(db_path)
    try:
        triggers = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
    finally:
        conn.close()
    assert "trg_member_never_relock" in triggers  # batch rebuild must not lose it


def test_0022_creates_append_only_consent_records_and_downgrade_removes_it(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "consent.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    up = _alembic("upgrade", "0022")
    assert up.returncode == 0, up.stderr

    conn = sqlite3.connect(db_path)
    try:
        cols = {r[1]: r[3] for r in conn.execute("PRAGMA table_info(consent_records)")}
        assert cols["user_id"] == 1 and cols["ip_truncated"] == 0 and cols["related_import_id"] == 0
        assert "ip_address" not in cols  # raw IPs are never stored
        triggers = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        assert {"trg_consent_no_update", "trg_consent_no_delete"}.issubset(triggers)
        indexes = {r[1] for r in conn.execute("PRAGMA index_list(consent_records)")}
        assert "ix_consent_records_user_purpose_recorded" in indexes
        pending_cols = {r[1]: r[3] for r in conn.execute("PRAGMA table_info(pending_identity_verifications)")}
        assert pending_cols["consent_snapshot"] == 0  # Task 8: present, nullable
        conn.execute(
            "INSERT INTO consent_records (id, user_id, action, purpose_code, document_type,"
            " document_version, document_sha256, recorded_at, surface)"
            " VALUES ('a', 'u', 'given', 'service_agreement', 'terms_of_service', 'v', 'h',"
            " '2026-10-01', 's')"
        )
        conn.commit()
        with pytest.raises(sqlite3.DatabaseError, match="consent_records_append_only"):
            conn.execute("UPDATE consent_records SET surface = 'x'")
        with pytest.raises(sqlite3.DatabaseError, match="consent_records_append_only"):
            conn.execute("DELETE FROM consent_records")
    finally:
        conn.close()

    down = _alembic("downgrade", "0021")
    assert down.returncode == 0, down.stderr
    conn = sqlite3.connect(db_path)
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "consent_records" not in tables
        pending_cols = {r[1] for r in conn.execute("PRAGMA table_info(pending_identity_verifications)")}
        assert "consent_snapshot" not in pending_cols
    finally:
        conn.close()


def test_0023_drops_lock_and_promotes_detected_pans(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "profile.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0022").returncode == 0
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("INSERT INTO users (id, phone_number, created_at, pending_deletion) VALUES ('u1', '+919800000001', '2026-10-01', 0)")
        rows = [
            # locked, details_needed, statement PAN -> promoted
            ("m1", "Ramesh", "2026-10-01 10:00", "enc-a", "hash-a", "details_needed", "cas"),
            # locked, other account -> stays detected, pan_conflict set
            ("m2", "Vikram", "2026-10-01 10:01", "enc-b", "hash-b", "pan_on_other_account", "cas"),
        ]
        for mid, name, created, enc, h, reason, src in rows:
            conn.execute(
                "INSERT INTO household_members (id, user_id, name, created_at, origin, name_source,"
                " details_completed_at, lock_reason, detected_pan_encrypted, detected_pan_hash, pan_source)"
                " VALUES (?, 'u1', ?, ?, 'cas_detected', 'cas', NULL, ?, ?, ?, ?)",
                (mid, name, created, reason, enc, h, src),
            )
        conn.commit()
    finally:
        conn.close()

    up = _alembic("upgrade", "0023")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(household_members)")}
        assert "details_completed_at" not in cols and "lock_reason" not in cols and "pan_conflict" in cols
        got = {r[0]: r[1:] for r in conn.execute(
            "SELECT id, pan_encrypted, pan_lookup_hash, detected_pan_hash, pan_conflict, pan_verified_at IS NOT NULL"
            " FROM household_members")}
        assert got["m1"] == ("enc-a", "hash-a", None, None, 1)
        assert got["m2"] == (None, None, "hash-b", "other_account", 0)
        triggers = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        assert "trg_member_never_relock" not in triggers
    finally:
        conn.close()
    down = _alembic("downgrade", "0022")
    assert down.returncode == 0, down.stderr


def test_0023_backfill_promotes_only_earliest_duplicate(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "dupes.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0022").returncode == 0
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("INSERT INTO users (id, phone_number, created_at, pending_deletion) VALUES ('u1', '+919800000001', '2026-10-01', 0)")
        conn.execute("INSERT INTO users (id, phone_number, created_at, pending_deletion) VALUES ('u2', '+919800000002', '2026-10-01', 0)")
        for mid, uid, created in (
            ("first", "u1", "2026-10-01 09:00"),
            ("second", "u1", "2026-10-01 09:30"),
            # Final review M-1: another user's leftover with the same hash.
            ("cross", "u2", "2026-10-01 10:00"),
        ):
            conn.execute(
                "INSERT INTO household_members (id, user_id, name, created_at, origin, name_source,"
                " details_completed_at, lock_reason, detected_pan_encrypted, detected_pan_hash, pan_source)"
                " VALUES (?, ?, 'Ramesh', ?, 'cas_detected', 'cas', NULL, 'details_needed', 'enc', 'same-hash', 'cas')",
                (mid, uid, created),
            )
        conn.commit()
    finally:
        conn.close()
    up = _alembic("upgrade", "0023")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    try:
        got = {r[0]: (r[1], r[2], r[3]) for r in conn.execute(
            "SELECT id, pan_lookup_hash, detected_pan_hash, pan_conflict FROM household_members")}
    finally:
        conn.close()
    assert got["first"] == ("same-hash", None, None)
    # left for a merge; never a unique-index crash
    assert got["second"] == (None, "same-hash", None)
    # The PAN is now on u1's account: flagged, not left looking PAN-less.
    assert got["cross"] == (None, "same-hash", "other_account")


def test_0023_marks_locked_row_whose_pan_another_user_holds_as_conflict(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "cross.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0022").returncode == 0
    conn = sqlite3.connect(db_path)
    try:
        for uid, phone in (("u1", "+919800000001"), ("u2", "+919800000002")):
            conn.execute(
                "INSERT INTO users (id, phone_number, created_at, pending_deletion) VALUES (?, ?, '2026-10-01', 0)",
                (uid, phone),
            )
        # u2's own (unlocked) Self already holds the PAN.
        conn.execute(
            "INSERT INTO household_members (id, user_id, name, relationship, created_at, origin, name_source,"
            " details_completed_at, lock_reason, pan_encrypted, pan_lookup_hash, pan_source)"
            " VALUES ('holder', 'u2', 'Vikram', 'self', '2026-10-01 08:00', 'onboarding', 'cas',"
            " '2026-10-01 08:00', NULL, 'enc-x', 'hash-x', 'cas')"
        )
        # u1's locked details_needed row found the same PAN on a statement.
        conn.execute(
            "INSERT INTO household_members (id, user_id, name, created_at, origin, name_source,"
            " details_completed_at, lock_reason, detected_pan_encrypted, detected_pan_hash, pan_source)"
            " VALUES ('locked', 'u1', 'Vikram', '2026-10-01 09:00', 'cas_detected', 'cas',"
            " NULL, 'details_needed', 'enc-x', 'hash-x', 'cas')"
        )
        conn.commit()
    finally:
        conn.close()

    up = _alembic("upgrade", "0023")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    try:
        got = {r[0]: r[1:] for r in conn.execute(
            "SELECT id, pan_conflict, detected_pan_encrypted, detected_pan_hash, pan_lookup_hash"
            " FROM household_members")}
    finally:
        conn.close()
    assert got["locked"] == ("other_account", "enc-x", "hash-x", None)
    assert got["holder"] == (None, None, None, "hash-x")


def test_0025_adds_origin_and_cost_source_and_backfills_manual(tmp_path, monkeypatch):
    import sqlite3, uuid
    db_path = tmp_path / "origin.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0023").returncode == 0
    conn = sqlite3.connect(db_path)
    folio, imp = "f1", "i1"
    ts = "2026-09-01 10:00:00.000000"
    conn.execute("INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800002501', ?)", (ts,))
    conn.execute(
        "INSERT INTO household_members (id, user_id, name, relationship, created_at, origin, name_source)"
        " VALUES ('m1', 'u1', 'A', 'self', ?, 'onboarding', 'user_entered')", (ts,)
    )
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('s1', '100001', 'X', 'A', 'Equity')")
    conn.execute(
        "INSERT INTO folios (id, household_member_id, scheme_id, folio_number, plan_type, has_coverage_gap)"
        " VALUES ('f1', 'm1', 's1', '1/1', 'direct', 0)"
    )
    conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at) VALUES ('i1', 'm1', 'confirmed', ?)", (ts,))
    conn.execute("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, raw_description) "
                 "VALUES (?, '2020-01-01', ?, ?, 'opening_balance', 100, 10, 10, 'Manual Opening Balance Entry')",
                 (str(uuid.uuid4()), folio, imp))
    conn.execute("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, raw_description) "
                 "VALUES (?, '2020-02-01', ?, ?, 'purchase', 100, 10, 10, 'Purchase')",
                 (str(uuid.uuid4()), folio, imp))
    conn.commit(); conn.close()

    up = _alembic("upgrade", "0025")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    rows = dict(conn.execute("SELECT type, origin FROM transactions").fetchall())
    assert rows == {"opening_balance": "manual", "purchase": "cas_row"}
    sources = dict(conn.execute("SELECT type, cost_source FROM transactions").fetchall())
    assert sources == {"opening_balance": "manual", "purchase": None}
    conn.execute("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, origin, cost_source) "
                 "VALUES ('cas-opening', '2021-01-01', 'f1', 'i1', 'opening_balance', 200, 20, 10, 'cas_opening', 'cas_cost')")
    conn.commit()
    conn.close()
    assert _alembic("downgrade", "0023").returncode == 0
    conn = sqlite3.connect(db_path)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(transactions)")}
    assert "origin" not in columns and "cost_source" not in columns
    assert conn.execute("SELECT COUNT(*) FROM transactions WHERE id = 'cas-opening'").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 2
    conn.close()


def test_0026_twin_rows_allowed_with_occurrence(tmp_path, monkeypatch):
    import sqlite3
    db_path = tmp_path / "twins.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0025").returncode == 0
    conn = sqlite3.connect(db_path)
    ts = "2026-09-01 10:00:00.000000"
    conn.execute("INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800002601', ?)", (ts,))
    conn.execute("INSERT INTO household_members (id, user_id, name, relationship, created_at, origin, name_source)"
                 " VALUES ('m1', 'u1', 'A', 'self', ?, 'onboarding', 'user_entered')", (ts,))
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('s1', '1', 'X', 'A', 'E')")
    conn.execute("INSERT INTO folios (id, household_member_id, scheme_id, folio_number, plan_type, has_coverage_gap)"
                 " VALUES ('f1', 'm1', 's1', '1/1', 'direct', 0)")
    conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at) VALUES ('i1', 'm1', 'confirmed', ?)", (ts,))
    conn.execute("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav) "
                 "VALUES ('t1', '2021-01-05', 'f1', 'i1', 'purchase_sip', 14999.25, 131.342, 114.2)")
    conn.commit(); conn.close()

    up = _alembic("upgrade", "0026")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT occurrence, balance_units FROM transactions WHERE id='t1'").fetchone() == (1, None)
    conn.execute("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, occurrence, origin) "
                 "VALUES ('t2', '2021-01-05', 'f1', 'i1', 'purchase_sip', 14999.25, 131.342, 114.2, 2, 'cas_row')")
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, occurrence, origin) "
                     "VALUES ('t3', '2021-01-05', 'f1', 'i1', 'purchase_sip', 14999.25, 131.342, 114.2, 2, 'cas_row')")
    conn.close()
    down = _alembic("downgrade", "0025")
    assert down.returncode == 0, down.stderr


def test_0027_merges_duplicate_folios_without_duplicate_rows(tmp_path, monkeypatch):
    """#4/#5: "4400918 / 3" and "4400918/3" become one folio; a row both
    contain is kept once and keeps a link to each import that held it."""
    import sqlite3
    db_path = tmp_path / "folkey.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0026").returncode == 0
    conn = sqlite3.connect(db_path)
    ts = "2026-09-01 10:00:00.000000"
    conn.execute("INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800002701', ?)", (ts,))
    conn.execute("INSERT INTO household_members (id, user_id, name, relationship, created_at, origin, name_source)"
                 " VALUES ('m1', 'u1', 'A', 'self', ?, 'onboarding', 'user_entered')", (ts,))
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('s1', '1', 'X', 'A', 'E')")
    for fid, num in (("fa", "4400918 / 3"), ("fb", "4400918/3")):
        conn.execute("INSERT INTO folios (id, household_member_id, scheme_id, folio_number, plan_type, has_coverage_gap)"
                     " VALUES (?, 'm1', 's1', ?, 'regular', 0)", (fid, num))
    for iid in ("i10", "ifY"):
        conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at) VALUES (?, 'm1', 'confirmed', ?)", (iid, ts))
    ins = ("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, origin, occurrence)"
           " VALUES (?, ?, ?, ?, 'purchase_sip', 1000, 10, 100, 'cas_row', 1)")
    conn.execute(ins, ("t1", "2025-05-05", "fa", "i10"))
    conn.execute(ins, ("t2", "2026-05-05", "fa", "i10"))
    conn.execute(ins, ("t3", "2026-05-05", "fb", "ifY"))   # same row as t2
    conn.execute(ins, ("t4", "2026-06-05", "fb", "ifY"))
    conn.commit(); conn.close()

    up = _alembic("upgrade", "0027")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    folios = conn.execute("SELECT id, folio_key FROM folios").fetchall()
    assert len(folios) == 1 and folios[0][1] == "4400918/3"
    kept = folios[0][0]
    rows = conn.execute("SELECT id, date FROM transactions WHERE folio_id = ? ORDER BY date", (kept,)).fetchall()
    assert [r[1] for r in rows] == ["2025-05-05", "2026-05-05", "2026-06-05"]
    links = conn.execute("SELECT transaction_id, import_id FROM transaction_imports").fetchall()
    surviving_may = next(r[0] for r in rows if r[1] == "2026-05-05")
    assert {i for t, i in links if t == surviving_may} == {"i10", "ifY"}
    assert len(links) == 4
    with pytest.raises(sqlite3.IntegrityError):   # new unique key on (member, scheme, folio_key)
        conn.execute("INSERT INTO folios (id, household_member_id, scheme_id, folio_number, folio_key, plan_type, has_coverage_gap)"
                     " VALUES ('fc', 'm1', 's1', '4400918  /3', '4400918/3', 'regular', 0)")
    conn.close()
    down = _alembic("downgrade", "0026")
    assert down.returncode == 0, down.stderr


def test_0027_merge_keeps_at_most_one_valid_cas_opening(tmp_path, monkeypatch):
    """Review HIGH 2: the FY folio ("X / 1") holds a CAS opening at 2025-04-01;
    the 10-year folio ("X/1") has real rows since 2016. After the merge the
    FY opening must be gone (history before it exists); with two openings and
    no earlier rows, only the earliest stays."""
    import sqlite3
    db_path = tmp_path / "openmerge.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0026").returncode == 0
    conn = sqlite3.connect(db_path)
    ts = "2026-09-01 10:00:00.000000"
    conn.execute("INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800002702', ?)", (ts,))
    conn.execute("INSERT INTO household_members (id, user_id, name, relationship, created_at, origin, name_source)"
                 " VALUES ('m1', 'u1', 'A', 'self', ?, 'onboarding', 'user_entered')", (ts,))
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('s1', '1', 'X', 'A', 'E')")
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('s2', '2', 'Y', 'A', 'E')")
    folios = (("fa", "s1", "X / 1"), ("fb", "s1", "X/1"), ("fc", "s2", "Y / 1"), ("fd", "s2", "Y/1"))
    for fid, sid, num in folios:
        conn.execute("INSERT INTO folios (id, household_member_id, scheme_id, folio_number, plan_type, has_coverage_gap)"
                     " VALUES (?, 'm1', ?, ?, 'regular', 0)", (fid, sid, num))
    conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at) VALUES ('i1', 'm1', 'confirmed', ?)", (ts,))
    ins = ("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, origin, occurrence)"
           " VALUES (?, ?, ?, 'i1', ?, 1000, ?, 10, ?, 1)")
    # scheme 1: FY opening (fa) + 10-year history (fb, more rows â†’ kept)
    conn.execute(ins, ("o1", "2025-04-01", "fa", "opening_balance", 100, "cas_opening"))
    conn.execute(ins, ("r1", "2016-05-05", "fb", "purchase", 100, "cas_row"))
    conn.execute(ins, ("r2", "2017-05-05", "fb", "purchase", 5, "cas_row"))
    # scheme 2: two openings, no real rows before either â†’ keep only the earliest
    conn.execute(ins, ("o2", "2025-04-01", "fc", "opening_balance", 30, "cas_opening"))
    conn.execute(ins, ("o3", "2021-04-01", "fd", "opening_balance", 20, "cas_opening"))
    conn.execute(ins, ("r3", "2025-06-01", "fd", "purchase", 1, "cas_row"))
    conn.commit(); conn.close()

    up = _alembic("upgrade", "0027")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    openings = conn.execute("SELECT t.id FROM transactions t WHERE t.origin = 'cas_opening'").fetchall()
    assert [o[0] for o in openings] == ["o3"]
    assert conn.execute("SELECT count(*) FROM transaction_imports WHERE transaction_id IN ('o1', 'o2')").fetchone()[0] == 0
    conn.close()


def test_0027_backfills_links_from_each_imports_stored_cas_output(tmp_path, monkeypatch):
    """Review MEDIUM 3: before 0027 a row only remembered its first writer.
    The FY import (written first) owns the FY-period rows; the 10-year import
    uploaded later also contains them. 0027 must link those rows to the
    10-year import too, so deleting FY afterwards keeps them."""
    import json
    import sqlite3
    db_path = tmp_path / "linkfill.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0026").returncode == 0
    conn = sqlite3.connect(db_path)
    ts = "2026-09-01 10:00:00.000000"
    conn.execute("INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800002703', ?)", (ts,))
    conn.execute("INSERT INTO household_members (id, user_id, name, relationship, created_at, origin, name_source)"
                 " VALUES ('m1', 'u1', 'A', 'self', ?, 'onboarding', 'user_entered')", (ts,))
    conn.execute("INSERT INTO schemes (id, amfi_code, isin, name, amc_name, sebi_category)"
                 " VALUES ('s1', '100', 'INF1', 'X Fund - Direct - Growth', 'A', 'E')")
    conn.execute("INSERT INTO folios (id, household_member_id, scheme_id, folio_number, plan_type, has_coverage_gap)"
                 " VALUES ('f1', 'm1', 's1', 'X / 1', 'direct', 0)")
    raw = lambda: json.dumps({"folios": [{"folio": "X/1", "amc": "A", "schemes": [
        {"scheme": "X Fund - Direct - Growth", "isin": "INF1", "amfi": "100"}]}]})
    conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at, raw_parser_output,"
                 " statement_from_date, statement_to_date) VALUES ('ify', 'm1', 'confirmed', ?, ?, '2025-04-01', '2026-03-31')",
                 (ts, raw()))
    conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at, raw_parser_output,"
                 " statement_from_date, statement_to_date) VALUES ('i10', 'm1', 'confirmed', ?, ?, '2016-04-01', '2026-03-31')",
                 (ts, raw()))
    conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at, raw_parser_output,"
                 " statement_from_date, statement_to_date) VALUES ('iother', 'm1', 'confirmed', ?, ?, '2016-04-01', '2026-03-31')",
                 (ts, json.dumps({"folios": [{"folio": "Z/9", "amc": "A", "schemes": []}]})))
    ins = ("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, origin, occurrence)"
           " VALUES (?, ?, 'f1', ?, 'purchase', 1000, 10, 100, ?, 1)")
    conn.execute(ins, ("t_fy", "2025-06-01", "ify", "cas_row"))      # written by FY, also in the 10-year file
    conn.execute(ins, ("t_old", "2018-06-01", "i10", "cas_row"))     # only in the 10-year file
    conn.execute(ins, ("t_man", "2025-07-01", "ify", "manual"))      # manual rows aren't on any CAS
    conn.commit(); conn.close()

    up = _alembic("upgrade", "0027")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    links = {}
    for tid, iid in conn.execute("SELECT transaction_id, import_id FROM transaction_imports"):
        links.setdefault(tid, set()).add(iid)
    conn.close()
    assert links["t_fy"] == {"ify", "i10"}
    assert links["t_old"] == {"i10"}
    assert links["t_man"] == {"ify"}


def test_0027_backfill_skips_ambiguous_name_only_matches(tmp_path, monkeypatch):
    """Review L1: two schemes in one folio key whose names normalise the same
    (no isin/amfi to tell them apart) get no extra links from a name match."""
    import json
    import sqlite3
    db_path = tmp_path / "ambig.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0026").returncode == 0
    conn = sqlite3.connect(db_path)
    ts = "2026-09-01 10:00:00.000000"
    conn.execute("INSERT INTO users (id, phone_number, created_at) VALUES ('u1', '+919800002704', ?)", (ts,))
    conn.execute("INSERT INTO household_members (id, user_id, name, relationship, created_at, origin, name_source)"
                 " VALUES ('m1', 'u1', 'A', 'self', ?, 'onboarding', 'user_entered')", (ts,))
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('sg', '1', 'X Fund (Growth)', 'A', 'E')")
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('si', '2', 'X Fund (IDCW)', 'A', 'E')")
    for fid, sid in (("fg", "sg"), ("fi", "si")):
        conn.execute("INSERT INTO folios (id, household_member_id, scheme_id, folio_number, plan_type, has_coverage_gap)"
                     " VALUES (?, 'm1', ?, 'X/1', 'direct', 0)", (fid, sid))
    raw = json.dumps({"folios": [{"folio": "X/1", "amc": "A", "schemes": [{"scheme": "X Fund (Growth)"}]}]})
    for iid in ("i1", "i2"):
        conn.execute("INSERT INTO imports (id, household_member_id, status, uploaded_at, raw_parser_output,"
                     " statement_from_date, statement_to_date) VALUES (?, 'm1', 'confirmed', ?, ?, '2020-01-01', '2026-01-01')",
                     (iid, ts, raw))
    conn.execute("INSERT INTO transactions (id, date, folio_id, import_id, type, amount, units, nav, origin, occurrence)"
                 " VALUES ('ti', '2021-01-01', 'fi', 'i1', 'purchase', 1, 1, 1, 'cas_row', 1)")
    conn.commit(); conn.close()
    up = _alembic("upgrade", "0027")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    assert {r[0] for r in conn.execute("SELECT import_id FROM transaction_imports WHERE transaction_id = 'ti'")} == {"i1"}
    conn.close()



def test_0028_scheme_master_columns_and_nullable_code(tmp_path, monkeypatch):
    import sqlite3
    db_path = tmp_path / "master.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0027").returncode == 0
    conn = sqlite3.connect(db_path)
    conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category) VALUES ('s1', '100001', 'X', 'A', 'E')")
    conn.commit(); conn.close()
    up = _alembic("upgrade", "0028")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT source, is_active FROM schemes WHERE id='s1'").fetchone() == ("amfi", 1)
    for scheme_id in ("s2", "s3"):
        conn.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category, source, is_active) VALUES (?, NULL, 'Closed', 'A', 'E', 'cas_only', 0)", (scheme_id,))
    assert "plan_verified" in {r[1] for r in conn.execute("PRAGMA table_info(folios)")}
    assert {"ix_schemes_isin", "ix_schemes_isin_reinvest", "ix_schemes_amc_base"}.issubset({r[1] for r in conn.execute("PRAGMA index_list(schemes)")})
    conn.commit(); conn.close()
    down = _alembic("downgrade", "0027")
    assert down.returncode != 0 and "downgrade would orphan" in down.stderr
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT count(*) FROM schemes WHERE amfi_code IS NULL").fetchone()[0] == 2
    conn.execute("DELETE FROM schemes WHERE amfi_code IS NULL")
    conn.commit(); conn.close()
    assert _alembic("downgrade", "0027").returncode == 0


@pytest.mark.postgres
def test_0028_postgres_master_nullable_code_and_native_enums(monkeypatch):
    import os
    import psycopg2
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    monkeypatch.setenv("DATABASE_URL", url)
    up = _alembic("upgrade", "head")
    assert up.returncode == 0, up.stderr
    conn = psycopg2.connect(url.replace("postgresql+psycopg2://", "postgresql://"))
    with conn.cursor() as cur:
        cur.execute("INSERT INTO schemes (id, amfi_code, name, amc_name, sebi_category, source, plan_type, is_active) VALUES (gen_random_uuid(), NULL, 'Closed PG test', 'A', 'E', 'cas_only', 'direct', false) RETURNING id")
        scheme_id = cur.fetchone()[0]
    conn.commit()
    down = _alembic("downgrade", "0027")
    assert down.returncode != 0 and "downgrade would orphan" in down.stderr
    with conn.cursor() as cur:
        cur.execute("SELECT source, plan_type, is_active FROM schemes WHERE id=%s", (scheme_id,))
        assert cur.fetchone() == ("cas_only", "direct", False)
        cur.execute("DELETE FROM schemes WHERE id=%s", (scheme_id,))
    conn.commit(); conn.close()
    down = _alembic("downgrade", "0027")
    assert down.returncode == 0, down.stderr
    assert _alembic("upgrade", "head").returncode == 0


def test_0029_snapshot_fields_and_preview_sessions(tmp_path, monkeypatch):
    import sqlite3
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'phase6.db'}")
    assert _alembic("upgrade", "0028").returncode == 0
    result = _alembic("upgrade", "0029")
    assert result.returncode == 0, result.stderr
    conn = sqlite3.connect(tmp_path / "phase6.db")
    assert {"invested_value", "is_partial", "missing_scheme_ids", "data_version"} <= {r[1] for r in conn.execute("PRAGMA table_info(portfolio_snapshots)")}
    assert "preview_state" in {r[1] for r in conn.execute("PRAGMA table_info(imports)")}
    conn.execute("INSERT INTO imports(id,household_member_id,status,uploaded_at,preview_state) VALUES('preview','member','previewing','2026-10-06','encrypted')")
    conn.commit(); conn.close()
    result = _alembic("downgrade", "0028")
    assert result.returncode == 0, result.stderr
    conn = sqlite3.connect(tmp_path / "phase6.db")
    assert conn.execute("SELECT count(*) FROM imports WHERE id='preview'").fetchone()[0] == 0
    assert "data_version" not in {r[1] for r in conn.execute("PRAGMA table_info(portfolio_snapshots)")}
    assert "preview_state" not in {r[1] for r in conn.execute("PRAGMA table_info(imports)")}
    conn.close()



@pytest.mark.postgres
def test_0029_postgres_snapshot_epoch_and_review_roundtrip(monkeypatch):
    import os,uuid
    import psycopg2
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    monkeypatch.setenv("DATABASE_URL",url)
    result = _alembic("upgrade","head")
    assert result.returncode == 0,result.stderr
    user,member,preview = (str(uuid.uuid4()) for _ in range(3))
    conn = psycopg2.connect(url.replace("postgresql+psycopg2://","postgresql://",1))
    with conn.cursor() as cur:
        cur.execute("SELECT data_type FROM information_schema.columns WHERE table_name='portfolio_snapshots' AND column_name='data_version'")
        assert cur.fetchone()[0] == "bigint"
        cur.execute("SELECT data_type FROM information_schema.columns WHERE table_name='portfolio_snapshots' AND column_name='missing_scheme_ids'")
        assert cur.fetchone()[0] == "jsonb"
        cur.execute("INSERT INTO users(id,phone_number,created_at) VALUES(%s,%s,now())",(user,"+91"+str(uuid.uuid4().int % 10**10).zfill(10)))
        cur.execute("INSERT INTO household_members(id,user_id,name,relationship,created_at) VALUES(%s,%s,'Snapshot test','self',now())",(member,user))
        cur.execute("INSERT INTO imports(id,household_member_id,status,uploaded_at,preview_state) VALUES(%s,%s,'previewing',now(),'test ciphertext')",(preview,member))
        cur.execute("INSERT INTO portfolio_snapshots(household_member_id,snapshot_month,total_value,computed_at,invested_value,is_partial,missing_scheme_ids,data_version) VALUES(%s,'2026-09-30',200,now(),100,true,'[\"missing\"]',1791288000123)",(member,))
        cur.execute("SELECT invested_value,is_partial,missing_scheme_ids,data_version FROM portfolio_snapshots WHERE household_member_id=%s",(member,))
        assert cur.fetchone() == (100,True,["missing"],1791288000123)
    conn.commit();conn.close()
    result = _alembic("downgrade","0028")
    assert result.returncode == 0,result.stderr
    result = _alembic("upgrade","head")
    assert result.returncode == 0,result.stderr
    conn = psycopg2.connect(url.replace("postgresql+psycopg2://","postgresql://",1))
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM imports WHERE id=%s",(preview,))
        assert cur.fetchone()[0] == 0
        cur.execute("DELETE FROM portfolio_snapshots WHERE household_member_id=%s",(member,))
        cur.execute("DELETE FROM household_members WHERE id=%s",(member,))
        cur.execute("DELETE FROM users WHERE id=%s",(user,))
    conn.commit();conn.close()


def test_0034_ranking_tables_seed_and_singleton_roundtrip(tmp_path, monkeypatch):
    import sqlite3
    db_path = tmp_path / "ranking.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    up = _alembic("upgrade", "0034")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"scheme_rankings", "ranking_weights"} <= tables
    assert conn.execute("SELECT id, CAST(weight_return_3y AS TEXT), CAST(weight_return_5y AS TEXT), CAST(weight_category_relative AS TEXT), CAST(weight_low_volatility AS TEXT), CAST(weight_low_ter AS TEXT) FROM ranking_weights").fetchone() == (1, "0.25", "0.25", "0.2", "0.15", "0.15")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO ranking_weights(id) VALUES(false)")
    conn.rollback()
    conn.close()
    down = _alembic("downgrade", "0033")
    assert down.returncode == 0, down.stderr
    conn = sqlite3.connect(db_path)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not ({"scheme_rankings", "ranking_weights"} & tables)
    conn.close()


def _a11_migration(revision):
    import importlib.util
    from pathlib import Path
    path = next((Path(__file__).resolve().parents[1] / "alembic" / "versions").glob(f"{revision}_*.py"))
    spec = importlib.util.spec_from_file_location(f"a11_{revision}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ruling4_freeze_types_model_and_both_migrations(monkeypatch):
    import sqlalchemy as sa
    from sqlalchemy.dialects import postgresql, sqlite
    from app.models.reference import Scenario
    types = [Scenario.__table__.c.had_redemption_freeze_schemes.type]
    tables = {}
    migration = _a11_migration("0036")
    monkeypatch.setattr(migration.op, "create_table", lambda name, *columns, **kw: tables.update({name: sa.Table(name, sa.MetaData(), *columns)}))
    monkeypatch.setattr(migration.op, "create_index", lambda *args, **kw: None)
    migration.upgrade()
    types.append(tables["scenarios"].c.had_redemption_freeze_schemes.type)
    seed = _a11_migration("0037")
    types.append(seed._scenarios.c.had_redemption_freeze_schemes.type)
    for column_type in types:
        assert isinstance(column_type.dialect_impl(sqlite.dialect()), sa.JSON)
        assert isinstance(column_type.dialect_impl(postgresql.dialect()).item_type, sa.Text)



def test_ruling8_result_numeric_precision_matches_model_and_migration(monkeypatch):
    from app.models.reference import ScenarioSchemeResult, ScenarioCategoryAverage
    tables = {}
    migration = _a11_migration("0036")
    monkeypatch.setattr(migration.op, "create_table", lambda name, *columns, **kw: tables.update({name: {c.name: c for c in columns if hasattr(c, "type")}}))
    monkeypatch.setattr(migration.op, "create_index", lambda *args, **kw: None)
    migration.upgrade()
    for model, name in ((ScenarioSchemeResult, "pct_change"), (ScenarioCategoryAverage, "avg_pct_change")):
        for column in (model.__table__.c[name], tables[model.__tablename__][name]):
            assert (column.type.precision, column.type.scale) == (10, 2)


def test_0038_nav_history_holds_a_ten_lakh_face_value_nav(monkeypatch):
    """A11 close-out (10 Oct): IL&FS Infrastructure Debt Fund units have a Rs 10 lakh face value
    (NAV 2,185,944.3803 on 31 Mar 2024). NUMERIC(10,4) overflowed and aborted the NAV backfill."""
    from app.models.reference import NavHistory
    altered = {}
    migration = _a11_migration("0038")
    from types import SimpleNamespace
    monkeypatch.setattr(migration.op, "get_bind", lambda: SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
    monkeypatch.setattr(migration.op, "alter_column", lambda table, column, **kw: altered.update({(table, column): kw}))
    migration.upgrade()
    for column_type in (NavHistory.__table__.c["nav"].type, altered[("nav_history", "nav")]["type_"]):
        assert (column_type.precision, column_type.scale) == (14, 4)


def test_stock_master_model_has_decimal_ratios_and_no_foreign_keys():
    from app.models.reference import StockMaster
    table = StockMaster.__table__
    assert list(table.primary_key.columns.keys()) == ["isin"]
    assert not table.foreign_keys
    # nse_symbol added by migration 0044 (Home News backend, owner-approved
    # third sanctioned existing-test edit â€” see NB1 handoff section 13).
    assert set(table.columns.keys()) == {"isin", "name", "sector", "pe_ratio", "pb_ratio", "as_of_date", "source", "pb_source", "footnote", "nse_symbol", "bse_scrip_code", "pe_as_of", "pb_as_of", "pe_source",
        # added by migration 0052 (T2.12 Step B)
        "book_value_per_share", "book_value_as_of", "book_value_filing_ref", "book_value_basis"}
    assert all(table.c[name].type.scale == 6 for name in ("pe_ratio", "pb_ratio"))


def test_0041_stock_and_valuation_enum_roundtrip(tmp_path, monkeypatch):
    import sqlite3
    path = tmp_path / "stock.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0041")
    assert up.returncode == 0, up.stderr
    with sqlite3.connect(path) as conn:
        assert not conn.execute("PRAGMA foreign_key_list(stock_master)").fetchall()
        conn.execute("INSERT INTO stock_master VALUES ('INE002A01018','Reliance','Energy',25,3.35,'2026-10-12','NSE','YAHOO',NULL)")
        for kind in ("price", "tri", "pe", "pb"):
            conn.execute("INSERT INTO benchmark_index_history VALUES ('nifty_50','2026-10-12',25,?)", (kind,))
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO benchmark_index_history VALUES ('nifty_50','2026-10-13',25,'wrong')")
    down = _alembic("downgrade", "0040")
    assert down.returncode == 0, down.stderr
    with sqlite3.connect(path) as conn:
        assert not conn.execute("SELECT name FROM sqlite_master WHERE name='stock_master'").fetchall()
        assert {r[0] for r in conn.execute("SELECT return_type FROM benchmark_index_history")} == {"price", "tri"}


def test_stock_migration_extends_postgres_native_enum(monkeypatch):
    from types import SimpleNamespace
    migration = _a11_migration("0041")
    statements = []
    monkeypatch.setattr(migration.op, "get_bind", lambda: SimpleNamespace(dialect=SimpleNamespace(name="postgresql")))
    monkeypatch.setattr(migration.op, "execute", lambda sql: statements.append(str(sql)))
    monkeypatch.setattr(migration.op, "create_table", lambda *a, **kw: None)
    migration.upgrade()
    assert "ALTER TYPE benchmarkreturntype ADD VALUE IF NOT EXISTS 'pe'" in statements
    assert "ALTER TYPE benchmarkreturntype ADD VALUE IF NOT EXISTS 'pb'" in statements


VALUATION_STOCK_COLUMNS = {"bse_scrip_code", "pe_as_of", "pb_as_of", "pe_source"}


def test_upgrade_creates_table_and_columns(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, inspect
    from app.models.reference import SchemeReportedValuation, StockMaster

    path = tmp_path / "valuation-0047.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    up = _alembic("upgrade", "0047")
    assert up.returncode == 0, up.stderr
    engine = create_engine(f"sqlite:///{path}")
    try:
        inspector = inspect(engine)
        table = SchemeReportedValuation.__table__
        columns = {c["name"]: c for c in inspector.get_columns(table.name)}
        assert set(columns) == set(table.columns.keys()) == {
            "id", "scheme_id", "reference_period", "metric", "value", "basis",
            "method", "source_file", "page", "parsed_at",
        }
        for name, column in table.columns.items():
            assert columns[name]["nullable"] == column.nullable
            assert str(columns[name]["type"]) == str(column.type.compile(engine.dialect))
        assert columns["value"]["type"].precision == 14
        assert columns["value"]["type"].scale == 4
        assert table.c.parsed_at.type.timezone is True
        assert inspector.get_pk_constraint(table.name)["constrained_columns"] == ["id"]
        assert [c["column_names"] for c in inspector.get_unique_constraints(table.name)] == [
            ["scheme_id", "reference_period", "metric"]
        ]
        assert {i["name"]: i["column_names"] for i in inspector.get_indexes(table.name)} == {
            "ix_scheme_reported_valuation_reference_period": ["reference_period"]
        }
        fk, = inspector.get_foreign_keys(table.name)
        assert (fk["constrained_columns"], fk["referred_table"], fk["referred_columns"]) == (
            ["scheme_id"], "schemes", ["id"]
        )
        assert {c["sqltext"] for c in inspector.get_check_constraints(table.name)} == {
            "metric IN ('pe', 'pb')",
            "basis IN ('trailing', 'forward', 'not_stated')",
            "method IN ('harmonic', 'weighted_average', 'not_stated')",
        }
        stock = {c["name"]: c for c in inspector.get_columns("stock_master")}
        # The four book value columns come from migration 0052, after the revision this test upgrades to.
        assert set(stock) == set(StockMaster.__table__.columns.keys()) - {
            "book_value_per_share", "book_value_as_of", "book_value_filing_ref", "book_value_basis"}
        for name in VALUATION_STOCK_COLUMNS:
            assert stock[name]["nullable"] is True
            assert str(stock[name]["type"]) == str(StockMaster.__table__.c[name].type)
    finally:
        engine.dispose()


def test_downgrade_drops_them(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, inspect

    path = tmp_path / "valuation-down-0047.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    assert (up := _alembic("upgrade", "0046")).returncode == 0, up.stderr
    engine = create_engine(f"sqlite:///{path}")
    try:
        before_tables = set(inspect(engine).get_table_names())
        before_stock = {c["name"] for c in inspect(engine).get_columns("stock_master")}
        assert (up := _alembic("upgrade", "0047")).returncode == 0, up.stderr
        assert (down := _alembic("downgrade", "0046")).returncode == 0, down.stderr
        assert set(inspect(engine).get_table_names()) == before_tables
        assert {c["name"] for c in inspect(engine).get_columns("stock_master")} == before_stock
        assert (again := _alembic("upgrade", "0047")).returncode == 0, again.stderr
    finally:
        engine.dispose()



def _composite_table_shape(inspector):
    return {name: {
        "columns": [(c["name"], str(c["type"]), c["nullable"], c["default"]) for c in inspector.get_columns(name)],
        "pk": inspector.get_pk_constraint(name), "fk": inspector.get_foreign_keys(name),
        "checks": inspector.get_check_constraints(name), "unique": inspector.get_unique_constraints(name),
        "indexes": inspector.get_indexes(name),
    } for name in ("scheme_rankings", "ranking_weights")}


def test_0048_upgrade_drops_only_composite_tables(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, inspect
    from app.db.base import Base
    path = tmp_path / "drop-composite-0048.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    assert (up := _alembic("upgrade", "0047")).returncode == 0, up.stderr
    engine = create_engine(f"sqlite:///{path}")
    try:
        before = set(inspect(engine).get_table_names())
        assert (up := _alembic("upgrade", "0048")).returncode == 0, up.stderr
        assert set(inspect(engine).get_table_names()) == before - {"scheme_rankings", "ranking_weights"}
        assert not {"scheme_rankings", "ranking_weights"} & set(Base.metadata.tables)
    finally:
        engine.dispose()


def test_0048_downgrade_recreates_exact_0034_tables_empty(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, inspect, text
    path = tmp_path / "restore-composite-0048.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    assert (up := _alembic("upgrade", "0047")).returncode == 0, up.stderr
    engine = create_engine(f"sqlite:///{path}")
    try:
        shape = _composite_table_shape(inspect(engine))
        with engine.connect() as conn:
            assert conn.execute(text("SELECT count(*) FROM ranking_weights")).scalar_one() == 1
        assert (up := _alembic("upgrade", "0048")).returncode == 0, up.stderr
        assert (down := _alembic("downgrade", "0047")).returncode == 0, down.stderr
        assert _composite_table_shape(inspect(engine)) == shape
        with engine.connect() as conn:
            for name in shape:
                assert conn.execute(text(f"SELECT count(*) FROM {name}")).scalar_one() == 0
        assert (again := _alembic("upgrade", "0048")).returncode == 0, again.stderr
    finally:
        engine.dispose()


def test_head_is_the_admin_core_migration(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'h.db'}")
    heads = _alembic("heads")
    assert heads.returncode == 0, heads.stderr
    assert heads.stdout.strip() == f"{HEAD_REVISION} (head)"




def test_head_is_the_request_guard_migration(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'h.db'}")
    heads = _alembic("heads")
    assert heads.returncode == 0, heads.stderr
    assert heads.stdout.strip() == f"{HEAD_REVISION} (head)"


def test_0053_upgrade_downgrade_upgrade_round_trip(tmp_path, monkeypatch):
    import sqlite3

    db_path = tmp_path / "goals53.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    assert _alembic("upgrade", "0052").returncode == 0
    conn = sqlite3.connect(db_path)
    conn.executemany(
        "INSERT INTO users (id, phone_number, created_at, primary_goal, primary_goals) "
        "VALUES (?, ?, '2026-09-01 10:00:00.000000', ?, ?)",
        [
            ("u1", "+919800000531", "family_management", '["family_management","consolidated_view"]'),
            ("u2", "+919800000532", None, None),
        ],
    )
    conn.commit()
    conn.close()

    up = _alembic("upgrade", "0053")
    assert up.returncode == 0, up.stderr
    conn = sqlite3.connect(db_path)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)")]
    goals = dict(conn.execute("SELECT id, primary_goals FROM users"))
    conn.close()
    assert "primary_goal" not in cols
    assert "primary_goals" in cols
    assert goals == {"u1": None, "u2": None}  # no old code maps to a new one

    down = _alembic("downgrade", "0052")
    assert down.returncode == 0, down.stderr
    conn = sqlite3.connect(db_path)
    cols = [r[1] for r in conn.execute("PRAGMA table_info(users)")]
    goals = dict(conn.execute("SELECT id, primary_goals FROM users"))
    conn.close()
    assert "primary_goal" in cols
    assert goals == {"u1": None, "u2": None}

    again = _alembic("upgrade", "head")
    assert again.returncode == 0, again.stderr


def test_admin_security_migration_preserves_audit_and_protects_checkpoints(monkeypatch):
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.exc import IntegrityError

    def load(name):
        path = Path(__file__).resolve().parents[1] / f"alembic/versions/{name}.py"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    engine = create_engine("sqlite://")
    core, security = load("0060_admin_core"), load("0061_admin_security_fixes")
    try:
        with engine.begin() as connection:
            operations = Operations(MigrationContext.configure(connection))
            monkeypatch.setattr(core, "op", operations)
            monkeypatch.setattr(security, "op", operations)
            core.upgrade()
            connection.execute(text("INSERT INTO admin_audit_log(actor_label,action,target,reason,at,prev_hash,hash) "
                                    "VALUES ('system','test.created','test','Test','2026-12-01','genesis','original')"))
            security.upgrade()
            assert "invited_at" in {c["name"] for c in inspect(connection).get_columns("admin_users")}
            connection.execute(text("INSERT INTO admin_audit_verifications(at,head_id,head_hash,ok) "
                                    "VALUES ('2026-12-02',1,'original',1)"))
            for sql in ("DELETE FROM admin_audit_verifications", "UPDATE admin_audit_verifications SET head_id=0"):
                with pytest.raises(IntegrityError, match="admin_audit_log_append_only"):
                    with connection.begin_nested():
                        connection.execute(text(sql))
            security.downgrade()
            assert connection.execute(text("SELECT hash FROM admin_audit_log")).scalar_one() == "original"
            assert "invited_at" not in {c["name"] for c in inspect(connection).get_columns("admin_users")}
            assert "admin_signin_sources" not in inspect(connection).get_table_names()
            core.downgrade()
    finally:
        engine.dispose()


@pytest.mark.postgres
def test_admin_security_postgres_migration_preserves_audit_and_blocks_truncate(monkeypatch):
    import importlib.util
    import os
    import uuid
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.exc import DBAPIError

    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    modules = []
    for name in ("0060_admin_core", "0061_admin_security_fixes"):
        path = Path(__file__).resolve().parents[1] / f"alembic/versions/{name}.py"
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        modules.append(module)
    core, security = modules
    schema = "admin_security_" + uuid.uuid4().hex
    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            operations = Operations(MigrationContext.configure(connection))
            monkeypatch.setattr(core, "op", operations)
            monkeypatch.setattr(security, "op", operations)
            core.upgrade()
            # Simulate the deployed, pre-review trigger set.
            connection.execute(text("DROP TRIGGER admin_audit_log_no_truncate ON admin_audit_log"))
            connection.execute(text("INSERT INTO admin_audit_log(actor_label,action,target,reason,at,prev_hash,hash) "
                                    "VALUES ('system','test.created','test','Test',now(),'genesis','original')"))
            security.upgrade()
            assert "invited_at" in {c["name"] for c in inspect(connection).get_columns("admin_users")}
            connection.execute(text("INSERT INTO admin_audit_verifications(at,head_id,head_hash,ok) "
                                    "VALUES (now(),1,'original',true)"))
            for sql in ("TRUNCATE admin_audit_log", "TRUNCATE admin_audit_verifications",
                        "DELETE FROM admin_audit_verifications", "UPDATE admin_audit_verifications SET head_id=0"):
                with pytest.raises(DBAPIError, match="admin_audit_log_append_only"):
                    with connection.begin_nested():
                        connection.execute(text(sql))
            security.downgrade()
            assert connection.execute(text("SELECT hash FROM admin_audit_log")).scalar_one() == "original"
            assert "admin_signin_sources" not in inspect(connection).get_table_names()
            core.downgrade()
            connection.execute(text(f'DROP SCHEMA "{schema}"'))
    finally:
        engine.dispose()


def test_p2a_schema_seed_and_roundtrip():
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text

    engine = create_engine("sqlite://")
    with engine.begin() as conn:
        for sql in (
            "CREATE TABLE schemes (id CHAR(32) PRIMARY KEY, name TEXT NOT NULL)",
            "CREATE TABLE household_members (id CHAR(32) PRIMARY KEY)",
            "CREATE TABLE admin_users (id CHAR(32) PRIMARY KEY)",
            "CREATE TABLE transactions (id CHAR(32) PRIMARY KEY, type VARCHAR(32))",
            "INSERT INTO schemes VALUES ('invented', 'Alpha')",
        ):
            conn.execute(text(sql))
        modules = []
        for name in ("0066_tax_tables", "0067_tax_rules_seed_2026_27"):
            path = Path(__file__).resolve().parents[1] / f"alembic/versions/{name}.py"
            assert path.exists(), f"missing migration {name}"
            assert "NUMBERED AT MERGE" not in path.read_text(encoding="utf-8")
            spec = importlib.util.spec_from_file_location(name, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            module.op = Operations(MigrationContext.configure(conn))
            module.upgrade()
            modules.append(module)
        assert {"tax_rules", "member_tax_profiles"} <= set(inspect(conn).get_table_names())
        assert conn.execute(text("SELECT name FROM schemes")).scalar_one() == "Alpha"
        rows = conn.execute(text("SELECT * FROM tax_rules")).mappings().all()
        assert len(rows) == 8
        assert all(r["status"] == "active" and r["version_label"] == "v2026.1" for r in rows)
        equity = next(r for r in rows if r["tax_class"] == "equity_oriented")
        assert str(equity["stcg_rate"]) == "0.2"
        assert equity["exemption_amount"] == 125000
        assert all("CA" in r["approval_note"] and "placeholder" in r["approval_note"].lower() for r in rows)
        for module in reversed(modules):
            module.downgrade()
        assert set(inspect(conn).get_table_names()) == {"schemes", "household_members", "admin_users", "transactions"}
        assert {c["name"] for c in inspect(conn).get_columns("schemes")} == {"id", "name"}


@pytest.fixture
def x1_search_columns_migration():
    import importlib.util

    path = BACKEND_DIR / "alembic/versions/0076_x1_scheme_search_columns.py"
    spec = importlib.util.spec_from_file_location("x1_search_columns", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    return migration


def test_x1_scheme_search_columns_sqlite_roundtrip(x1_search_columns_migration):
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import create_engine, inspect, text
    from sqlalchemy.exc import IntegrityError
    from app.models.reference import Scheme

    migration = x1_search_columns_migration
    assert migration.down_revision == "0075"
    engine = create_engine("sqlite://")
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE schemes (id TEXT PRIMARY KEY, name TEXT)"))
            connection.execute(text("INSERT INTO schemes VALUES ('synthetic', 'Preserved')"))
            with Operations.context(MigrationContext.configure(connection)):
                for _ in range(2):
                    migration.upgrade()
                    columns = {c["name"]: c for c in inspect(connection).get_columns("schemes")}
                    for name in ("option_kind", "family_key", "search_key"):
                        assert columns[name]["nullable"]
                        assert str(columns[name]["type"]) == str(Scheme.__table__.c[name].type)
                    indexes = {i["name"]: i["column_names"] for i in inspect(connection).get_indexes("schemes")}
                    for name in ("option_kind", "family_key", "search_key"):
                        assert indexes[f"ix_schemes_{name}"] == [name]
                    assert "ix_schemes_search_key_trgm" not in indexes
                    assert connection.execute(text("SELECT option_kind FROM schemes")).scalar_one() is None
                    for kind in ("growth", "idcw_payout", "idcw_reinvest", "bonus", "other"):
                        connection.execute(text("UPDATE schemes SET option_kind=:kind"), {"kind": kind})
                    with pytest.raises(IntegrityError), connection.begin_nested():
                        connection.execute(text("UPDATE schemes SET option_kind='invalid'"))
                    migration.downgrade()
                    assert {c["name"] for c in inspect(connection).get_columns("schemes")} == {"id", "name"}
                    assert connection.execute(text("SELECT name FROM schemes")).scalar_one() == "Preserved"
    finally:
        engine.dispose()


def _mira_columns_match(url):
    """The six Mira migrations build what the models describe: columns, optional or not, and indexes."""
    from sqlalchemy import create_engine, inspect
    from app.db.base import Base
    import app.models  # noqa: F401
    engine = create_engine(url)
    try:
        found = inspect(engine)
        tables = [t for t in Base.metadata.sorted_tables if t.name.startswith("mira_") or t.name == "user_reminders"]
        assert len(tables) == 21
        for table in tables:
            assert {c["name"]: c["nullable"] for c in found.get_columns(table.name)} == {c.name: c.nullable for c in table.columns}, table.name
            assert {i.name for i in table.indexes if i.name != "ix_mira_library_fts"} <= {i["name"] for i in found.get_indexes(table.name)}, table.name
            assert {(tuple(k["constrained_columns"]), k["referred_table"], (k["options"].get("ondelete") or "").upper()) for k in found.get_foreign_keys(table.name)} == {
                ((k.parent.name,), k.column.table.name, (k.ondelete or "").upper()) for k in table.foreign_keys}, table.name
    finally:
        engine.dispose()


def _mira_round_trip(url):
    for direction, revision in (("upgrade", "0104"), ("upgrade", "0111"), ("downgrade", "0104"), ("upgrade", "0111")):
        done = _alembic(direction, revision)
        assert done.returncode == 0, done.stderr[-2000:]
    _mira_columns_match(url)


def test_mira_migrations_up_and_down(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'mira.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    _mira_round_trip(url)


@pytest.mark.postgres
def test_mira_migrations_up_and_down_postgres(monkeypatch):
    import os
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    monkeypatch.setenv("DATABASE_URL", url)
    _mira_round_trip(url)


@pytest.mark.postgres
def test_account_deletion_leaves_no_mira_row(monkeypatch):
    import os
    from datetime import datetime, timezone
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from app.models.user import User
    from app.services.admin.user_data import prepare_erasure, remaining_account_rows
    from tests.services.mira.test_tables import seed_owned
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL unset")
    monkeypatch.setenv("DATABASE_URL", url)
    assert _alembic("upgrade", "0110").returncode == 0
    engine = create_engine(url)
    try:
        with Session(engine) as db:
            user = User(phone_number="+919000000099", created_at=datetime.now(timezone.utc))
            db.add(user)
            db.flush()
            seed_owned(db, user)
            user_id = user.id
            prepare_erasure(db, user_id)
            db.delete(user)
            db.flush()
            assert not remaining_account_rows(db, user_id)
            db.rollback()
    finally:
        engine.dispose()
