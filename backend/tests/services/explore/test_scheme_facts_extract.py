import ast
import importlib.util
import io
from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import Session

from app.models.reference import Scheme, SchemeFacts
from app.services.explore import scheme_facts_extract as facts


FIXTURES = Path(__file__).parent / "fixtures"
TODAY = date(2026, 11, 15)


def document(name):
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_exit_load_one_percent_within_a_year():
    result = facts.extract_facts("Exit Load: 1% if redeemed within 1 year", "sid")
    assert result.exit_load == [{"days_max": 365, "pct": "1.00"}]
    dated = facts.extract_facts(document("aurora_sid.txt"), "sid")
    assert dated.exit_load == [{"days_max": 365, "pct": "1.00", "effective": "2026-10-01"}]


def test_nil_exit_load():
    result = facts.extract_facts(document("meadow_kim.txt"), "kim")
    assert result.exit_load == [{"days_max": None, "pct": "0.00"}]
    assert result.redemption_days == 2
    assert result.riskometer == "Low to Moderate"
    assert result.benchmark_name == "Invented Liquid Index"


def test_exit_load_multiple_slabs():
    result = facts.extract_facts("Exit Load: 1% if redeemed within 1 year; Nil thereafter", "kim")
    assert result.exit_load == [{"days_max": 365, "pct": "1.00"}, {"days_max": None, "pct": "0.00"}]


def test_launch_date_and_minimums_parsed():
    result = facts.extract_facts(document("aurora_sid.txt"), "sid")
    assert result.launch_date == date(2018, 3, 14)
    assert result.min_lumpsum == Decimal("5000")
    assert result.min_sip == Decimal("500")
    assert isinstance(result.min_lumpsum, Decimal)
    assert result.lock_in_months == 36
    assert result.as_of == date(2026, 10, 31)
    assert result.objective.startswith("To seek long-term")


def test_unknown_fields_stay_none_not_guessed():
    result = facts.extract_facts("Copper Balanced Fund\nReturns: 12%", "factsheet")
    for field in ("launch_date", "objective", "min_lumpsum", "min_sip", "lock_in_months",
                  "exit_load", "redemption_days", "riskometer", "benchmark_name",
                  "manager_quals", "source_url", "as_of"):
        assert getattr(result, field) is None
    assert facts.extract_facts("Exit Load: see addendum", "kim").exit_load is None


def test_manager_qualifications():
    result = facts.extract_facts(document("copper_factsheet.txt"), "factsheet")
    assert result.manager_quals == [{"name": "Mira Example", "qualifications": "MBA, CFA"}]


class FakeSource:
    def __init__(self, documents=()):
        self.documents = dict(documents)

    def list_documents(self):
        return [facts.Document.from_key(key, "fixture-bucket") for key in self.documents]

    def read(self, doc):
        return self.documents[doc.key].encode("utf-8")


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Scheme.__table__.create(engine)
    SchemeFacts.__table__.create(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def scheme(db, name="Aurora Equity Fund", amc="Aurora Mutual Fund"):
    row = Scheme(id=uuid4(), name=name + " - Direct Growth", base_name=name,
                 amc_name=amc, sebi_category="Equity")
    db.add(row)
    db.flush()
    return row


def test_no_source_status(db):
    fund = scheme(db)
    assert facts.refresh_scheme_facts(db, FakeSource(), today=TODAY) == 1
    assert db.get(SchemeFacts, fund.id).extraction_status == "no_source"


def test_runner_matches_fund_not_whole_house_and_is_idempotent(db):
    fund = scheme(db)
    other = scheme(db, "Aurora Income Fund")
    source = FakeSource([
        ("scheme-docs/aurora-mutual-fund/sid/2026-10/aurora.txt", document("aurora_sid.txt")),
        ("scheme-docs/aurora-mutual-fund/sid/2027-01/future.txt", "Scheme: Aurora Equity Fund\nMinimum SIP: INR 900"),
    ])
    for _ in range(2):
        assert facts.refresh_scheme_facts(db, source, today=TODAY) == 2
    assert db.query(SchemeFacts).count() == 2
    result = db.get(SchemeFacts, fund.id)
    assert result.min_sip == Decimal("500")
    assert result.source_url == "s3://fixture-bucket/scheme-docs/aurora-mutual-fund/sid/2026-10/aurora.txt"
    assert result.extraction_status == "extracted"
    assert db.get(SchemeFacts, other.id).extraction_status == "no_source"


def test_multi_scheme_document_is_scoped(db):
    fund = scheme(db)
    other = scheme(db, "Aurora Income Fund")
    source = FakeSource([("scheme-docs/aurora-mutual-fund/kim/2026-10/combined.txt",
                          document("aurora_sid.txt") + "\nScheme: Aurora Income Fund\nMinimum SIP: INR 200")])
    facts.refresh_scheme_facts(db, source, today=TODAY)
    assert db.get(SchemeFacts, fund.id).min_sip == Decimal("500")
    assert db.get(SchemeFacts, other.id).min_sip == Decimal("200")
    assert db.get(SchemeFacts, other.id).exit_load is None


@pytest.mark.parametrize("bucket", [None, "", "   "])
def test_missing_bucket_is_quiet_noop(db, monkeypatch, caplog, bucket):
    scheme(db)
    if bucket is None:
        monkeypatch.delenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", raising=False)
    else:
        monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", bucket)
    monkeypatch.setattr(facts, "build_s3_client", lambda: pytest.fail("must not build S3 client"))
    with caplog.at_level("INFO"):
        assert facts.refresh_scheme_facts(db, today=TODAY) == 0
    assert db.query(SchemeFacts).count() == 0
    assert len(caplog.records) == 1


def test_s3_source_lists_pages_and_closes_body(monkeypatch):
    key = "scheme-docs/aurora-mutual-fund/sid/2026-10/aurora.txt"
    body = io.BytesIO(b"Scheme: Aurora Equity Fund")

    class Client:
        def get_paginator(self, operation):
            assert operation == "list_objects_v2"
            return self

        def paginate(self, **kwargs):
            assert kwargs == {"Bucket": "fixture-bucket", "Prefix": "scheme-docs/"}
            return [{}, {"Contents": [{"Key": key}, {"Key": "scheme-docs/bad"}]}]

        def get_object(self, **kwargs):
            assert kwargs == {"Bucket": "fixture-bucket", "Key": key}
            return {"Body": body}

    monkeypatch.setattr(facts, "build_s3_client", Client)
    source = facts.S3DocumentSource("fixture-bucket")
    docs = list(source.list_documents())
    assert len(docs) == 1
    assert source.read(docs[0]) == b"Scheme: Aurora Equity Fund"
    assert body.closed


def test_migration_round_trip():
    path = Path(__file__).parents[3] / "alembic/versions/x0_facts_x0_scheme_facts.py"
    spec = importlib.util.spec_from_file_location("facts_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = create_engine("sqlite://")
    Scheme.__table__.create(engine)
    with engine.begin() as conn:
        migration.op = Operations(MigrationContext.configure(conn))
        migration.upgrade()
        columns = {col["name"] for col in inspect(conn).get_columns("scheme_facts")}
        assert columns == set(SchemeFacts.__table__.columns.keys())
        migration.downgrade()
        assert "scheme_facts" not in inspect(conn).get_table_names()
        migration.upgrade()
    engine.dispose()


def test_job_registration():
    from app.services.admin.job_catalog import CATALOG

    job = next(job for job in CATALOG if job.name == "scheme-facts-extract")
    assert job.schedule == "0 3 * * 0"
    assert "scripts/jobs/scheme_facts_extract.py" in job.argv
    root = Path(__file__).parents[4]
    cron = (root / "deploy/leapswitch/crontab.leapswitch").read_text(encoding="utf-8")
    assert any(line.split() == ["0", "3", "*", "*", "0", "$RUN", "scheme-facts-extract",
                               "scripts/jobs/scheme_facts_extract.py"] for line in cron.splitlines())


def test_explore_has_no_float_money_paths():
    for path in Path(facts.__file__).parent.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert not any(isinstance(node, ast.Constant) and isinstance(node.value, float)
                       or isinstance(node, ast.Name) and node.id == "float"
                       for node in ast.walk(tree)), path.name


@pytest.mark.parametrize("failure", [OSError("S3 unavailable"), b"\xff", b"%PDF-broken"])
def test_bad_document_does_not_abort_run(db, caplog, failure):
    fund = scheme(db)
    bad = "scheme-docs/aurora-mutual-fund/sid/2026-11/bad.txt"
    good = "scheme-docs/aurora-mutual-fund/sid/2026-10/good.txt"

    class Source(FakeSource):
        def read(self, doc):
            if doc.key == bad:
                if isinstance(failure, Exception):
                    raise failure
                return failure
            return super().read(doc)

    source = Source([(bad, ""), (good, document("aurora_sid.txt"))])
    assert facts.refresh_scheme_facts(db, source, today=TODAY) == 1
    db.commit()
    db.expire_all()
    assert db.get(SchemeFacts, fund.id).min_sip == Decimal("500")
    assert any(record.levelname == "WARNING" and bad in record.message for record in caplog.records)


def test_partial_document_preserves_existing_values(db):
    fund = scheme(db)
    old = SchemeFacts(scheme_id=fund.id, min_sip=Decimal("500"),
                      exit_load=[{"days_max": 365, "pct": "1.00"}], extraction_status="extracted")
    db.add(old)
    db.flush()
    source = FakeSource([("scheme-docs/aurora-mutual-fund/factsheet/2026-11/new.txt",
                          "Scheme: Aurora Equity Fund\nRiskometer: High")])
    facts.refresh_scheme_facts(db, source, today=TODAY)
    assert old.min_sip == Decimal("500")
    assert old.exit_load == [{"days_max": 365, "pct": "1.00"}]
    assert old.riskometer == "High"


def test_missing_document_leaves_extracted_row_untouched(db):
    fund = scheme(db)
    old = SchemeFacts(scheme_id=fund.id, min_sip=Decimal("500"),
                      extraction_status="extracted", source_url="s3://old/sid", as_of=date(2026, 10, 31))
    db.add(old)
    db.flush()
    before = {column.name: getattr(old, column.name) for column in SchemeFacts.__table__.columns}
    facts.refresh_scheme_facts(db, FakeSource(), today=TODAY)
    assert {name: getattr(old, name) for name in before} == before


@pytest.mark.parametrize("label, attr, following", [
    ("Riskometer", "riskometer", "Benchmark: Nifty 50"),
    ("Objective", "objective", "Riskometer: High"),
    ("Benchmark", "benchmark_name", "As of: 31 October 2026"),
])
def test_blank_field_does_not_take_next_label(label, attr, following):
    result = facts.extract_facts(f"Scheme: Example\n{label}: \t\n{following}", "sid")
    assert getattr(result, attr) is None


@pytest.mark.parametrize("raw, expected", [
    ("", None), ("Rs. ,,,", None), ("Rs. 1000000000000", None),
    ("Rs. " + "9" * 5000, None), ("न्यूनतम राशि", None),
    ("₹ 1,000", Decimal("1000")), ("INR 999999999999.99", Decimal("999999999999.99")),
])
def test_odd_amount_text_is_safe(raw, expected):
    result = facts.extract_facts(f"Minimum SIP: {raw}", "sid")
    assert result.min_sip == expected


@pytest.mark.parametrize("raw", ["1001 months", "100 years", "9" * 5000 + " months"])
def test_lock_in_months_are_bounded(raw):
    assert facts.extract_facts(f"Lock-in: {raw}", "sid").lock_in_months is None


def test_oversized_redemption_and_exit_load_numbers_do_not_raise():
    huge = "9" * 5000
    result = facts.extract_facts(f"Redemption: {huge} days\nExit Load: 1% if redeemed within {huge} years", "sid")
    assert result.redemption_days is None
    assert result.exit_load is None


@pytest.mark.parametrize("declared", [True, False])
def test_s3_document_size_is_bounded(monkeypatch, caplog, declared):
    cap = 25 * 1024 * 1024

    class Body:
        closed = False
        reads = []

        def read(self, size=None):
            self.reads.append(size)
            return b"x" * (cap + 1)

        def close(self):
            self.closed = True

    body = Body()

    class Client:
        def get_object(self, **kwargs):
            return {"Body": body, **({"ContentLength": cap + 1} if declared else {})}

    monkeypatch.setattr(facts, "build_s3_client", Client)
    doc = facts.Document.from_key("scheme-docs/aurora/sid/2026-10/huge.pdf", "fixture-bucket")
    with pytest.raises(ValueError, match="25 MB"):
        facts.S3DocumentSource("fixture-bucket").read(doc)
    assert body.closed
    assert body.reads == ([] if declared else [cap + 1])
    assert any(doc.key in record.message and record.levelname == "WARNING" for record in caplog.records)


def test_scheme_facts_cron_columns_align():
    cron = (Path(__file__).parents[4] / "deploy/leapswitch/crontab.leapswitch").read_text(encoding="utf-8")
    line = next(line for line in cron.splitlines() if "$RUN scheme-facts-extract" in line)
    neighbour = next(line for line in cron.splitlines() if "$RUN fund-managers-monthly" in line)
    assert line.startswith("0  3  *  *  0")
    assert line.index("$RUN") == neighbour.index("$RUN")
    assert line.index("scripts/") == neighbour.index("scripts/")


@pytest.mark.parametrize("raw, expected", [
    ("Rs 100 and in multiples of Re 1", Decimal("100")),
    ("Rs. 1,000 and in multiples of Rs. 100 thereafter", Decimal("1000")),
    ("Rs 1 lakh", None), ("Rs 2 crore", None),
])
def test_minimum_amount_wording(raw, expected):
    assert facts.extract_facts(f"Minimum SIP: {raw}", "sid").min_sip == expected


def test_multiline_objective_and_exit_load_are_complete():
    text = ("Objective: To seek growth\n  through equity investments.\nRiskometer: High\n"
            "Exit Load: 1% if redeemed within 1 year;\n Nil thereafter\nBenchmark: Example Index")
    result = facts.extract_facts(text, "sid")
    assert result.objective == "To seek growth through equity investments."
    assert result.exit_load == [{"days_max": 365, "pct": "1.00"}, {"days_max": None, "pct": "0.00"}]
    assert result.benchmark_name == "Example Index"


def test_runner_preloads_existing_facts(db):
    for name in ("Aurora Equity Fund", "Aurora Income Fund", "Aurora Balanced Fund"):
        fund = scheme(db, name)
        db.add(SchemeFacts(scheme_id=fund.id, extraction_status="extracted"))
    db.commit()
    statements = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT") and "scheme_facts" in statement:
            statements.append(statement)

    event.listen(db.bind, "before_cursor_execute", capture)
    try:
        facts.refresh_scheme_facts(db, FakeSource(), today=TODAY)
    finally:
        event.remove(db.bind, "before_cursor_execute", capture)
    assert len(statements) == 1


@pytest.mark.parametrize("versions, expected", [
    ([("sid", "2026-10", "01", "old", 100), ("kim", "2026-10", "31", "new", 200)], 100),
    ([("kim", "2026-10", "01", "old", 100), ("factsheet", "2026-10", "31", "new", 200)], 100),
    ([("sid", "2026-10", "01", "z", 100), ("sid", "2026-10", "31", "a", 200)], 200),
    ([("sid", "2026-10", "31", "old", 100), ("factsheet", "2026-11", "01", "new", 200)], 200),
])
def test_document_priority_within_month(db, versions, expected):
    fund = scheme(db)
    source = FakeSource([
        (f"scheme-docs/aurora-mutual-fund/{kind}/{month}/{name}.txt",
         f"Scheme: Aurora Equity Fund\nAs of: {month}-{day}\nMinimum SIP: INR {value}")
        for kind, month, day, name, value in versions
    ])
    facts.refresh_scheme_facts(db, source, today=TODAY)
    assert db.get(SchemeFacts, fund.id).min_sip == Decimal(expected)
