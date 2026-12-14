import asyncio
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.models.reference import Scheme
from scripts.backfill_scheme_search_columns import backfill_scheme_search_columns


def _complete_immediate(coroutine):
    # Mocked awaits complete immediately, so these unit tests need no event loop.
    with pytest.raises(StopIteration) as result:
        coroutine.send(None)
    return result.value.value


def test_review_2_refresh_is_logged_when_backfill_raises(monkeypatch, caplog):
    from scripts.jobs import refresh_scheme_master_daily as job

    result = SimpleNamespace(rows=6000, inserted=2, updated=3, deactivated=4)
    monkeypatch.setattr(job, "refresh_scheme_master", AsyncMock(return_value=result))

    def fail(db):
        raise RuntimeError("synthetic backfill failure")

    monkeypatch.setattr(job, "backfill_scheme_search_columns", fail)
    with caplog.at_level(logging.INFO, logger=job.__name__):
        _complete_immediate(job.main_async(object()))
    assert caplog.records[0].getMessage() == (
        "refresh_scheme_master_daily: rows=6000 inserted=2 updated=3 deactivated=4")
    assert caplog.records[1].levelno == logging.ERROR
    assert caplog.records[1].exc_info[0] is RuntimeError


def test_review_6_job_awaits_off_loop_backfill_commit(db_session, monkeypatch):
    from scripts import backfill_scheme_search_columns as backfill
    from scripts.jobs import refresh_scheme_master_daily as job

    db_session.add(Scheme(name="Synthetic Fund - Direct - Growth", amc_name="Synthetic AMC", sebi_category="Equity"))
    db_session.commit()
    monkeypatch.setattr(job, "refresh_scheme_master", AsyncMock(return_value=SimpleNamespace(
        rows=1, inserted=1, updated=0, deactivated=0)))
    commit = AsyncMock()
    monkeypatch.setattr(backfill, "commit_off_loop", commit, raising=False)

    def inline_commit():
        pytest.fail("async job committed on the event loop")

    monkeypatch.setattr(db_session, "commit", inline_commit)
    _complete_immediate(job.main_async(db_session))
    commit.assert_awaited_once_with(db_session)


def test_backfill_fills_all_live_rows(db_session):
    rows = [Scheme(name="Synthetic Equity - Direct - Growth", amc_name="Synthetic AMC", sebi_category="Equity"),
            Scheme(name="Synthetic Equity - Regular - IDCW", amc_name="Synthetic AMC", sebi_category="Equity"),
            Scheme(name="Closed", amc_name="Synthetic AMC", sebi_category="Equity", is_active=False)]
    db_session.add_all(rows)
    db_session.commit()
    assert backfill_scheme_search_columns(db_session) == 2
    assert [row.option_kind for row in rows] == ["growth", "idcw_payout", None]
    assert rows[0].family_key == rows[1].family_key == "synthetic amc:synthetic equity"
    assert rows[0].search_key == "synthetic equity direct growth synthetic amc"
    assert rows[2].search_key is None


def test_backfill_is_idempotent(db_session, monkeypatch):
    row = Scheme(name="Synthetic - Direct - Growth", amc_name="Synthetic AMC", sebi_category="Equity")
    db_session.add(row)
    db_session.commit()
    assert backfill_scheme_search_columns(db_session) == 1
    monkeypatch.setattr(db_session, "commit", lambda: (_ for _ in ()).throw(AssertionError("unchanged commit")))
    assert backfill_scheme_search_columns(db_session) == 0


def test_backfill_refreshes_changed_rows(db_session):
    row = Scheme(name="Old - Direct - Growth", amc_name="Synthetic AMC", sebi_category="Equity")
    db_session.add(row)
    db_session.commit()
    backfill_scheme_search_columns(db_session)
    row.name = "New - Regular - IDCW Reinvestment"
    db_session.commit()
    assert backfill_scheme_search_columns(db_session) == 1
    assert (row.option_kind, row.family_key, row.search_key) == (
        "idcw_reinvest", "synthetic amc:new", "new regular dividend reinvestment synthetic amc")


def test_scheme_master_job_fills_columns_for_a_new_scheme(db_session, monkeypatch):
    from app.services.analytics import scheme_master
    from app.services.analytics.scheme_universe import SchemeUniverseClient
    from scripts.jobs.refresh_scheme_master_daily import main_async

    text = ("Open Ended Schemes(Equity Scheme - Flexi Cap Fund)\nSynthetic AMC\n"
            "900001;-;-;Synthetic Equity Fund;Direct Plan;Growth;10;01-Dec-2026\n")
    monkeypatch.setattr(scheme_master, "MIN_ROWS", 1)
    fetch = AsyncMock(return_value=text)
    monkeypatch.setattr(SchemeUniverseClient, "_fetch_nav_all_text", fetch)
    asyncio.run(main_async(db_session))
    row = db_session.query(Scheme).filter_by(amfi_code="900001").one()
    assert (row.option_kind, row.family_key, row.search_key) == (
        "growth", "synthetic amc:synthetic equity", "synthetic equity direct growth synthetic amc")
    fetch.return_value = text.replace("Direct Plan;Growth", "Regular Plan;IDCW Reinvestment")
    asyncio.run(main_async(db_session))
    db_session.refresh(row)
    assert row.option_kind == "idcw_reinvest"
    assert row.family_key == "synthetic amc:synthetic equity"
    assert row.search_key == "synthetic equity regular dividend reinvestment synthetic amc"
