"""Fix round 2 (9 Dec 2026): the 06:00 NAV run logged PEER_HISTORY failed=548 of 1563 on 8 and 9 Dec. On 20 Nov
staging measured mfapi.in answering HTTP 429 to bursts (64 of 71 refused at ten at a time). The peer warm-up now
runs gentler (fewer requests at once, a minimum gap between request starts), retries a refused or timed-out fetch
several times with a growing pause (Retry-After honoured, every worker pauses after a 429), and keeps funds the
price service does not know (HTTP 404/410, or an empty history) apart from real failures."""
import asyncio
from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock

import httpx

from app.services.dashboard import nav
from tests.services.dashboard.test_peer_price_history import _prices, _scheme, _throttled

ROW = [(date.today(), Decimal("10"))]


def _status(code):
    request = httpx.Request("GET", "https://example.invalid/history")
    return httpx.HTTPStatusError(str(code), request=request, response=httpx.Response(code, request=request))


def _run(db, schemes, fetch, monkeypatch, **kwargs):
    sleeps = []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(nav, "_fetch_nav_history", fetch)
    monkeypatch.setattr(nav.asyncio, "sleep", fake_sleep)
    counts = asyncio.run(nav.warm_nav_history(db, schemes, **kwargs))
    return counts, sleeps


def test_the_job_retries_a_refused_fetch_several_times_with_a_growing_pause(db_session, monkeypatch):
    scheme = _scheme(db_session, "920001")
    db_session.commit()
    fetch = AsyncMock(side_effect=[_throttled(), _throttled(), _throttled(), ROW])

    counts, sleeps = _run(db_session, [scheme], fetch, monkeypatch, retries=4, backoff_seconds=2)

    assert counts == (1, 0) and fetch.await_count == 4
    assert [s for s in sleeps if s] == [2, 4, 8]
    assert _prices(db_session, scheme) == ROW


def test_retry_after_is_honoured_and_capped(db_session, monkeypatch):
    scheme = _scheme(db_session, "920002")
    db_session.commit()
    fetch = AsyncMock(side_effect=[_throttled("7"), _throttled("3600"), ROW])

    counts, sleeps = _run(db_session, [scheme], fetch, monkeypatch, retries=4, backoff_seconds=2)

    assert counts == (1, 0)
    assert [s for s in sleeps if s][:2] == [7, nav._NAV_HISTORY_MAX_RETRY_SECONDS]


def test_timeouts_and_server_errors_are_retried_too(db_session, monkeypatch):
    scheme = _scheme(db_session, "920003")
    db_session.commit()
    fetch = AsyncMock(side_effect=[httpx.ReadTimeout("slow"), _status(503), ROW])

    counts, _ = _run(db_session, [scheme], fetch, monkeypatch, retries=4, backoff_seconds=2)

    assert counts == (1, 0) and fetch.await_count == 3


def test_unknown_or_removed_funds_are_counted_apart_and_not_retried(db_session, monkeypatch):
    gone, empty, refused = (_scheme(db_session, code) for code in ("920004", "920005", "920006"))
    db_session.commit()
    answers = {"920004": _status(404), "920005": [], "920006": _throttled()}

    async def fetch(code):
        answer = answers[code]
        if isinstance(answer, Exception):
            raise answer
        return answer

    counts, _ = _run(db_session, [gone, empty, refused], fetch, monkeypatch, retries=2, backoff_seconds=1)

    assert counts == (3, 1)          # only the refused one is a failure
    assert counts.missing == 2


def test_a_400_is_a_real_failure_and_not_retried(db_session, monkeypatch):
    scheme = _scheme(db_session, "920007")
    db_session.commit()
    fetch = AsyncMock(side_effect=_status(400))

    counts, _ = _run(db_session, [scheme], fetch, monkeypatch, retries=4, backoff_seconds=2)

    assert counts == (1, 1) and counts.missing == 0 and fetch.await_count == 1


def test_request_starts_are_spaced_when_pacing_is_asked_for(db_session, monkeypatch):
    schemes = [_scheme(db_session, str(921000 + i)) for i in range(5)]
    db_session.commit()
    fetch = AsyncMock(return_value=ROW)

    counts, sleeps = _run(db_session, schemes, fetch, monkeypatch, pace_seconds=0.25, concurrency=2)

    assert counts == (5, 0)
    # Four of the five starts wait for the gap (the fake sleep does not advance the clock, so each waits ~0.25 s).
    assert sum(1 for s in sleeps if s > 0) >= 4


def test_interactive_callers_keep_one_quick_retry_and_no_pacing(db_session, monkeypatch):
    scheme = _scheme(db_session, "920008")
    db_session.commit()
    fetch = AsyncMock(side_effect=[_throttled(), _throttled()])

    counts, sleeps = _run(db_session, [scheme], fetch, monkeypatch)

    assert counts == (1, 1) and fetch.await_count == 2 and sleeps == [1]


from tests.services.dashboard.test_peer_price_history import peer_run  # noqa: E402,F401  (fixture)
from datetime import timedelta  # noqa: E402

from app.services.dashboard.held_nav_refresh import today_ist  # noqa: E402
from scripts.jobs import refresh_nav_daily as job  # noqa: E402


def test_the_daily_job_reports_missing_funds_apart_and_uses_the_gentle_settings(
    db_session, monkeypatch, capsys, peer_run,
):
    peer, run = peer_run
    seen = {}
    real = nav.warm_nav_history

    async def spy(db, schemes, **kwargs):
        seen.update(kwargs)
        return await real(db, schemes, **kwargs)

    monkeypatch.setattr(job, "warm_nav_history", spy)
    monkeypatch.setattr(nav, "_fetch_nav_history", AsyncMock(side_effect=_status(404)))
    monkeypatch.setattr(nav.asyncio, "sleep", AsyncMock())
    today = today_ist()

    asyncio.run(run(today - timedelta(days=15), today - timedelta(days=1), Decimal("42")))

    assert "PEER_HISTORY failed=0 of 0 missing=1" in capsys.readouterr().out.splitlines()
    assert seen["retries"] >= 3 and seen["pace_seconds"] > 0 and seen["concurrency"] <= 4
