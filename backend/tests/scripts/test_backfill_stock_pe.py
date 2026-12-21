import json
from contextlib import nullcontext
from datetime import date

import pytest

from app.models.reference import FundPeMonthly, IndexPeMonthly, StockValuationMonthly
from scripts import backfill_stock_pe as runner
from tests.services.explore.test_valuation import MONTH, FakeArchive, archive


@pytest.fixture(autouse=True)
def session(db_session, monkeypatch):
    monkeypatch.setattr(runner, "SessionLocal", lambda: nullcontext(db_session))


def invoke(capsys, args, reader=None):
    assert runner.main(["--months", "1", *args], archive=reader or archive(), today=date(2026, 12, 21)) == 0
    output = capsys.readouterr().out
    assert len(output.splitlines()) == 1
    return json.loads(output)


def test_backfill_dry_run_writes_nothing(db_session, capsys):
    report = invoke(capsys, ["--dry-run"])
    assert report["written"] == 7 and report["null_pe"] == 1 and report["unmapped_symbols"] == 2
    assert all(db_session.query(model).count() == 0 for model in (StockValuationMonthly, IndexPeMonthly, FundPeMonthly))
    assert not db_session.new and not db_session.dirty and not db_session.deleted


def test_commit_writes_stock_and_index_rows(db_session, capsys):
    invoke(capsys, ["--commit"])
    invoke(capsys, ["--commit"])
    assert db_session.query(StockValuationMonthly).count() == 3
    assert db_session.query(IndexPeMonthly).count() == 4
    assert db_session.query(FundPeMonthly).count() == 0


def test_only_indices_writes_no_stock_rows(db_session, capsys):
    reader = archive()
    invoke(capsys, ["--commit", "--only", "indices"], reader)
    assert reader.calls == []
    assert db_session.query(StockValuationMonthly).count() == 0
    assert db_session.query(IndexPeMonthly).count() == 4


def test_only_stocks_writes_no_index_rows(db_session, capsys):
    invoke(capsys, ["--commit", "--only", "stocks"])
    assert db_session.query(StockValuationMonthly).count() == 3
    assert db_session.query(IndexPeMonthly).count() == 0


def test_months_without_file_reported(capsys):
    result = invoke(capsys, ["--dry-run", "--months", "3"], FakeArchive())
    assert result["months_requested"] == result["months_without_file"] == 3
    assert result["reader_configured"] is True


def test_current_month_skipped(capsys):
    reader = archive()
    invoke(capsys, ["--dry-run", "--months", "2"], reader)
    assert reader.calls == [MONTH, date(2026, 10, 1)]


def test_requires_a_mode():
    with pytest.raises(SystemExit) as error:
        runner.main([], today=date(2026, 12, 21))
    assert error.value.code == 2


def test_json_line_says_fund_pe_not_run(capsys):
    assert invoke(capsys, ["--commit"])["fund_pe"] == "not_run"


def test_builds_real_reader_without_injection(db_session, monkeypatch, capsys):
    readers = []

    def build(db, **kwargs):
        assert db is db_session
        readers.append(archive())
        return readers[-1]

    monkeypatch.setattr(runner, "NseValuationArchive", build)
    assert runner.main(["--months", "1", "--dry-run"], today=date(2026, 12, 21)) == 0
    assert json.loads(capsys.readouterr().out)["reader_configured"] is True
    assert readers[0].calls == [MONTH]


def test_reader_error_rolls_back_run(db_session, monkeypatch):
    db_session.commit()
    reader = archive()
    original = reader.stock_pe_file

    def read(month):
        if month != MONTH:
            raise RuntimeError("archive unavailable")
        return original(month)

    monkeypatch.setattr(reader, "stock_pe_file", read)
    with pytest.raises(RuntimeError, match="archive unavailable"):
        runner.main(["--months", "2", "--commit"], archive=reader, today=date(2026, 12, 21))
    assert db_session.query(StockValuationMonthly).count() == 0


@pytest.mark.parametrize("count", ["0", "-1"])
def test_months_must_be_positive(count):
    with pytest.raises(SystemExit) as error:
        runner.main(["--months", count, "--dry-run"])
    assert error.value.code == 2
