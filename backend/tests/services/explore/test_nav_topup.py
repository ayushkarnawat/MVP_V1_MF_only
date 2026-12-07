import os
from datetime import datetime
from zoneinfo import ZoneInfo
from datetime import date
from decimal import Decimal
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import AsyncMock, Mock

import httpx
import pytest

from app.models.reference import NavHistory, Scheme

TODAY = date(2026, 12, 7)
NAV_TEXT = ("Open Ended Schemes(Equity Scheme - Flexi Cap Fund)\nInvented AMC\n"
            "900001;INFTEST00001;-;Invented Growth Fund;12.3456;07-Dec-2026\n")


@pytest.fixture(autouse=True)
def small_amfi_fixture(monkeypatch):
    from scripts.jobs import explore_nav_topup as job
    from app.services.dashboard import nav
    monkeypatch.setattr(job, "MIN_ROWS", 1, raising=False)
    monkeypatch.setattr(nav, "_fetch_nav_history", AsyncMock(return_value=[]))


def amfi_row(code, nav, nav_date):
    from app.services.explore.nav_topup import AmfiRow
    return AmfiRow(amfi_code=code, nav=nav, nav_date=nav_date, isin=None,
                   name="Invented Growth Fund", amc_name="Invented AMC", sebi_category="Equity")


def scheme(db, code="900001", active=True):
    row = Scheme(amfi_code=code, name="Invented Growth Fund", amc_name="Invented AMC",
                 sebi_category="Equity", is_active=active)
    db.add(row)
    db.commit()
    return row


def test_topup_inserts_one_row_per_live_series(db_session):
    from app.services.explore.nav_topup import topup_prices
    live = scheme(db_session)
    scheme(db_session, "900002", False)
    rows = [amfi_row("900001", Decimal("12.3456"), TODAY),
            amfi_row("900002", Decimal("20"), TODAY),
            amfi_row("900001", Decimal("0"), TODAY),
            amfi_row("900001", Decimal("20"), date(2026, 12, 8))]
    report = topup_prices(db_session, rows, TODAY)
    assert (report.inserted, report.skipped, report.unknown_scheme) == (1, 3, 0)
    stored = db_session.query(NavHistory).one()
    assert (stored.scheme_id, stored.date, stored.nav) == (live.id, TODAY, Decimal("12.3456"))


def test_topup_is_idempotent(db_session):
    from app.services.explore.nav_topup import topup_prices
    scheme(db_session)
    rows = [amfi_row("900001", Decimal("12.3456"), TODAY)] * 2
    assert topup_prices(db_session, rows, TODAY).inserted == 1
    report = topup_prices(db_session, rows, TODAY)
    assert (report.inserted, report.skipped) == (0, 2)
    assert db_session.query(NavHistory).count() == 1


def test_unknown_scheme_counted_not_raised(db_session):
    from app.services.explore.nav_topup import topup_prices
    report = topup_prices(db_session, [amfi_row("999999", Decimal("10"), TODAY)], TODAY)
    assert (report.inserted, report.skipped, report.unknown_scheme) == (0, 0, 1)


def test_job_registered_and_scheduled_at_0617():
    from app.services.admin.job_catalog import CATALOG
    job = next(j for j in CATALOG if j.name == "explore-nav-topup")
    assert (job.schedule, job.expected_minutes, job.argv) == (
        "17 6 * * *", 30, ("scripts/jobs/explore_nav_topup.py",))
    root = Path(__file__).resolve().parents[4]
    cron = (root / "deploy/leapswitch/crontab.leapswitch").read_text(encoding="utf-8")
    line = next(line for line in cron.splitlines() if "explore-nav-topup" in line)
    assert line.split() == ["17", "6", "*", "*", "*", "$RUN", "explore-nav-topup",
                            "scripts/jobs/explore_nav_topup.py"]
    assert "record_start" in (root / "deploy/leapswitch/scripts/run-job.sh").read_text()


def test_job_reuses_saved_amfi_file(db_session, tmp_path, monkeypatch):
    from scripts.jobs import explore_nav_topup as job
    scheme(db_session)
    cache = tmp_path / "nav_all.txt"
    cache.write_text("Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Net Asset Value;Date\n"
                     "Open Ended Schemes(Equity Scheme - Flexi Cap Fund)\nInvented AMC\n"
                     "900001;INFTEST00001;-;Invented Growth Fund;12.3456;07-Dec-2026\n")
    stamp = datetime(2026, 12, 7, 6, 15, tzinfo=ZoneInfo("Asia/Kolkata")).timestamp()
    os.utime(cache, (stamp, stamp))
    assert job.run(db_session, today=TODAY, cache_path=cache).inserted == 1


def test_job_admin_route_requires_login(client):
    assert client.get("/admin/api/jobs").status_code == 401


def test_job_downloads_once_and_inserts_complete_file(db_session):
    from scripts.jobs import explore_nav_topup as job
    scheme(db_session)
    download = Mock(return_value=NAV_TEXT)
    report = job.run(db_session, today=TODAY, downloader=download)
    download.assert_called_once_with()
    assert (report.inserted, report.skipped, report.unknown_scheme) == (1, 0, 0)
    assert db_session.query(NavHistory).one().nav == Decimal("12.3456")


def test_download_failure_exits_nonzero_logs_the_traceback_and_writes_nothing(db_session, monkeypatch, caplog):
    from scripts.jobs import explore_nav_topup as job
    scheme(db_session)
    download = Mock(side_effect=httpx.ReadError("invented interrupted download\npartial body"))
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    assert job.main([], today=TODAY, downloader=download) == 1
    download.assert_called_once_with()
    record = next(r for r in caplog.records if "explore-nav-topup failed" in r.getMessage())
    assert record.exc_info is not None and record.exc_info[0] is httpx.ReadError  # the failure email can be diagnosed
    assert "may already be stored" in record.getMessage()
    assert db_session.query(NavHistory).count() == 0


def test_supplied_file_never_downloads(db_session, tmp_path):
    from scripts.jobs import explore_nav_topup as job
    scheme(db_session)
    path = tmp_path / "supplied.txt"
    path.write_text(NAV_TEXT, encoding="utf-8")
    download = Mock(side_effect=AssertionError("unexpected download"))
    assert job.run(db_session, today=TODAY, cache_path=path, downloader=download).inserted == 1
    download.assert_not_called()


def test_default_downloader_reuses_scheme_master_client(db_session, monkeypatch):
    from unittest.mock import AsyncMock
    from app.services.analytics.scheme_universe import SchemeUniverseClient
    from scripts.jobs import explore_nav_topup as job
    scheme(db_session)
    download = AsyncMock(return_value=NAV_TEXT)
    monkeypatch.setattr(SchemeUniverseClient, "_fetch_nav_all_text", download)
    assert job.run(db_session, today=TODAY).inserted == 1
    download.assert_awaited_once_with()


def test_truncated_amfi_exits_nonzero_and_inserts_nothing(db_session, monkeypatch):
    from scripts.jobs import explore_nav_topup as job
    scheme(db_session)
    monkeypatch.setattr(job, "MIN_ROWS", 5000, raising=False)
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    assert job.main([], today=TODAY, downloader=lambda: NAV_TEXT) == 1
    assert db_session.query(NavHistory).count() == 0


def test_stale_amfi_exits_nonzero_and_inserts_nothing(db_session, monkeypatch):
    from scripts.jobs import explore_nav_topup as job
    fund = scheme(db_session)
    db_session.add(NavHistory(scheme_id=fund.id, date=TODAY, nav=Decimal("10")))
    db_session.commit()
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    stale = NAV_TEXT.replace("07-Dec-2026", "01-Dec-2026")
    assert job.main([], today=TODAY, downloader=lambda: stale) == 1
    assert [(r.date, r.nav) for r in db_session.query(NavHistory).all()] == [(TODAY, Decimal("10"))]


@pytest.mark.parametrize("cli", [True, False])
def test_main_reads_supplied_file(db_session, monkeypatch, tmp_path, cli):
    from scripts.jobs import explore_nav_topup as job
    scheme(db_session)
    cache = tmp_path / "nav.txt"
    cache.write_text(NAV_TEXT, encoding="utf-8")
    monkeypatch.setattr(job, "SessionLocal", lambda: nullcontext(db_session))
    download = Mock(side_effect=AssertionError("must use supplied file"))
    args = ["--file", str(cache)] if cli else []
    kwargs = {} if cli else {"cache_path": cache}
    assert job.main(args, today=TODAY, downloader=download, **kwargs) == 0
    assert db_session.query(NavHistory).one().nav == Decimal("12.3456")


def test_j1_fills_shallow_history_using_configured_depth(db_session, monkeypatch):
    from scripts.jobs import explore_nav_topup as job
    from app.services.dashboard import nav
    fund = scheme(db_session)
    db_session.add_all([NavHistory(scheme_id=fund.id, date=TODAY.replace(day=i), nav=Decimal("10"))
                        for i in range(1, 4)])
    db_session.commit()
    monkeypatch.setattr(job, "get_setting", lambda *a, **kw: 5, raising=False)
    deep = scheme(db_session, "900002")
    db_session.add_all([NavHistory(scheme_id=deep.id, date=TODAY.replace(day=i), nav=Decimal("10"))
                        for i in range(1, 6)])
    db_session.commit()
    fetch = AsyncMock(return_value=[(date(2026, 11, 30), Decimal("9"))])
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    assert job.run(db_session, today=TODAY, downloader=lambda: NAV_TEXT).inserted == 1
    assert db_session.query(NavHistory).filter_by(scheme_id=fund.id).count() == 5
    fetch.assert_awaited_once_with("900001")
