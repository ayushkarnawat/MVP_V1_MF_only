import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models.price_index import PriceIndexSeries
from scripts.jobs.load_price_index import FORM, PortalClient, load


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    PriceIndexSeries.__table__.create(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture
def snapshots():
    # Only the CSV was checked in. Wrap its recorded cells in a test envelope;
    # this is deliberately not claimed to be a recorded portal JSON response.
    path = Path(__file__).resolve().parents[3] / "Docs/gold-real-estate/research/data/2026-12-10-nhb-residex-5-cities.csv"
    grouped = {}
    for cell in csv.DictReader(path.open(encoding="utf-8")):
        if cell["city"] != "Pune":
            continue
        base = cell["index_code"].split("_")[1]
        period = cell["period_end"]
        row = grouped.setdefault(base, {}).setdefault(period, {"period": period})
        row["HFC_INDEX" if cell["index_code"].endswith("ASSESS") else "UC_INDEX"] = cell["value"]
    return {base: {"data": list(rows.values())} for base, rows in grouped.items()}


def run(db, snapshots, vintage=date(2026, 12, 10)):
    return load(db, cities={"2": "Pune"}, vintage=vintage,
                post=lambda url, data: snapshots[url.split("/")[-2].removeprefix("Dashboard")])


def test_loader_posts_form_with_chkbefore1718_1(db, snapshots):
    calls = []
    def post(url, data):
        calls.append((url, data))
        return snapshots[url.split("/")[-2].removeprefix("Dashboard")]
    load(db, cities={"2": "Pune"}, vintage=date(2026, 12, 10), post=post)
    assert len(calls) == 3
    for url, data in calls:
        assert url.endswith("/Get_NHBResiCersai_PriceTrend")
        assert data == {"reporttype": "CITY", "lookup": "BOTH_INDEX", "cityid": "2",
            "pincode": "0", "wardid": "0", "pricemtdid": "2", "locid": "0", "chkbefore1718": "1"}


def test_raw_json_kept_for_audit_and_assessment_only(db, snapshots):
    assert run(db, snapshots) == 104
    rows = db.scalars(select(PriceIndexSeries)).all()
    assert {row.index_code for row in rows} == {"NHB_BY2013_ASSESS", "NHB_BY2018_ASSESS", "NHB_BY2024_ASSESS"}
    full = [row for row in rows if 'snapshots' in row.raw_payload]
    assert len(full) == 1
    assert full[0].raw_payload == {'snapshots': snapshots}
    for row in rows:
        if row is full[0]:
            continue
        ref = row.raw_payload['snapshot_ref']
        target = db.get(PriceIndexSeries, (ref['index_code'], ref['geo_code'],
                        date.fromisoformat(ref['period_end']), date.fromisoformat(ref['vintage'])))
        assert target is full[0]
    assert run(db, snapshots) == 0


def test_key_includes_vintage_so_revisions_coexist(db, snapshots):
    run(db, snapshots)
    snapshots["BY2024"]["data"][-1]["HFC_INDEX"] = "999.25"
    assert run(db, snapshots, date(2026, 12, 11)) == 1
    rows = db.scalars(select(PriceIndexSeries).where(PriceIndexSeries.index_code == "NHB_BY2024_ASSESS",
        PriceIndexSeries.period_end == date(2026, 6, 30))).all()
    assert len(rows) == 2
    assert max(row.value for row in rows) == Decimal("999.25")


@pytest.mark.parametrize("mode", ["failed_call", "schema_change", "missing_quarter", "stale"])
def test_alert_on_failed_call_schema_change_or_missing_quarter(db, snapshots, capsys, mode):
    def post(url, data):
        base = url.split("/")[-2].removeprefix("Dashboard")
        if mode == "failed_call":
            raise OSError("offline")
        if mode == "schema_change":
            return {"unexpected": []}
        result = snapshots[base]
        if base == "BY2024":
            result["data"].pop(-2 if mode == "missing_quarter" else -1)
        return result
    with pytest.raises(ValueError):
        load(db, cities={"2": "Pune"}, vintage=date(2026, 12, 10), post=post,
             expected_quarter=date(2026, 6, 30))
    assert "PRICE_INDEX_ALERT" in capsys.readouterr().out
    assert db.scalars(select(PriceIndexSeries)).all() == []


def test_portal_client_uses_home_cookie_user_agent_and_form(monkeypatch):
    requests = []
    class Response:
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def read(self): return b'{"data": []}'
    class Opener:
        def open(self, request, timeout):
            requests.append(request)
            return Response()
    monkeypatch.setattr("scripts.jobs.load_price_index.build_opener", lambda *handlers: Opener())
    client = PortalClient()
    assert client.post("https://residex.nhbonline.org.in/test", FORM) == {"data": []}
    assert requests[0].full_url == "https://residex.nhbonline.org.in/"
    assert "Mozilla" in requests[1].get_header("User-agent")
    assert requests[1].get_header("Content-type") == "application/x-www-form-urlencoded"
    assert b"chkbefore1718=1" in requests[1].data


def test_migration_matches_model_and_downgrades(monkeypatch):
    import importlib.util
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import inspect

    path = Path(__file__).resolve().parents[2] / "alembic/versions/0089_gre_price_index.py"
    spec = importlib.util.spec_from_file_location("gre_price_index_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(connection)))
        migration.upgrade()
        inspector = inspect(connection)
        assert {c["name"] for c in inspector.get_columns("price_index_series")} == set(PriceIndexSeries.__table__.columns.keys())
        assert inspector.get_pk_constraint("price_index_series")["constrained_columns"] == ["index_code", "geo_code", "period_end", "vintage"]
        migration.downgrade()
        assert "price_index_series" not in inspect(connection).get_table_names()
    engine.dispose()


def test_same_day_revision_alert_preserves_old_values(db, snapshots, capsys):
    run(db, snapshots)
    snapshots["BY2024"]["data"][-1]["HFC_INDEX"] = "999.25"
    with pytest.raises(ValueError):
        run(db, snapshots)
    assert "PRICE_INDEX_ALERT" in capsys.readouterr().out
    assert len(db.scalars(select(PriceIndexSeries)).all()) == 104


def test_all_five_recorded_cities_assessment_cells_load(db):
    from collections import defaultdict
    path = Path(__file__).resolve().parents[3] / "Docs/gold-real-estate/research/data/2026-12-10-nhb-residex-5-cities.csv"
    snapshots = defaultdict(dict)
    for cell in csv.DictReader(path.open(encoding="utf-8")):
        if cell["index_code"].endswith("ASSESS"):
            base = cell["index_code"].split("_")[1]
            snapshots[(cell["city"], base)][cell["period_end"]] = cell["value"]
    cities = {"2": "Pune", "1": "Mumbai", "113": "Delhi", "23": "Bengaluru", "18": "Hyderabad"}
    def post(url, data):
        base = url.split("/")[-2].removeprefix("Dashboard")
        return {"data": [{"period": end, "HFC_INDEX": value}
                         for end, value in snapshots[(cities[data["cityid"]], base)].items()]}
    assert load(db, cities=cities, vintage=date(2026, 12, 10), post=post) == 520


def test_missing_previously_loaded_quarter_alerts(db, snapshots, capsys):
    run(db, snapshots)
    snapshots["BY2018"]["data"].pop()
    with pytest.raises(ValueError):
        run(db, snapshots, date(2026, 12, 11))
    assert "PRICE_INDEX_ALERT" in capsys.readouterr().out


def test_revision_keeps_one_full_city_payload_per_vintage(db, snapshots):
    run(db, snapshots)
    snapshots['BY2024']['data'][-1]['HFC_INDEX'] = '999'
    assert run(db, snapshots, date(2026, 12, 11)) == 1
    rows = db.scalars(select(PriceIndexSeries)).all()
    assert len([row for row in rows if 'snapshots' in row.raw_payload]) == 2
    assert run(db, snapshots, date(2026, 12, 11)) == 0


def test_main_passes_expected_quarter(monkeypatch):
    from contextlib import nullcontext
    from scripts.jobs import load_price_index as job
    seen = {}
    class Client:
        def post(self, url, data):
            raise AssertionError('No network')
    class Database:
        def commit(self): pass
    def load_(db, **kwargs):
        seen.update(kwargs)
        return 0
    monkeypatch.setattr(job, 'PortalClient', Client)
    monkeypatch.setattr(job, 'SessionLocal', lambda: nullcontext(Database()))
    monkeypatch.setattr(job, 'load', load_)
    assert job.main(['--city', '2', 'Pune', '--expected-quarter', '2026-06-30']) == 0
    assert seen['expected_quarter'] == date(2026, 6, 30)


def test_expected_quarter_defaults_to_latest_quarter_after_publication_lag():
    from scripts.jobs.load_price_index import expected_quarter
    assert expected_quarter(date(2026, 12, 10)) == date(2026, 6, 30)
    assert expected_quarter(date(2026, 12, 31)) == date(2026, 9, 30)
