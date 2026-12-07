import importlib.util
import io
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, inspect, select
from sqlalchemy import text

from app.models.admin import AdminUser
from app.models.reference import SectorMap
from app.services.admin import reference
from app.services.explore.sectors import canonical_sector


@pytest.mark.parametrize("raw", [None, "", "  "])
def test_blank_sector_does_not_touch_database(raw):
    from unittest.mock import Mock
    db = Mock()
    assert canonical_sector(db, raw) == ""
    assert db.mock_calls == []


def test_mapped_case_variant_wins(db_session):
    db_session.add_all([
        SectorMap(raw_sector="BANKING", canonical_sector="BANKING", status="unmapped"),
        SectorMap(raw_sector="Banking", canonical_sector="Banks", status="mapped"),
    ])
    assert canonical_sector(db_session, "BANKING") == "Banks"


def test_missing_row_after_insert_returns_cleaned_sector(db_session, monkeypatch):
    monkeypatch.setattr(db_session, "scalar", lambda statement: None)
    assert canonical_sector(db_session, "  New Industry  ") == "New Industry"


@pytest.mark.parametrize("override", [False, True])
def test_proposal_cli_uses_environment_or_override(tmp_path, monkeypatch, capsys, override):
    from scripts.propose_sector_map import main
    url = f"sqlite:///{tmp_path / 'source.db'}"
    engine = create_engine(url)
    with engine.begin() as db:
        db.execute(text("CREATE TABLE scheme_holdings (sector_raw TEXT)"))
        db.execute(text("INSERT INTO scheme_holdings VALUES ('Banking')"))
    engine.dispose()
    monkeypatch.setenv("DATABASE_URL", "invalid://must-not-use" if override else url)
    output = tmp_path / "proposal.csv"
    argv = ["propose_sector_map.py", "--output", str(output)]
    if override:
        argv += ["--database-url", url]
    monkeypatch.setattr("sys.argv", argv)
    main()
    assert output.read_text() == "raw_sector,canonical_sector,status\nBanking,Banks,unmapped\n"
    captured = capsys.readouterr()
    assert url not in captured.out + captured.err


def test_proposal_cli_missing_table_exits_clearly(tmp_path, monkeypatch, capsys):
    from scripts.propose_sector_map import main
    url = f"sqlite:///{tmp_path / 'empty.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    output = tmp_path / "proposal.csv"
    monkeypatch.setattr("sys.argv", ["propose_sector_map.py", "--database-url", url, "--output", str(output)])
    with pytest.raises(SystemExit) as exc:
        main()
    assert str(exc.value) == "scheme_holdings table does not exist; run database migrations first."
    assert url not in str(exc.value) + capsys.readouterr().err
    assert not output.exists()


def test_no_placeholder_proposal_is_shipped():
    assert not (Path(__file__).resolve().parents[3] / "scripts/sector_map_proposed.csv").exists()


def test_five_spellings_map_to_one(db_session):
    spellings = ["Banks", "Banking", "Bank", "Banking Services", "Commercial Banks"]
    db_session.add_all([SectorMap(raw_sector=raw, canonical_sector="Banks", status="mapped") for raw in spellings])
    db_session.flush()
    assert {canonical_sector(db_session, raw) for raw in spellings} == {"Banks"}
    assert canonical_sector(db_session, "  BANKING   Services ") == "Banks"


def test_unknown_returns_cleaned_text_and_records_it(db_session):
    assert canonical_sector(db_session, "  New   Industry\n") == "New Industry"
    assert canonical_sector(db_session, "  New Industry ") == "New Industry"
    row = db_session.scalars(select(SectorMap)).one()
    assert (row.raw_sector, row.canonical_sector, row.status) == ("New Industry", "New Industry", "unmapped")


def test_admin_tab_lists_unmapped_only(db_session):
    actor = AdminUser(name="Invented Owner", email="sector@example.test", role="owner", status="active")
    db_session.add_all([actor, SectorMap(raw_sector="Bank", canonical_sector="Banks", status="mapped")])
    canonical_sector(db_session, "Novel Sector")
    db_session.flush()
    result = reference.rows(db_session, actor, "sector_map")
    assert len(result) == 1
    assert result[0]["raw_sector"] == "Novel Sector"
    assert result[0]["status"] == "unmapped"
    assert reference.rows(db_session, actor, "sector_map", status="mapped") == result


def test_sector_map_migration_round_trip():
    path = Path(__file__).resolve().parents[3] / "alembic/versions/x0_rawsector_x0_sector_map.py"
    spec = importlib.util.spec_from_file_location("sector_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            assert "sector_map" in inspect(connection).get_table_names()
            migration.downgrade()
            assert "sector_map" not in inspect(connection).get_table_names()
            migration.upgrade()
            assert inspect(connection).get_unique_constraints("sector_map")[0]["column_names"] == ["raw_sector"]


def test_seed_proposal_reads_distinct_sectors_without_writing():
    from scripts.propose_sector_map import write_proposal
    engine = create_engine("sqlite://")
    output = io.StringIO()
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE scheme_holdings (sector_raw TEXT)"))
        connection.execute(text("INSERT INTO scheme_holdings VALUES ('Banking'), ('Banking'), (' New  Industry '), (NULL)"))
        assert write_proposal(connection, output) == 2
        assert connection.scalar(text("SELECT count(*) FROM scheme_holdings")) == 4
        assert inspect(connection).get_table_names() == ["scheme_holdings"]
    assert output.getvalue().splitlines() == [
        "raw_sector,canonical_sector,status",
        "New Industry,New Industry,unmapped",
        "Banking,Banks,unmapped",
    ]


def test_explore_has_no_float_usage():
    import ast
    root = Path(__file__).resolve().parents[3] / "app/services/explore"
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            assert not (isinstance(node, ast.Name) and node.id == "float")
            assert not (isinstance(node, ast.Constant) and isinstance(node.value, float))
