"""FIX-BE regressions, using only invented data and fixed clocks."""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

import pytest

from tests.services.explore import test_scheme_details as details
from tests.services.explore.test_scheme_details import sample, tax_seed
from tests.services.explore.test_score_card import setting
from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme
from tests.services.explore import test_score_card as scores
from tests.services.explore.test_score_card import fund as score_fund
from tests.services.explore import test_watchlist as watches
from tests.services.explore.test_watchlist import watch_db
from tests.services.explore.test_rolling_stats import fund as rolling_fund
from tests.services.explore.test_holdings_changes import fund as holdings_fund


@pytest.mark.parametrize("value,slab", [
    ({"pct": "0.50", "days": 90}, {"days_max": 90, "pct": "0.50"}),
    ({"none": True}, {"days_max": None, "pct": "0.00"}),
], ids=["setting_exit_load_beats_parsed_facts", "setting_none_beats_parsed_facts"])
def test_setting_exit_load_beats_parsed_facts(db_session, sample, value, slab):
    setting(db_session, f"exit_load.{details.ID}", value)
    assert details.payload(db_session)["facts"]["exit_load"]["value"] == {
        "slabs": [slab], "effective": None,
    }


@pytest.mark.parametrize("stale_end", [True, False], ids=["stale_at_end", "stale_at_start"])
def test_ten_year_benchmark_stale(db_session, stale_end):
    from app.services.explore.rolling_stats import _ten_year
    sid = UUID(int=800)
    start, end = date(2016, 11, 30), date(2026, 11, 30)
    db_session.add(Scheme(id=sid, name="Example Growth", amc_name="Example AMC",
                          sebi_category="Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    db_session.add_all([NavHistory(scheme_id=sid, date=start, nav=Decimal("10")),
                        NavHistory(scheme_id=sid, date=end, nav=Decimal("20"))])
    for day, value in [(start if stale_end else start - timedelta(days=11), "100"),
                       (date(2024, 11, 30) if stale_end else end, "200")]:
        db_session.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                             date=day, value=Decimal(value)))
    db_session.flush()
    result = _ten_year(db_session, sid, start, end, "nifty_500")
    assert result.benchmark_reason == "benchmark_stale"
    assert result.benchmark_pct is result.difference_pts is None


@pytest.mark.parametrize("year", [2025, 2024], ids=["across_leap_february", "into_leap_february"])
def test_growth_1y_leap_february(db_session, year):
    from calendar import monthrange
    from app.models.reference import SchemeAaum
    from app.services.explore.aum_flows import aum_flows
    sid = UUID(int=801)
    db_session.add(Scheme(id=sid, name="Example Growth", amc_name="Example AMC", sebi_category="Flexi Cap Fund"))
    db_session.flush()
    for y, value in [(year - 1, "100"), (year, "120")]:
        db_session.add(SchemeAaum(scheme_id=sid, reference_period=date(y, 2, monthrange(y, 2)[1]),
                                  aaum_value=Decimal(value)))
    db_session.flush()
    result = aum_flows(db_session, sid, now=datetime(year, 3, 1, tzinfo=timezone.utc))
    assert result.growth_1y_pct.value == "20.0000"
    assert result.growth_1y_pct.reason is None


@pytest.mark.parametrize("gap", [True, False], ids=["across_nav_gap", "holiday_within_tolerance"])
def test_track_starts_at_appointment(db_session, gap):
    from tests.services.explore.test_manager import add_scheme, prices, NOW
    from app.services.explore.manager import _track
    scheme = add_scheme(db_session, 802, "Example Growth")
    since = date(2020, 5, 15)
    before = date(2015, 1, 1) if gap else since - timedelta(days=3)
    prices(db_session, scheme.id, [(before.isoformat(), "10"), ("2020-06-01", "12"), ("2026-12-08", "20")])
    db_session.flush()
    row = _track(db_session, scheme, scheme, since, NOW.date(), is_this_fund=True)
    assert row.window_start == (date(2020, 6, 1) if gap else before)
    assert row.window_clipped is gap


def test_others_tracks_at_most_seven(db_session, monkeypatch):
    from tests.services.explore.test_manager import add_scheme, add_manager, prices, NOW
    from app.services.explore import manager
    for n in range(101, 112):
        scheme = add_scheme(db_session, n, f"Example {n} Growth")
        add_manager(db_session, scheme.id)
        prices(db_session, scheme.id, [("2024-12-08", "10"), ("2026-12-08", "20")])
    db_session.flush()
    calls = []
    original = manager._track
    def track(*args, **kwargs):
        calls.append(args[1].id)
        return original(*args, **kwargs)
    monkeypatch.setattr(manager, "_track", track)
    row = manager.manager_section(db_session, UUID(int=101), now=NOW).managers[0]
    assert row.other_funds_count == 10
    assert len(row.track_record) == len(calls) == 8


def test_exit_load_pct_rounds_half_up():
    from app.services.explore.scheme_facts_extract import extract_facts
    assert extract_facts("Exit Load: 0.125% if redeemed within 30 days", "sid").exit_load == [
        {"days_max": 30, "pct": "0.13"}]


@pytest.mark.parametrize("cause", ["behind_pool", "not_live", "missing", "under_minimum"])
def test_rank_hidden_when_not_current_candidate(score_fund, cause):
    from app.models.reference import ExploreFundMetrics
    row = score_fund.get(ExploreFundMetrics, scores.SID)
    if cause == "behind_pool":
        row.nav_date = date(2026, 11, 20)
    elif cause == "not_live":
        row.is_live = False
    elif cause == "missing":
        score_fund.delete(row)
    else:
        score_fund.query(ExploreFundMetrics).filter(ExploreFundMetrics.scheme_id != scores.SID).delete()
    score_fund.flush()
    assert scores.payload(score_fund)["rank"] is None


@pytest.mark.parametrize("change", ["category", "plan", "previous_category", "unknown_plan"])
def test_scores_bound_to_current_category_and_plan(score_fund, change):
    from app.models.reference import FundScoreV2
    if change == "previous_category":
        score_fund.get(FundScoreV2, (scores.SID, date(2026, 10, 31))).sebi_category = "Flexi Cap Fund"
    elif change == "category":
        score_fund.get(Scheme, scores.SID).sebi_category = "Equity Scheme - Flexi Cap Fund"
    else:
        score_fund.get(Scheme, scores.SID).plan_type = SchemePlanType.DIRECT if change == "plan" else None
    score_fund.flush()
    result = scores.payload(score_fund)
    if change == "previous_category":
        assert result["previous"] is result["change"] is None
    else:
        assert result["state"] == "not_scored"
        if change == "unknown_plan":
            assert result["reason"] == "plan_unknown"


def test_peer_scores_exclude_other_methodology(score_fund):
    from app.models.reference import FundScoreV2
    peer = score_fund.get(FundScoreV2, (UUID(int=1), scores.MONTH))
    peer.methodology_version, peer.score = "1.9", Decimal("99.9")
    score_fund.flush()
    assert "99.9" not in scores.payload(score_fund)["peer_scores"]


def test_future_held_does_not_hold_today(score_fund):
    scores.record(score_fund, scores.SID, status="HELD", as_of=scores.NOW.date() + timedelta(days=10))
    result = scores.payload(score_fund)
    assert result["state"] != "held" and result["held_since"] is None


@pytest.mark.parametrize("variant", [False, True])
def test_manager_read_is_two_periods(db_session, monkeypatch, variant):
    from app.models.reference import SchemeFundManager
    from app.services.explore.fund_updates import _manager_updates
    from sqlalchemy.orm import Query
    from tests.services.explore.test_manager import add_scheme, add_manager
    page = add_scheme(db_session, 810, "Example Growth", family_key="example")
    source = add_scheme(db_session, 811, "Example Regular", family_key="example") if variant else page
    for i in range(30):
        y, m = divmod(2024 * 12 + 5 + i, 12)
        add_manager(db_session, source.id, period=date(y, m + 1, 1))
    db_session.flush()
    lengths = []
    original = Query.all
    def read(query):
        rows = original(query)
        if query.column_descriptions[0].get("type") is SchemeFundManager:
            lengths.append(len(rows))
        return rows
    monkeypatch.setattr(Query, "all", read)
    assert _manager_updates(db_session, page, date(2026, 12, 8)) == []
    assert sum(lengths) == 2


def test_ter_read_is_bounded(db_session, monkeypatch):
    from app.models.reference import SchemeTer
    from app.services.explore.fund_updates import _ter_updates
    from sqlalchemy.orm import Query
    from tests.services.explore.test_manager import add_scheme
    page = add_scheme(db_session, 812, "Example Growth")
    today = date(2026, 12, 8)
    for i in range(30):
        y, m = divmod(2024 * 12 + 5 + i, 12)
        db_session.add(SchemeTer(scheme_id=page.id, reference_period=date(y, m + 1, 1), ter_value=Decimal("1")))
    db_session.flush()
    lengths = []
    original = Query.all
    def read(query):
        rows = original(query)
        if query.column_descriptions[0].get("type") is SchemeTer:
            lengths.append(len(rows))
        return rows
    monkeypatch.setattr(Query, "all", read)
    assert _ter_updates(db_session, page.id, today) == []
    assert lengths == [12]  # December 2025 baseline through November 2026.


def test_stale_fund_does_not_widen_peer_reads(db_session):
    from app.services.explore.metrics_job import _prices
    from app.services.explore.peer_rule import PoolRow
    from tests.services.explore.test_manager import add_scheme, prices
    pool = []
    for sid, end in [(820, date(2026, 11, 30)), (821, date(2021, 1, 31))]:
        scheme = add_scheme(db_session, sid, f"Example {sid} Growth")
        prices(db_session, scheme.id, [("2015-01-01", "10"), ("2020-06-01", "11"), ("2020-07-01", "12"),
                                      (end.isoformat(), "20")])
        pool.append(PoolRow(scheme.id, None, str(sid), "direct", "growth", end, 4000, False))
    db_session.flush()
    rows = _prices(db_session, pool, date(2026, 12, 8))[UUID(int=820)]
    # June 2020 is neither the first price nor any return-window boundary.
    assert date(2020, 6, 1) not in {day for day, _ in rows}
    assert date(2015, 1, 1) in {day for day, _ in rows}


def _watch_rows(db, start, stop):
    from app.models.user import UserWatchlist
    for n in range(start, stop):
        sid = UUID(int=1000 + n)
        db.add(Scheme(id=sid, name=f"Example {n} Growth", amc_name="Example AMC", sebi_category="Flexi Cap Fund"))
        db.flush()
        db.add(UserWatchlist(user_id=watches.UID, scheme_id=sid, added_at=watches.NOW, alerts=False))
        for day, nav in [(date(2023, 11, 30), "10"), (date(2025, 11, 30), "12"), (watches.NOW.date(), "20")]:
            db.add(NavHistory(scheme_id=sid, date=day, nav=Decimal(nav)))
    db.flush()


def test_put_rejects_101st_fund(watch_db):
    from fastapi import HTTPException
    from app.services.explore.watchlist import put_watchlist
    _watch_rows(watch_db, 0, 100)
    with pytest.raises(HTTPException) as error:
        put_watchlist(watch_db, watches.UID, watches.SID, alerts=False, now=watches.NOW)
    assert (error.value.status_code, error.value.detail) == (422, "Watchlist is full.")


def test_put_repeat_at_cap_ok(watch_db):
    from app.services.explore.watchlist import put_watchlist
    _watch_rows(watch_db, 0, 100)
    row = put_watchlist(watch_db, watches.UID, UUID(int=1000), alerts=True, now=watches.NOW)
    assert row.alerts and row.added_at == watches.NOW


def test_get_query_count_does_not_grow_with_rows(watch_db):
    from sqlalchemy import event
    _watch_rows(watch_db, 0, 2)
    def count():
        statements = []
        def capture(_conn, _cursor, statement, *_):
            statements.append(statement)
        engine = watch_db.get_bind()
        event.listen(engine, "before_cursor_execute", capture)
        try:
            result = watches.payload(watch_db)
        finally:
            event.remove(engine, "before_cursor_execute", capture)
        assert all(row["return_1y_pct"] == "66.6667" for row in result["rows"])
        return len(statements)
    two = count()
    _watch_rows(watch_db, 2, 12)
    assert count() == two


def test_risk_filter_excludes_debt(db_session):
    from tests.api.test_explore_lists import add, NOW, USER
    from app.services.explore.screener import screen, ScreenFilters
    add(db_session, 830, name="Example Liquid Fund", category_raw="Debt Scheme - Liquid Fund",
        volatility_3y=Decimal("1"))
    result = screen(db_session, USER, ScreenFilters(risk="low"), now=NOW)
    assert result.total == 0 and result.rows == []


def test_user_watchlist_scheme_index_exists(db_session):
    from sqlalchemy import inspect
    assert "ix_user_watchlist_scheme_id" in {row["name"] for row in inspect(db_session.get_bind()).get_indexes("user_watchlist")}


@pytest.fixture
def metrics_enabled(monkeypatch):
    from app.services.explore import metrics_job as job
    from tests.services.explore.test_metrics_job import TODAY
    monkeypatch.setattr(job, "get_setting", lambda db, key, default, **kw:
                        True if key == "explore.gap_repair_done" else default)
    monkeypatch.setattr("app.services.analytics.benchmark_windows.ist_today", lambda: TODAY)


@pytest.mark.parametrize("reason", ["gap_repair_not_done", "stale_prices", "failed_pool"])
def test_failed_night_writes_failed_row(db_session, monkeypatch, caplog, metrics_enabled, reason):
    from app.models.news import JobRun
    from app.services.explore import metrics_job as job
    from tests.services.explore.test_metrics_job import seed, failing_pool, TODAY
    stamp = datetime(2026, 12, 7, 3, tzinfo=timezone.utc)
    if reason == "gap_repair_not_done":
        seed(db_session)
        monkeypatch.setattr(job, "get_setting", lambda *a, **kw: False)
    elif reason == "failed_pool":
        failing_pool(db_session, monkeypatch)
    report = job.run_explore_metrics(db_session, TODAY, now=stamp)
    row = db_session.get(JobRun, "explore-metrics-failed")
    assert row is not None
    assert row.last_success_at.replace(tzinfo=timezone.utc) == stamp
    assert db_session.get(JobRun, "explore-metrics") is None
    if reason != "failed_pool":
        assert f"EXPLORE_METRICS_ALERT refused={reason}" in caplog.text
        assert report.exit_code == 0
    else:
        assert report.pools_failed == 1


def test_clean_night_keeps_failed_row_and_writes_success(db_session, metrics_enabled):
    from app.models.news import JobRun
    from app.services.explore.metrics_job import run_explore_metrics
    from tests.services.explore.test_metrics_job import seed, TODAY
    old = datetime(2026, 12, 6, 3, tzinfo=timezone.utc)
    stamp = old + timedelta(days=1)
    db_session.add(JobRun(job_name="explore-metrics-failed", last_success_at=old))
    seed(db_session)
    assert run_explore_metrics(db_session, TODAY, now=stamp).exit_code == 0
    assert db_session.get(JobRun, "explore-metrics-failed").last_success_at.replace(tzinfo=timezone.utc) == old
    assert db_session.get(JobRun, "explore-metrics").last_success_at.replace(tzinfo=timezone.utc) == stamp


def test_lock_held_writes_no_row(db_session, metrics_enabled):
    from app.models.news import JobRun
    from app.services.explore import metrics_job as job
    from tests.services.explore.test_metrics_job import TODAY
    with job.metrics_lock(db_session) as acquired:
        assert acquired
        assert job.run_explore_metrics(db_session, TODAY).exit_code == 0
    assert not db_session.query(JobRun).count()


def test_even_window_count_median_averages_middle_two(rolling_fund):
    import statistics
    from tests.services.explore import test_rolling_stats as rolling
    from app.services.fund_page.schemas import plain
    rolling_fund.query(NavHistory).filter(NavHistory.scheme_id == rolling.SID,
                                         NavHistory.date == rolling.month(0)).delete()
    # The original near-constant returns round both medians to the same four places.
    for i in range(1, 49):
        rolling_fund.get(NavHistory, (rolling.SID, rolling.month(i))).nav = Decimal(100 + i * i)
    rolling_fund.flush()
    values = [value for _, value in rolling.reference(rolling_fund, 12)]
    assert len(values) == 36
    assert rolling.payload(rolling_fund, 12)["rolling"]["median"] == plain(statistics.median(values) * 100, 4)


def test_holding_names_keep_ltd(holdings_fund):
    from tests.services.explore.test_holdings_changes import payload
    result = payload(holdings_fund)
    assert "Sample Bank Ltd" in {row["name"] for row in result["rows"]}
    assert result["summary"]["biggest_increase"]["name"] == "Demo Motors Ltd"


def test_xray_names_still_stripped():
    from app.models.enums import AssetType
    from app.services.analytics.disclosure_diff import RawLine, collapse_lines
    rows = [RawLine(isin=None, instrument_name="Sample Bank Ltd", sector_raw="Banking",
                    asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal("5"))]
    assert next(iter(collapse_lines(rows, {}).values())).name == "Sample Bank"


def test_source_suffixes_still_pair_by_name():
    from app.models.enums import AssetType
    from app.services.analytics.disclosure_diff import RawLine, collapse_lines
    rows = [RawLine(isin=None, instrument_name=name, sector_raw="Banking",
                    asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal("5"))
            for name in ("Sample Bank Ltd", "Sample Bank Limited")]
    result = collapse_lines(rows, {}, keep_suffix=True)
    assert len(result) == 1 and next(iter(result.values())).weight == Decimal("10")


@pytest.mark.parametrize("kind", ["missing", "no_source", "empty"])
def test_setting_exit_load_without_facts_shows_card(db_session, sample, kind):
    # Owner decision 13 (8 Dec 2026): a hand-set exit load alone still shows the card.
    from app.models.reference import SchemeFacts
    db_session.delete(sample[1])
    db_session.flush()
    if kind != "missing":
        db_session.add(SchemeFacts(scheme_id=details.ID,
                                   extraction_status="extracted" if kind == "empty" else "no_source"))
        db_session.flush()
    setting(db_session, f"exit_load.{details.ID}", {"pct": "0.50", "days": 90})
    facts = details.payload(db_session)["facts"]
    assert facts["status"] == "ready"
    assert facts["latest_source"] is None and facts["facts_as_of"] is None
    assert facts["exit_load"] == {"state": "known", "value": {
        "slabs": [{"days_max": 90, "pct": "0.50"}], "effective": None}}
    others = {k: v for k, v in facts.items() if k not in ("status", "latest_source", "facts_as_of", "exit_load")}
    assert others and all(v == {"state": "unknown", "value": None} for v in others.values())
