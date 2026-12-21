import asyncio
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock

import httpx
import pytest

from app.models.reference import NavHistory
from app.services.dashboard import nav
from tests.services.explore.test_nav_topup import scheme
from scripts.jobs.backfill_scheme_nav_history import schemes_needing_backfill

TODAY = date(2026, 12, 7)


def test_fund_with_one_row_is_still_needs_backfill(db_session):
    fund = scheme(db_session)
    db_session.add(NavHistory(scheme_id=fund.id, date=TODAY, nav=Decimal("10")))
    db_session.commit()
    assert [s.id for s in schemes_needing_backfill(db_session, today=TODAY)] == [fund.id]
    assert nav.history_deep_scheme_ids(db_session, [fund.id], today=TODAY) == set()


def test_depth_uses_setting_and_counts_dates(db_session, monkeypatch):
    fund = scheme(db_session)
    db_session.add_all([NavHistory(scheme_id=fund.id, date=TODAY - timedelta(days=i),
                                  nav=Decimal("10")) for i in range(60)])
    db_session.commit()
    assert nav.history_deep_scheme_ids(db_session, [fund.id], today=TODAY) == {fund.id}
    monkeypatch.setattr(nav, "get_setting", lambda db, key, default, **kw: 61)
    assert schemes_needing_backfill(db_session, today=TODAY)[0].id == fund.id


def test_warm_nav_history_limits_concurrency_to_20(db_session, monkeypatch):
    funds = [scheme(db_session, str(900000 + i)) for i in range(45)]
    active = peak = 0

    async def fetch(code):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0)
        active -= 1
        return []

    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    assert asyncio.run(nav.warm_nav_history(db_session, funds, today=TODAY, min_depth=60, concurrency=20)) == (45, 0)
    assert peak == 20


def test_one_retry_on_failure(db_session, monkeypatch):
    fund = scheme(db_session)
    fetch = AsyncMock(side_effect=[httpx.ConnectError("invented failure"), []])
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    monkeypatch.setattr(nav.asyncio, "sleep", AsyncMock())
    assert asyncio.run(nav.warm_nav_history(db_session, [fund], today=TODAY, min_depth=60, retry_errors=True)) == (1, 0)
    assert fetch.await_count == 2


def test_retry_stops_after_second_failure(db_session, monkeypatch):
    fund = scheme(db_session)
    fetch = AsyncMock(side_effect=httpx.ConnectError("invented failure"))
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    monkeypatch.setattr(nav.asyncio, "sleep", AsyncMock())
    assert asyncio.run(nav.warm_nav_history(db_session, [fund], today=TODAY, min_depth=60, retry_errors=True)) == (1, 1)
    assert fetch.await_count == 2


def test_warm_one_row_fetches_but_deep_history_skips(db_session, monkeypatch):
    fund = scheme(db_session)
    db_session.add(NavHistory(scheme_id=fund.id, date=TODAY, nav=Decimal("10")))
    db_session.commit()
    fetch = AsyncMock(return_value=[])
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    assert asyncio.run(nav.warm_nav_history(db_session, [fund], today=TODAY, min_depth=60)) == (1, 0)
    db_session.add_all([NavHistory(scheme_id=fund.id, date=TODAY - timedelta(days=i),
                                  nav=Decimal("10")) for i in range(1, 60)])
    db_session.commit()
    assert asyncio.run(nav.warm_nav_history(db_session, [fund], today=TODAY, min_depth=60)) == (0, 0)
    assert fetch.await_count == 1


def test_default_warming_skips_recent_shallow_history(db_session, monkeypatch):
    fund = scheme(db_session)
    db_session.add(NavHistory(scheme_id=fund.id, date=date.today(), nav=Decimal("10")))
    db_session.commit()
    fetch = AsyncMock(side_effect=AssertionError("already current"))
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    assert asyncio.run(nav.warm_nav_history(db_session, [fund])) == (0, 0)


def test_default_concurrency_is_eight(db_session, monkeypatch):
    funds = [scheme(db_session, str(920000 + i)) for i in range(21)]
    active = peak = 0

    async def fetch(code):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0)
        active -= 1
        return []

    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    assert asyncio.run(nav.warm_nav_history(db_session, funds)) == (21, 0)
    assert peak == 8


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422, 429, 500, 503])
def test_retries_only_transient_http_statuses(db_session, monkeypatch, status):
    fund = scheme(db_session)
    request = httpx.Request("GET", "https://example.invalid/history")
    error = httpx.HTTPStatusError("failed", request=request,
                                  response=httpx.Response(status, request=request))
    fetch = AsyncMock(side_effect=[error, [(TODAY, Decimal("12"))]])
    sleep = AsyncMock()
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    monkeypatch.setattr(nav.asyncio, "sleep", sleep)
    transient = status == 429 or status >= 500
    missing = status in (404, 410)  # debt-fixes-2: counted as missing, not as a failed fetch
    assert asyncio.run(nav.warm_nav_history(db_session, [fund], retry_errors=True)) == (1, int(not transient and not missing))
    assert fetch.await_count == (2 if transient else 1)
    assert sleep.await_count == int(transient)
    assert db_session.query(NavHistory).count() == int(transient)


@pytest.mark.parametrize("error", [ValueError("bad JSON"), KeyError("nav"),
                                   httpx.TooManyRedirects("redirect loop")])
def test_unreadable_payload_or_non_transport_failure_is_not_retried(db_session, monkeypatch, error):
    fund = scheme(db_session)
    fetch = AsyncMock(side_effect=error)
    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    monkeypatch.setattr(nav.asyncio, "sleep", AsyncMock())
    assert asyncio.run(nav.warm_nav_history(db_session, [fund])) == (1, 1)
    assert fetch.await_count == 1
    assert db_session.query(NavHistory).count() == 0


def test_retry_releases_slot_during_backoff(db_session, monkeypatch):
    funds = [scheme(db_session, str(930000 + i)) for i in range(2)]
    events = []

    async def fetch(code):
        events.append(code)
        if len(events) == 1:
            raise httpx.ConnectError("connection refused")
        return []

    async def exercise():
        second_fetched = asyncio.Event()
        original_fetch = fetch

        async def track(code):
            result = await original_fetch(code)
            if code == "930001":
                second_fetched.set()
            return result

        async def backoff(delay):
            await asyncio.wait_for(second_fetched.wait(), timeout=1)

        monkeypatch.setattr(nav, "_fetch_nav_history", track)
        monkeypatch.setattr(nav.asyncio, "sleep", backoff)
        return await nav.warm_nav_history(db_session, funds, concurrency=1, retry_errors=True)

    assert asyncio.run(exercise()) == (2, 0)
    assert events == ["930000", "930001", "930000"]


def test_ensure_recent_nav_refreshes_stale_deep_fund(db_session, monkeypatch):
    from app.services.fund_page.summary import ensure_recent_nav
    fund = scheme(db_session)
    db_session.add_all([NavHistory(scheme_id=fund.id,
                                  date=date.today() - timedelta(days=i + 10), nav=Decimal("10"))
                        for i in range(60)])
    db_session.commit()
    monkeypatch.setattr(nav, "_fetch_nav_history", AsyncMock(return_value=[(date.today(), Decimal("12"))]))
    asyncio.run(ensure_recent_nav(db_session, fund, []))
    latest = db_session.query(NavHistory).order_by(NavHistory.date.desc()).first()
    assert (latest.date, latest.nav) == (date.today(), Decimal("12"))
