"""Owner decision 15 Dec 2026: funds with too little price history get a notice, never a number or a rank."""
import json
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.models.enums import SchemePlanType
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.services.explore import compare, history_status, lists, metrics_job as job, screener
from app.services.explore.history_status import HistoryStatus, status_for
from tests.api.test_explore_lists import NOW, USER, add

TODAY = date(2026, 12, 7)
CATEGORY = "Equity Scheme - Large Cap Fund"


def prices(db, scheme_id, count, end=TODAY, step=1):
    db.add_all(NavHistory(scheme_id=scheme_id, date=end - timedelta(days=i * step),
                          nav=Decimal("100") + Decimal(count - i)) for i in range(count))
    db.flush()


# --- the status itself -------------------------------------------------------------------------

@pytest.mark.parametrize("count,sufficient", [(0, False), (1, False), (59, False), (60, True), (61, True)])
def test_status_threshold_is_stored_price_count(db_session, count, sufficient):
    add(db_session, 1)
    prices(db_session, UUID(int=1), count)
    status = status_for(db_session, UUID(int=1), TODAY)
    assert status == HistoryStatus(sufficient=sufficient, nav_days=count,
                                   since=TODAY - timedelta(days=count - 1) if count else None)


def test_sparse_legacy_series_is_short_despite_a_long_span(db_session):
    # Forty prices a quarter apart span ten years, but are still too few to compute honest figures.
    add(db_session, 1)
    prices(db_session, UUID(int=1), 40, step=91)
    status = status_for(db_session, UUID(int=1), TODAY)
    assert not status.sufficient and status.nav_days == 40 and (TODAY - status.since).days > 3000


def test_prices_after_the_day_do_not_count(db_session):
    add(db_session, 1)
    prices(db_session, UUID(int=1), 60, end=TODAY + timedelta(days=1))
    assert status_for(db_session, UUID(int=1), TODAY).nav_days == 59


def test_threshold_follows_the_setting(db_session, monkeypatch):
    add(db_session, 1)
    prices(db_session, UUID(int=1), 30)
    monkeypatch.setattr(history_status, "get_setting", lambda db, key, default, **kw: 25 if key == "explore.backfill_min_depth" else default)
    assert status_for(db_session, UUID(int=1), TODAY).sufficient


# --- the nightly metrics job --------------------------------------------------------------------

@pytest.fixture
def gap_repaired(monkeypatch):
    monkeypatch.setattr(job, "get_setting", lambda db, key, default, **kw: True if key == "explore.gap_repair_done" else default)
    monkeypatch.setattr("app.services.analytics.benchmark_windows.ist_today", lambda: TODAY)


def fund(db, count, step=1):
    identifier = uuid4()
    db.add(Scheme(id=identifier, name=f"Cedar {identifier} Growth", amc_name="Cedar AMC", amfi_code=str(identifier.int),
                  sebi_category=CATEGORY, plan_type=SchemePlanType.DIRECT, option_kind="growth",
                  family_key=str(identifier), search_key=f"stored {identifier}"))
    db.flush()
    prices(db, identifier, count, step=step)
    db.commit()
    return identifier


@pytest.mark.parametrize("count,step", [(30, 1), (59, 1), (40, 91)])
def test_job_withholds_returns_risk_and_rank_for_short_history(db_session, gap_repaired, count, step):
    short = fund(db_session, count, step)
    deep = [fund(db_session, 800) for _ in range(6)]
    job.run_explore_metrics(db_session, TODAY)
    rows = {r.scheme_id: r for r in db_session.scalars(select(ExploreFundMetrics))}
    row = rows[short]
    assert row.eligibility == "insufficient_history" and row.is_live and row.nav is not None
    assert row.first_nav_date == TODAY - timedelta(days=(count - 1) * step)
    for name in ("ret_1d", "ret_1m", "ret_3m", "ret_6m", "ret_1y", "ret_3y", "ret_5y", "ret_since_inception",
                 "volatility_3y", "max_drawdown_3y", "sharpe_3y", "beta_3y", "downside_dev",
                 "rank_1y", "rank_3y", "rank_5y", "cat_rank", "score"):
        assert getattr(row, name) is None, name
    assert row.peer_flag == "not_ranked"
    # The short fund is left out of the peer group rather than ranked at the bottom of it.
    assert all(rows[d].eligibility == "ok" and rows[d].cat_size == 6 and rows[d].rank_1y_total == 6 for d in deep)


def test_job_keeps_figures_at_the_threshold(db_session, gap_repaired):
    enough = fund(db_session, 60)
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, enough)
    assert row.eligibility == "ok" and row.ret_1m is not None


# --- the fund page -----------------------------------------------------------------------------

OVERVIEW_NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)


def test_overview_exposes_status_and_withholds_figures(db_session, monkeypatch):
    from app.services.explore import glance
    from app.services.explore.overview import overview
    # A ready benchmark comparison (built from sparse prices) must be withheld; an unavailable one keeps its reason.
    monkeypatch.setattr(glance, "_benchmark", lambda db, scheme, today: glance.GlanceBenchmark(
        label="Example Index", fund_pct="10", benchmark_pct="8", difference_pts="2"))
    identifier = UUID(int=77)
    db_session.add(Scheme(id=identifier, name="Meadow Income", amc_name="Meadow AMC",
                          sebi_category="Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    prices(db_session, identifier, 40, step=40)  # four years of sparse prices: a 3Y figure would be computable
    result = overview(db_session, USER, identifier, now=OVERVIEW_NOW).model_dump(mode="json")
    assert result["history_status"] == {"sufficient": False, "nav_days": 40,
                                        "since": (TODAY - timedelta(days=39 * 40)).isoformat()}
    assert result["facts"]["return_3y_pct"] is None
    assert result["facts"]["nav"] is not None  # the latest price itself is honest and stays
    assert result["report_card"]["status"] == result["numbers_with_context"]["status"] == "unavailable"
    assert result["glance"]["benchmark"] == {"status": "unavailable", "reason": "short_history"}


def test_overview_status_for_a_deep_fund(db_session):
    from app.services.explore.overview import overview
    identifier = UUID(int=78)
    db_session.add(Scheme(id=identifier, name="Meadow Growth", amc_name="Meadow AMC",
                          sebi_category="Flexi Cap Fund", plan_type=SchemePlanType.DIRECT))
    db_session.flush()
    prices(db_session, identifier, 60)
    status = overview(db_session, USER, identifier, now=OVERVIEW_NOW).history_status
    assert status == HistoryStatus(sufficient=True, nav_days=60, since=TODAY - timedelta(days=59))


# --- lists, screener and compare -----------------------------------------------------------------

@pytest.fixture
def listed(db_session):
    add(db_session, 1)
    add(db_session, 2, eligibility="insufficient_history", ret_1y=None, ret_3y=None, ret_5y=None,
        sharpe_3y=None, cat_rank=None, score=None, peer_flag="not_ranked")
    prices(db_session, UUID(int=1), 70)
    prices(db_session, UUID(int=2), 12)
    return db_session


def rows_by_id(result):
    return {row.scheme_id.int: row for row in result.rows}


def test_list_rows_label_short_history_and_keep_others_unchanged(listed):
    result = lists.category_funds(listed, USER, "flexi_cap", now=NOW)
    rows = rows_by_id(result)
    assert rows[2].history_status == HistoryStatus(sufficient=False, nav_days=12, since=TODAY - timedelta(days=11))
    assert rows[2].rank is None and rows[2].score is None and rows[2].ret_3y is None
    assert "insufficient_history" in rows[2].data_flags
    assert rows[1].history_status is None
    payload = json.loads(result.model_dump_json())
    by_id = {UUID(r["scheme_id"]).int: r for r in payload["rows"]}
    # Backward compatible: a row with enough history carries no new key at all.
    assert "history_status" not in by_id[1]
    assert by_id[2]["history_status"] == {"sufficient": False, "nav_days": 12, "since": "2026-11-26"}


def test_rank_sort_lists_short_history_unranked_not_last_ranked(listed, monkeypatch):
    monkeypatch.setattr(lists, "get_setting", lambda *a, **kw: True)
    result = lists.category_funds(listed, USER, "flexi_cap", now=NOW, sort="rank", dir="asc")
    rows = rows_by_id(result)
    assert rows[1].rank == 1 and rows[2].rank is None and rows[2].history_status.sufficient is False


def test_screener_rows_label_short_history(listed):
    result = screener.screen(listed, USER, screener.ScreenFilters(), now=NOW)
    assert rows_by_id(result)[2].history_status.nav_days == 12
    assert rows_by_id(result)[1].history_status is None


def test_compare_rows_label_short_history(listed):
    result = compare.compare(listed, USER, [UUID(int=1), UUID(int=2)], "family", now=NOW)
    rows = rows_by_id(result)
    assert rows[2].history_status.nav_days == 12 and rows[2].volatility_3y is None
    assert rows[1].history_status is None
