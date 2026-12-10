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

    counts, _ = _run(db_session, [scheme], fetch, monkeypatch, retries=4, backoff_seconds=2,
                  retry_errors=True)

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


# --- Independent review, 10 Dec 2026 (M4, M5) ------------------------------------------------------------------
import time  # noqa: E402
from types import SimpleNamespace  # noqa: E402

def test_interactive_callers_do_not_retry_a_timeout_or_server_error(db_session, monkeypatch):
    # Before fix round 2 only a 429 was retried; a timed-out fund page must not wait for a second attempt.
    timed_out, broken = _scheme(db_session, "920101"), _scheme(db_session, "920102")
    db_session.commit()
    answers = {"920101": [httpx.ReadTimeout("slow"), ROW], "920102": [_status(503), ROW]}

    async def fetch(code):
        answer = answers[code].pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    counts, sleeps = _run(db_session, [timed_out, broken], fetch, monkeypatch)

    assert counts == (2, 2) and sleeps == []
    assert [len(left) for left in answers.values()] == [1, 1]


def test_an_overall_deadline_counts_the_funds_not_yet_fetched_as_failed(db_session, monkeypatch):
    schemes = [_scheme(db_session, str(922000 + i)) for i in range(3)]
    db_session.commit()
    clock = [0.0]
    # Only nav.py's clock: patching time.monotonic itself would leak into every module that bound it.
    monkeypatch.setattr(nav, "time", SimpleNamespace(monotonic=lambda: clock[0], perf_counter=time.perf_counter))

    async def slow_fetch(code):
        clock[0] += 600  # ten minutes a fund
        return ROW

    counts, _ = _run(db_session, schemes, slow_fetch, monkeypatch, concurrency=1, deadline_seconds=1000)

    assert counts == (3, 1)   # two fetched in time, the third never started and is a failure


def test_without_a_deadline_nothing_is_cut_short(db_session, monkeypatch):
    schemes = [_scheme(db_session, str(922100 + i)) for i in range(3)]
    db_session.commit()
    clock = [0.0]
    # Only nav.py's clock: patching time.monotonic itself would leak into every module that bound it.
    monkeypatch.setattr(nav, "time", SimpleNamespace(monotonic=lambda: clock[0], perf_counter=time.perf_counter))

    async def slow_fetch(code):
        clock[0] += 6000
        return ROW

    counts, _ = _run(db_session, schemes, slow_fetch, monkeypatch, concurrency=1)

    assert counts == (3, 0)


def test_a_run_of_transient_failures_trips_the_breaker_and_fails_the_rest(db_session, monkeypatch):
    schemes = [_scheme(db_session, str(923000 + i)) for i in range(30)]
    db_session.commit()
    fetch = AsyncMock(side_effect=httpx.ConnectTimeout("down"))

    counts, _ = _run(db_session, schemes, fetch, monkeypatch, concurrency=1, retries=0, retry_errors=True,
                     max_consecutive_failures=5)

    assert counts == (30, 30) and fetch.await_count == 5


def test_a_success_resets_the_breaker(db_session, monkeypatch):
    schemes = [_scheme(db_session, str(923100 + i)) for i in range(8)]
    db_session.commit()
    fetch = AsyncMock(side_effect=[_status(503), _status(503), ROW] * 3)

    counts, _ = _run(db_session, schemes, fetch, monkeypatch, concurrency=1, retries=0, retry_errors=True,
                     max_consecutive_failures=3)

    assert counts == (8, 6) and fetch.await_count == 8


def test_the_daily_job_sets_a_deadline_and_a_breaker():
    assert job._PEER_FETCH["deadline_seconds"] == 20 * 60
    assert job._PEER_FETCH["max_consecutive_failures"] == 25
    assert job._PEER_FETCH["retry_errors"] is True


def _client_answering(monkeypatch, response_for):
    class Client:
        async def get(self, url):
            request = httpx.Request("GET", url)
            status, body = response_for(url.rsplit("/", 1)[-1])
            return httpx.Response(status, json=body, request=request)

    monkeypatch.setattr(nav, "_get_nav_http_client", lambda: Client())


def test_only_a_successful_empty_answer_or_404_counts_as_missing(db_session, monkeypatch):
    codes = {
        "924001": (200, {"meta": {}, "data": [], "status": "SUCCESS"}),     # unknown code: missing
        "924002": (404, {"status": "ERROR"}),                                # missing
        "924003": (200, {"status": "ERROR", "message": "rate limited"}),      # degraded service: failed
        "924004": (200, {"meta": {}, "data": [], "status": "ERROR"}),          # failed
        "924005": (200, {"meta": {}}),                                         # no data at all: failed
        "924006": (200, {"data": [{"date": "08-12-2026", "nav": "10.5"}], "status": "SUCCESS"}),
    }
    schemes = [_scheme(db_session, code) for code in codes]
    db_session.commit()
    _client_answering(monkeypatch, lambda code: codes[code])
    monkeypatch.setattr(nav.asyncio, "sleep", AsyncMock())

    counts = asyncio.run(nav.warm_nav_history(db_session, schemes))

    assert counts == (6, 3) and counts.missing == 2


def test_an_error_body_does_not_break_interactive_lookups(db_session, monkeypatch):
    scheme = _scheme(db_session, "924010")
    db_session.commit()
    _client_answering(monkeypatch, lambda code: (200, {"status": "ERROR"}))

    assert asyncio.run(nav.get_nav_on_or_before(db_session, scheme, date.today())) is None
