import json
from contextlib import nullcontext
from dataclasses import replace
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import event

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, SchemeHoldingHistory
from scripts import backfill_holdings_history as runner


class FakeReader:
    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    def read_month(self, amc, month):
        self.calls.append((amc, month))
        return self.rows.get(month)


@pytest.fixture
def setup(db_session, monkeypatch):
    scheme = Scheme(name="Example fund", amc_name="Example AMC", sebi_category="Debt")
    db_session.add(scheme)
    db_session.flush()
    holding = runner.ArchiveHolding(
        scheme_id=scheme.id, isin=None, name="Example bond", sector="Finance",
        weight_pct=Decimal("1.234"), shares=Decimal("12.3456"), market_value=Decimal("123.45"),
        rating_raw="AAA", rating_bucket="AAA", ytm=Decimal("7.1234"),
        maturity_date=date(2030, 3, 31), instrument_kind="bond",
    )
    monkeypatch.setattr(runner, "SessionLocal", lambda: nullcontext(db_session))
    return scheme, holding


def invoke(reader, mode, capsys, months=1):
    assert runner.main(
        ["--amc", "example", "--months", str(months), *mode],
        reader=reader, today=date(2026, 12, 7),
    ) == 0
    return json.loads(capsys.readouterr().out)


def test_dry_run_writes_nothing_and_prints_counts(db_session, setup, capsys):
    _, holding = setup
    before = {model: db_session.query(model).count() for model in (
        SchemeHoldingHistory, SchemeHolding, DisclosureBatch, Scheme,
    )}
    reader = FakeReader({date(2026, 11, 1): [holding]})
    result = invoke(reader, ["--dry-run"], capsys, months=36)
    assert result["rows_available"] == 1
    assert result["rows_written"] == 0
    assert result["months_without_archive"] == 35
    assert {model: db_session.query(model).count() for model in before} == before
    assert not db_session.new and not db_session.dirty
    assert reader.calls[0] == ("example", date(2026, 11, 1))
    assert reader.calls[-1] == ("example", date(2023, 12, 1))


def test_commit_writes_rows_with_run_id(db_session, setup, capsys):
    _, holding = setup
    reader = FakeReader({date(2026, 11, 1): [holding]})
    result = invoke(reader, ["--commit"], capsys)
    row = db_session.query(SchemeHoldingHistory).one()
    assert row.run_id == UUID(result["run_id"])
    assert row.month == date(2026, 11, 1)
    for field in holding.__dataclass_fields__:
        assert getattr(row, field) == getattr(holding, field)
    assert isinstance(row.weight_pct, Decimal)
    assert isinstance(row.shares, Decimal)
    assert isinstance(row.market_value, Decimal)
    assert isinstance(row.ytm, Decimal)
    assert result["rows_written"] == 1
    again = invoke(reader, ["--commit"], capsys)
    assert again["rows_written"] == 0
    assert again["scheme_months_skipped"] == 1
    assert db_session.query(SchemeHoldingHistory).count() == 1
    assert db_session.query(SchemeHoldingHistory).one().run_id == row.run_id
    assert db_session.query(SchemeHolding).count() == 0
    assert db_session.query(DisclosureBatch).count() == 0


def test_undo_removes_exactly_that_run(db_session, setup, capsys):
    scheme, holding = setup
    result = invoke(FakeReader({date(2026, 11, 1): [holding]}), ["--commit"], capsys)
    other_run = uuid4()
    for month, run_id in [(9, None), (10, other_run)]:
        db_session.add(SchemeHoldingHistory(
            scheme_id=scheme.id, month=date(2026, month, 1), name="Keep bond",
            weight_pct=Decimal("1"), market_value=Decimal("10"), run_id=run_id,
        ))
    db_session.commit()
    reader = FakeReader({})
    undone = invoke(reader, ["--undo", result["run_id"]], capsys)
    assert undone["rows_deleted"] == 1
    assert {row.run_id for row in db_session.query(SchemeHoldingHistory)} == {None, other_run}
    assert reader.calls == []
    assert invoke(reader, ["--undo", result["run_id"]], capsys)["rows_deleted"] == 0


@pytest.mark.parametrize("source", ["main", "history"])
def test_existing_month_is_skipped(db_session, setup, capsys, source):
    scheme, holding = setup
    if source == "history":
        db_session.add(SchemeHoldingHistory(
            scheme_id=scheme.id, month=date(2026, 11, 1), name="Existing bond",
            weight_pct=Decimal("2"), market_value=Decimal("20"),
        ))
    else:
        batch = DisclosureBatch(
            scheme_id=scheme.id, as_of_date=date(2026, 11, 30), amc_name="Example AMC",
            status=DisclosureBatchStatus.WRITTEN,
        )
        db_session.add(batch)
        db_session.flush()
        db_session.add(SchemeHolding(
            batch_id=batch.id, instrument_name="Existing bond", asset_type=AssetType.CASH_EQUIVALENT,
            pct_to_nav=Decimal("2"), market_value=Decimal("20"),
        ))
    db_session.commit()
    before = db_session.query(SchemeHoldingHistory).count()
    result = invoke(FakeReader({date(2026, 11, 1): [holding]}), ["--commit"], capsys)
    assert result["scheme_months_skipped"] == 1
    assert result["rows_written"] == 0
    assert db_session.query(SchemeHoldingHistory).count() == before


def test_house_without_archive_is_reported_not_failed(db_session, setup, capsys):
    result = invoke(FakeReader({}), ["--commit"], capsys, months=36)
    assert result["status"] == "no_archive"
    assert result["amc"] == "example"
    assert result["months_without_archive"] == 36
    assert result["rows_written"] == 0
    assert db_session.query(SchemeHoldingHistory).count() == 0


@pytest.mark.parametrize("isin", ["TEST00000001", None])
def test_duplicate_security_counts_match_commit(db_session, setup, capsys, caplog, isin):
    _, holding = setup
    holding = replace(holding, isin=isin)
    reader = FakeReader({date(2026, 11, 1): [holding, holding]})
    dry = invoke(reader, ["--dry-run"], capsys)
    assert dry["rows_available"] == 1
    assert dry["rows_colliding"] == 1
    assert db_session.query(SchemeHoldingHistory).count() == 0
    committed = invoke(reader, ["--commit"], capsys)
    assert committed["rows_available"] == dry["rows_available"]
    assert committed["rows_written"] == 1
    assert committed["rows_colliding"] == dry["rows_colliding"]
    assert db_session.query(SchemeHoldingHistory).count() == 1
    assert "1" in caplog.text and "skipped" in caplog.text


@pytest.mark.parametrize("modes", [["--undo", "invalid"], ["--commit", "--dry-run"]])
def test_invalid_cli_modes_exit_two(modes):
    with pytest.raises(SystemExit) as error:
        runner.main(["--amc", "example", *modes], today=date(2026, 12, 7))
    assert error.value.code == 2


def test_reader_failure_rolls_back_entire_run(db_session, setup):
    _, holding = setup
    db_session.commit()

    class FailingReader:
        def read_month(self, amc, month):
            if month == date(2026, 11, 1):
                return [holding]
            assert db_session.query(SchemeHoldingHistory).count() == 1
            raise RuntimeError("archive read failed")

    with pytest.raises(RuntimeError, match="archive read failed"):
        runner.main(["--amc", "example", "--months", "2", "--commit"],
                    reader=FailingReader(), today=date(2026, 12, 7))
    assert db_session.query(SchemeHoldingHistory).count() == 0
    assert not db_session.new and not db_session.dirty
    assert "all-or-nothing per run" in runner.__doc__


def test_dry_run_leaves_no_pending_changes(db_session, setup):
    _, holding = setup
    runner.run(db_session, FakeReader({date(2026, 11, 1): [holding]}), amc="example",
               months=1, today=date(2026, 12, 7), dry_run=True)
    assert not db_session.new and not db_session.dirty
    assert db_session.query(SchemeHoldingHistory).count() == 0


def test_existing_months_loaded_once_per_table(db_session, setup, capsys):
    scheme, holding = setup
    others = [Scheme(name=name, amc_name=scheme.amc_name, sebi_category="Debt")
              for name in ("Second fund", "Third fund")]
    db_session.add_all(others)
    db_session.flush()
    db_session.add(SchemeHoldingHistory(
        scheme_id=scheme.id, month=date(2026, 11, 1), name="Existing archive",
        weight_pct=Decimal("1"), market_value=Decimal("10"),
    ))
    batch = DisclosureBatch(scheme_id=others[0].id, as_of_date=date(2026, 11, 30),
                            amc_name=scheme.amc_name, status=DisclosureBatchStatus.WRITTEN)
    db_session.add(batch)
    db_session.flush()
    db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Existing main",
                                asset_type=AssetType.CASH_EQUIVALENT,
                                pct_to_nav=Decimal("1"), market_value=Decimal("10")))
    db_session.flush()
    rows = [holding, *(replace(holding, scheme_id=other.id) for other in others)]
    statements = []

    def capture(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", capture)
    try:
        result = invoke(FakeReader({date(2026, 11, 1): rows}), ["--commit"], capsys)
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert result["scheme_months_skipped"] == 2
    assert result["rows_written"] == 1
    assert sum("FROM scheme_holdings_history" in sql for sql in statements) == 1
    assert sum("FROM disclosure_batches" in sql for sql in statements) == 1


def test_undo_does_not_require_amc(db_session, setup, capsys):
    _, holding = setup
    committed = invoke(FakeReader({date(2026, 11, 1): [holding]}), ["--commit"], capsys)
    assert runner.main(["--undo", committed["run_id"]], today=date(2026, 12, 7)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["rows_deleted"] == 1
    assert result["amc"] is None
    assert db_session.query(SchemeHoldingHistory).count() == 0


def test_unconfigured_reader_has_no_run_id_or_writes(db_session, setup, capsys, monkeypatch):
    def unexpected_commit():
        pytest.fail("unconfigured reader must not commit")

    monkeypatch.setattr(db_session, "commit", unexpected_commit)
    assert runner.main(["--amc", "example", "--commit"], today=date(2026, 12, 7)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "no_archive"
    assert result["run_id"] is None
    assert result["reader_configured"] is False
    assert result["rows_written"] == 0
    assert db_session.query(SchemeHoldingHistory).count() == 0
    assert not db_session.new and not db_session.dirty


@pytest.mark.parametrize("mode", ["--commit", "--dry-run"])
def test_unknown_scheme_reports_one_line_and_rolls_back(db_session, setup, capsys, mode):
    _, holding = setup
    db_session.commit()
    missing_id = uuid4()
    reader = FakeReader({date(2026, 11, 1): [holding],
                         date(2026, 10, 1): [replace(holding, scheme_id=missing_id)]})
    assert runner.main(["--amc", "example", "--months", "2", mode],
                       reader=reader, today=date(2026, 12, 7)) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert len(output.err.splitlines()) == 1
    assert str(missing_id) in output.err
    assert "Unknown scheme_id" in output.err
    assert "Traceback" not in output.err
    assert db_session.query(SchemeHoldingHistory).count() == 0


class _StubSource:
    name = "bucket"

    def __init__(self, files):
        self.files = files

    def files_for_month(self, amc_name, month, **_):
        return self.files.get(month)


def _wired_scheme(db_session):
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
    assert "Quantum Mutual Fund" in AMC_DISCLOSURE_RESOLVERS
    scheme = Scheme(name="Quantum Example Fund - Direct", amc_name="Quantum Mutual Fund",
                    base_name="Quantum Example Fund", sebi_category="Equity Scheme - Flexi Cap Fund")
    db_session.add(scheme)
    db_session.flush()
    return scheme


def _wired_file(month_end):
    import io
    import openpyxl
    from app.services.analytics.portfolio_disclosure_backfill import MonthFile
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Quantum Example Fund"
    ws.append(["Name of the Instrument", "ISIN", "Industry", "Quantity", "Market Value (Rs. in Lakhs)", "% to NAV"])
    ws.append(["Equity & Equity related"])
    ws.append(["HDFC Bank Ltd", "INE040A01034", "Banks", 1000, 15, 100])
    ws.append(["Grand Total", None, None, None, 15, 100])
    buf = io.BytesIO()
    wb.save(buf)
    return MonthFile(buf.getvalue(), "s3://archive/portfolio-disclosures/quantum-mutual-fund/x.xlsx", month_end)


def test_cli_wires_the_archive_reader_dry_run_then_commit_then_idempotent(db_session, setup, capsys, monkeypatch):
    scheme = _wired_scheme(db_session)
    source = _StubSource({date(2024, 10, 1): [_wired_file(date(2024, 10, 31))]})
    monkeypatch.setattr(runner, "build_sources", lambda kind, **_: ([source], []))

    def call(mode):
        assert runner.main(["--amc", "quantum", "--months", "26", mode], today=date(2026, 12, 7)) == 0
        return json.loads(capsys.readouterr().out)

    dry = call("--dry-run")
    assert dry["reader_configured"] is True
    assert dry["reader"]["fund_house"] == "Quantum Mutual Fund"
    assert dry["rows_available"] == 1 and dry["rows_written"] == 0
    assert dry["months_without_archive"] == 25
    assert db_session.query(SchemeHoldingHistory).count() == 0
    committed = call("--commit")
    row = db_session.query(SchemeHoldingHistory).one()
    assert (row.scheme_id, row.month, row.run_id) == (scheme.id, date(2024, 10, 1), UUID(committed["run_id"]))
    assert committed["rows_written"] == 1
    again = call("--commit")
    assert again["rows_written"] == 0
    assert db_session.query(SchemeHoldingHistory).count() == 1


def test_cli_bucket_source_without_bucket_setting_says_so(db_session, setup, capsys, monkeypatch):
    monkeypatch.delenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", raising=False)
    assert runner.main(["--amc", "hdfc", "--months", "2", "--dry-run"], today=date(2026, 12, 7)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "no_archive" and result["reader_configured"] is False
    assert result["source_unavailable"] == ["bucket: PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET is not set"]


def test_cli_unknown_fund_house_is_one_line_error(db_session, setup, capsys, monkeypatch):
    monkeypatch.setattr(runner, "build_sources", lambda kind, **_: ([_StubSource({})], []))
    assert runner.main(["--amc", "nonexistent", "--dry-run"], today=date(2026, 12, 7)) == 1
    output = capsys.readouterr()
    assert output.out == "" and "matches no fund house" in output.err


@pytest.mark.parametrize("pace", ["-1", "nan"])
def test_cli_rejects_bad_pace(pace):
    with pytest.raises(SystemExit) as error:
        runner.main(["--amc", "hdfc", "--dry-run", "--pace-seconds", pace], today=date(2026, 12, 7))
    assert error.value.code == 2


@pytest.mark.parametrize("mode", ["--commit", "--dry-run"])
def test_amc_still_required_for_forward_modes(mode):
    with pytest.raises(SystemExit) as error:
        runner.main([mode], today=date(2026, 12, 7))
    assert error.value.code == 2
