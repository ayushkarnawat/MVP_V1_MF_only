"""Fix round 2 (9 Dec 2026): one transient niftyindices.com failure (nifty50_equal_weight, 9 Dec) marked the whole
benchmark-daily run 'attention'. A live re-run of the same request from the laptop returned the full, clean series,
so the fetch is retried with a pause, and the daily job (not this function) decides whether to raise an alert."""
import asyncio
import logging
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import httpx

import app.services.analytics.nse_indices_client as nse_module
from app.models.enums import BenchmarkIndex, BenchmarkReturnType
from app.services.analytics.nse_indices_client import ensure_index_history_fresh
from tests.services.analytics.test_nse_indices_client import _session

_ROWS = [(date(2026, 12, 8), Decimal("59464.51"))]


def _run(fetch, **kwargs):
    db = _session()
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    nse_module._fetched_from.clear()
    with patch.object(nse_module, "_fetch_tri_history", new=fetch), patch.object(nse_module.asyncio, "sleep", new=fake_sleep):
        ok = asyncio.run(ensure_index_history_fresh(
            db, BenchmarkIndex.NIFTY_50, date(2026, 11, 1), date(2026, 12, 9),
            return_type=BenchmarkReturnType.TRI, fresh_within=timedelta(0), **kwargs))
    return ok, sleeps, db


def test_a_single_failed_fetch_is_retried_after_a_pause_and_then_succeeds(caplog):
    fetch = AsyncMock(side_effect=[httpx.ReadTimeout("slow"), _ROWS])
    caplog.set_level(logging.INFO)

    ok, sleeps, _ = _run(fetch, retry_delays=(5.0, 20.0))

    assert ok is True
    assert fetch.await_count == 2
    assert sleeps == [5.0]
    assert not any("_ALERT" in m for m in caplog.messages)


def test_after_every_retry_fails_the_failure_is_reported_with_its_cause(caplog):
    fetch = AsyncMock(side_effect=ValueError("Expecting value: line 1 column 1"))

    ok, sleeps, _ = _run(fetch, retry_delays=(5.0, 20.0))

    assert ok is False
    assert fetch.await_count == 3
    assert sleeps == [5.0, 20.0]
    assert "BENCHMARK_ALERT index=nifty_50 reason=fetch_failed error=ValueError" in caplog.messages


def test_the_job_can_ask_for_a_failure_line_that_is_not_an_alert(caplog):
    fetch = AsyncMock(side_effect=httpx.ConnectError("reset"))

    ok, _, _ = _run(fetch, retry_delays=(), alert=False)

    assert ok is False
    assert fetch.await_count == 1
    assert not any("_ALERT" in m for m in caplog.messages)
    assert "BENCHMARK_FETCH_FAILED index=nifty_50 reason=fetch_failed error=ConnectError" in caplog.messages


def test_an_empty_answer_is_retried_too():
    fetch = AsyncMock(side_effect=[[], _ROWS])

    ok, sleeps, _ = _run(fetch, retry_delays=(1.0,))

    assert ok is True and sleeps == [1.0]


def test_without_retry_delays_analytics_keeps_its_single_attempt():
    fetch = AsyncMock(side_effect=httpx.ConnectError("reset"))

    ok, sleeps, _ = _run(fetch)

    assert ok is False and fetch.await_count == 1 and sleeps == []
