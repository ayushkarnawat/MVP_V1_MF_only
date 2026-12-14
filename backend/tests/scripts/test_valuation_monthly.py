from contextlib import nullcontext
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.models.reference import FundPeMonthly, IndexPeMonthly, StockValuationMonthly
from scripts.jobs import valuation_monthly as job
from tests.services.explore.test_valuation import MONTH, FakeArchive, archive, seed_fund, stage


@pytest.fixture(autouse=True)
def session(db_session, monkeypatch):
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))


def test_default_month_is_previous_complete_month():
    reader = archive()
    assert job.main([], today=date(2026, 12, 21), archive=reader) == 0
    assert reader.calls == [MONTH]


def test_job_end_to_end_writes_stock_index_and_fund_rows(db_session):
    fund = seed_fund(db_session)
    assert job.main([], today=date(2026, 12, 21), archive=archive()) == 0
    assert db_session.query(StockValuationMonthly).count() == 3
    assert db_session.query(IndexPeMonthly).count() == 4
    row = db_session.get(FundPeMonthly, (fund.id, MONTH))
    assert row.pe == Decimal("23.333333") and row.coverage_pct == Decimal("70")


def test_missing_stock_file_exits_1_and_writes_no_fund_rows(db_session, caplog):
    seed_fund(db_session)
    stage(db_session)
    assert job.main([], today=date(2026, 12, 21), archive=FakeArchive()) == 1
    assert "VALUATION_ALERT stock_pe_file_missing month=2026-11" in caplog.text
    assert db_session.query(FundPeMonthly).count() == 0


def test_missing_index_does_not_fail(db_session, caplog):
    reader = archive()
    reader.indices = {}
    seed_fund(db_session)
    assert job.main([], today=date(2026, 12, 21), archive=reader) == 0
    assert "VALUATION_ALERT" in caplog.text
    assert db_session.query(FundPeMonthly).count() == 1


def test_dry_run_writes_nothing(db_session):
    seed_fund(db_session)
    stage(db_session)
    before = db_session.query(StockValuationMonthly).count()
    assert job.main(["--dry-run"], today=date(2026, 12, 21), archive=archive()) == 0
    assert db_session.query(StockValuationMonthly).count() == before
    assert db_session.query(IndexPeMonthly).count() == db_session.query(FundPeMonthly).count() == 0
    assert not db_session.new and not db_session.dirty and not db_session.deleted


def test_dry_run_empty_database_exits_0(db_session, caplog):
    caplog.set_level("INFO", logger=job.__name__)
    reader = archive()
    reader.indices.update({(key, MONTH): (date(2026, 11, 30), Decimal("22"))
                           for key in ("nifty_500", "nifty_largemidcap_250")})
    assert job.main(["--dry-run"], today=date(2026, 12, 21), archive=reader) == 0
    assert "valuation-monthly nothing to compute month=2026-11" in caplog.text
    assert "VALUATION_ALERT" not in caplog.text
    assert db_session.query(StockValuationMonthly).count() == 0


def test_dry_run_with_funds_but_no_stored_stock_rows_still_alerts(db_session, caplog):
    seed_fund(db_session)
    assert job.main(["--dry-run"], today=date(2026, 12, 21), archive=archive()) == 1
    assert "stock_pe_file_missing" in caplog.text
    assert db_session.query(StockValuationMonthly).count() == 0


def test_missing_download_on_empty_database_exits_1(db_session, caplog):
    assert job.main([], today=date(2026, 12, 21), archive=FakeArchive()) == 1
    assert "VALUATION_ALERT stock_pe_file_missing month=2026-11" in caplog.text


def test_explicit_month():
    reader = archive()
    assert job.main(["--month", "2026-11"], today=date(2027, 1, 21), archive=reader) == 0
    assert reader.calls == [MONTH]


@pytest.mark.parametrize("month", ["bad", "2026-13", "2026-11-01", "2026-1"])
def test_invalid_month_exits_two(month):
    with pytest.raises(SystemExit) as error:
        job.main(["--month", month], today=date(2026, 12, 21), archive=archive())
    assert error.value.code == 2


def test_job_catalogue_and_crontab_agree():
    from app.services.admin.job_catalog import CATALOG
    spec = next(item for item in CATALOG if item.name == "valuation-monthly")
    assert spec.schedule == "15 7 21 * *"
    assert spec.expected_minutes == 60
    assert spec.argv == ("scripts/jobs/valuation_monthly.py",)
    lines = (Path(__file__).resolve().parents[3] / "deploy/leapswitch/crontab.leapswitch").read_text().splitlines()
    line = next(line for line in lines if "$RUN valuation-monthly " in line)
    assert line.split()[:5] == ["15", "7", "21", "*", "*"]
    assert line.endswith(spec.argv[0])
