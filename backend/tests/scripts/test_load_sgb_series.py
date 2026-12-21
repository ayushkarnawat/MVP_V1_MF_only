import csv
import importlib.util
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.assets import GoldDetail
from app.models.metals import SgbSeries
from app.services.admin import reference
from app.services.gold.sgb_schedule import interest_dates
from scripts.jobs.load_sgb_series import CSV_PATH, UnconfirmedTranche, derived_tranches, load, read_series


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    SgbSeries.__table__.create(engine)
    with Session(engine, autoflush=False) as session:
        yield session
    engine.dispose()


def source_rows():
    with CSV_PATH.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(line for line in stream if not line.startswith("#")))


def write_rows(tmp_path, rows):
    path = tmp_path / "series.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=source_rows()[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_loader_reads_67_rows_and_67_unique_isins(db):
    assert load(db, on=date(2026, 12, 10)) == 67
    assert load(db, on=date(2026, 12, 10)) == 0
    rows = db.scalars(select(SgbSeries)).all()
    assert len(rows) == len({r.isin for r in rows}) == 67
    by_code = {r.tranche_code: r for r in rows}
    assert by_code["1"].issue_date == date(2015, 11, 30)
    assert by_code["1"].issue_price == Decimal("2684")
    assert by_code["1"].rate_pct == Decimal("2.75")
    assert not by_code["1"].is_active
    assert by_code["66"].issue_date == date(2023, 12, 28)
    assert (by_code["66"].issue_price, by_code["66"].online_price) == (Decimal("6199"), Decimal("6149"))
    assert (by_code["67"].issue_price, by_code["67"].online_price) == (Decimal("6263"), Decimal("6213"))
    assert by_code["67"].maturity_date == date(2032, 2, 21)
    assert by_code["67"].is_active
    draft = Path(__file__).resolve().parents[3] / "Docs/gold-real-estate/research/data/2026-12-10-sgb-series-draft.csv"
    assert CSV_PATH.read_bytes() == draft.read_bytes()


@pytest.mark.parametrize("field", ["issue_price_inr_per_g", "sub_open", "sub_close"])
def test_loader_refuses_tranche_without_price_or_subscription_window(db, tmp_path, field):
    rows = source_rows()[:2]
    rows[1][field] = ""
    with pytest.raises(UnconfirmedTranche):
        load(db, write_rows(tmp_path, rows))
    assert db.scalars(select(SgbSeries)).all() == []


def test_loader_refuses_unreviewed_tranche(db, tmp_path):
    row = source_rows()[0]
    row["tranche_no"] = "68"
    with pytest.raises(UnconfirmedTranche):
        load(db, write_rows(tmp_path, [row]))


@pytest.mark.parametrize("field", ["tranche_no", "isin"])
def test_loader_rejects_duplicate_identity_before_writing(db, tmp_path, field):
    rows = source_rows()[:2]
    rows[1][field] = rows[0][field]
    rows[1]["issue_date_confirmed_by_redemption_pr"] = "Y"
    with pytest.raises(UnconfirmedTranche, match="Duplicate tranche or ISIN"):
        load(db, write_rows(tmp_path, rows))
    assert db.scalars(select(SgbSeries)).all() == []


def test_issue_date_derived_from_subscription_window_and_flagged(db, tmp_path):
    load(db)
    rows = {r.tranche_code: r for r in db.scalars(select(SgbSeries))}
    assert {int(code) for code, row in rows.items() if row.issue_date_derived} == {58, 59, 62, 63, 64, 65, 66}
    assert all(not rows[str(code)].issue_date_derived for code in (1, 2, 5, 25, 60, 61, 67))
    for row in rows.values():
        if row.issue_date_derived:
            assert 3 <= (row.issue_date - row.subscription_to).days <= 8
    row = source_rows()[65]
    for issue in ("2023-12-24", "2023-12-31"):
        row["issue_date"] = issue
        with pytest.raises(UnconfirmedTranche):
            read_series(write_rows(tmp_path, [row]))


@pytest.mark.parametrize("issue", ["2023-12-25", "2023-12-30"])
def test_derived_issue_window_bounds_are_inclusive(tmp_path, issue):
    row = source_rows()[65]
    row["issue_date"] = issue
    assert read_series(write_rows(tmp_path, [row]))[0].issue_date == date.fromisoformat(issue)


def test_derived_flag_listed_for_admin(db, tmp_path, monkeypatch):
    load(db)
    assert len(derived_tranches(db)) == 7
    monkeypatch.setattr(reference, "_access", lambda *args: None)
    admin_rows = reference.rows(db, None, "sgb_series", status="derived")
    assert len(admin_rows) == 7
    assert all(row["issue_date_derived"] for row in admin_rows)
    assert all(isinstance(row["issue_price"], str) for row in admin_rows)
    # A later reviewed confirmation replaces the date and its derived schedule.
    confirmed = source_rows()[65]
    confirmed["issue_date"] = "2023-12-29"
    confirmed["issue_date_confirmed_by_redemption_pr"] = "Y"
    load(db, write_rows(tmp_path, [confirmed]))
    row = db.scalar(select(SgbSeries).where(SgbSeries.tranche_code == "66"))
    original_id = row.id
    assert row.issue_date == date(2023, 12, 29)
    assert row.maturity_date == date(2031, 12, 29)
    assert not row.issue_date_derived
    assert len(derived_tranches(db)) == 6
    load(db)  # The old derived seed must not undo the confirmation.
    assert row.id == original_id
    assert row.issue_date == date(2023, 12, 29)
    assert row.first_premature_date == date(2028, 12, 29)
    assert row.interest_dates[-1] == "2031-12-29"
    assert not row.issue_date_derived


def test_first_premature_date_and_interest_dates_derived(db):
    load(db)
    row = db.scalar(select(SgbSeries).where(SgbSeries.tranche_code == "61"))
    assert row.first_premature_date == date(2027, 8, 30)
    assert row.interest_dates == [day.isoformat() for day in interest_dates(row.issue_date, row.maturity_date)]
    assert row.interest_dates[:3] == ["2023-02-28", "2023-08-30", "2024-02-29"]
    assert len(row.interest_dates) == 16
    assert row.interest_dates[-1] == "2030-08-30"


def test_migration_matches_model_and_restricts_referenced_series(monkeypatch):
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    import sqlalchemy as sa

    path = next((Path(__file__).resolve().parents[2] / "alembic/versions").glob("*_gre_sgb.py"))
    spec = importlib.util.spec_from_file_location("gre_sgb_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite://")
    @event.listens_for(engine, "connect")
    def foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
    with engine.begin() as connection:
        # Isolate the added FK from unrelated user tables and their migrations.
        sa.Table("gold_details", sa.MetaData(), sa.Column("asset_id", sa.Uuid(), primary_key=True),
                 sa.Column("sgb_series_id", sa.Uuid())).create(connection)
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
        migration.upgrade()
        assert {c["name"] for c in inspect(connection).get_columns("sgb_series")} == set(SgbSeries.__table__.columns.keys())
        fk = next(fk for fk in inspect(connection).get_foreign_keys("gold_details") if fk["referred_table"] == "sgb_series")
        assert fk["options"]["ondelete"] == "RESTRICT"
        model_fk = next(iter(GoldDetail.__table__.c.sgb_series_id.foreign_keys))
        assert model_fk.ondelete == "RESTRICT"
        with Session(connection) as session:
            load(session)
            row = session.scalar(select(SgbSeries).where(SgbSeries.tranche_code == "67"))
            from uuid import uuid4
            connection.execute(sa.text("INSERT INTO gold_details (asset_id, sgb_series_id) VALUES (:asset, :series)"),
                               {"asset": uuid4().hex, "series": row.id.hex})
            with pytest.raises(IntegrityError):
                with connection.begin_nested():
                    connection.execute(sa.delete(SgbSeries).where(SgbSeries.id == row.id))
            connection.execute(sa.text("DELETE FROM gold_details"))
        migration.downgrade()
        assert "sgb_series" not in inspect(connection).get_table_names()
        assert not inspect(connection).get_foreign_keys("gold_details")
    engine.dispose()
