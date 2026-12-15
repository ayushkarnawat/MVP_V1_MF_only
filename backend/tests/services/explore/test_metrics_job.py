"""J2 contracts use invented funds and an injected calendar throughout."""
from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import event, select
from sqlalchemy.orm import Session

from app.models.enums import SchemePlanType
from app.models.news import JobRun
from app.models.reference import ExploreFundMetrics, FundScoreV2, NavHistory, Scheme, SchemeTer
from app.services.explore import metrics_job as job
from app.services.fund_page.performance import months_back
from app.services.fund_page.returns import inception_returns

TODAY = date(2026, 12, 7)
CATEGORY = "Equity Scheme - Large Cap Fund"


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    monkeypatch.setattr(job, "get_setting", lambda db, key, default, **kw: True if key == "explore.gap_repair_done" else default)
    monkeypatch.setattr("app.services.analytics.benchmark_windows.ist_today", lambda: TODAY)
    # seed() writes sparse anchor prices; the short-history rule has its own tests (test_history_status.py).
    monkeypatch.setattr("app.services.explore.history_status.DEFAULT_MIN_DEPTH", 1)


def seed(db, n=1, category=CATEGORY, years=5, option="growth"):
    funds = []
    for i in range(n):
        identifier = uuid4()
        fund = Scheme(id=identifier, name=f"Cedar {identifier} Growth", amc_name="Cedar AMC",
                      amfi_code=str(identifier.int), sebi_category=category,
                      plan_type=SchemePlanType.DIRECT, option_kind=option,
                      family_key=str(identifier), search_key=f"stored {identifier}")
        db.add(fund)
        db.flush()
        # Flat anchors followed by a 10% increase: the oracle below is independent of production maths.
        dates = {months_back(TODAY, m) for m in (1, 3, 6, 12, 36, 60) if m <= years * 12}
        dates.add(months_back(TODAY, years * 12))
        dates.add(TODAY - timedelta(days=1))
        db.add_all(NavHistory(scheme_id=identifier, date=d, nav=Decimal("100")) for d in dates)
        db.add(NavHistory(scheme_id=identifier, date=TODAY, nav=Decimal("110")))
        funds.append(fund)
    db.commit()
    return funds


def metrics(db):
    return list(db.scalars(select(ExploreFundMetrics).order_by(ExploreFundMetrics.scheme_id)))


def test_refuses_when_gap_repair_not_done(db_session, monkeypatch, caplog):
    seed(db_session)
    monkeypatch.setattr(job, "get_setting", lambda *a, **kw: False)
    report = job.run_explore_metrics(db_session, TODAY)
    assert report.exit_code == report.rows_written == 0
    assert not metrics(db_session) and db_session.get(JobRun, "explore-metrics") is None
    assert "gap_repair_done" in caplog.text


@pytest.mark.parametrize("age", [5, None])
def test_refuses_on_stale_prices(db_session, age, caplog):
    if age is not None:
        fund = seed(db_session)[0]
        db_session.query(NavHistory).filter_by(scheme_id=fund.id).delete()
        db_session.add(NavHistory(scheme_id=fund.id, date=TODAY-timedelta(days=age), nav=Decimal("10")))
        db_session.commit()
    report = job.run_explore_metrics(db_session, TODAY)
    assert report.exit_code == report.rows_written == 0
    assert not metrics(db_session) and db_session.get(JobRun, "explore-metrics") is None
    assert "price" in caplog.text


def test_second_run_is_blocked_by_the_lock(db_session, caplog):
    seed(db_session)
    with job.metrics_lock(db_session) as acquired:
        assert acquired
        report = job.run_explore_metrics(db_session, TODAY)
        assert report.exit_code == report.rows_written == 0
    assert "explore-metrics: another run holds the lock" in caplog.text
    assert job.run_explore_metrics(db_session, TODAY).rows_written == 1


def test_sqlite_lock_shared_between_sessions(db_session):
    with Session(db_session.get_bind()) as second:
        with job.metrics_lock(db_session) as acquired:
            assert acquired
            with job.metrics_lock(second) as other:
                assert not other
        with job.metrics_lock(second) as other:
            assert other


def failing_pool(db, monkeypatch, count=2):
    for i in range(count):
        seed(db, category=f"Category {i:02}")
    original = job.compute_pool

    def compute(*args, **kwargs):
        if args[1] == f"Category {count-1:02}":
            raise ValueError("invented late pool failure")
        return original(*args, **kwargs)
    monkeypatch.setattr(job, "compute_pool", compute)


def test_per_pool_commit_keeps_earlier_pools_on_failure(db_session, monkeypatch):
    failing_pool(db_session, monkeypatch)
    report = job.run_explore_metrics(db_session, TODAY)
    db_session.rollback()
    assert (report.pools_total, report.pools_failed, report.rows_written) == (2, 1, 1)
    assert len(metrics(db_session)) == 1
    assert db_session.get(JobRun, "explore-metrics") is None


@pytest.mark.parametrize("count,exit_code", [(2, 1), (10, 0)])
def test_exit_nonzero_over_ten_percent_pools_failed(db_session, monkeypatch, count, exit_code):
    failing_pool(db_session, monkeypatch, count)
    assert job.run_explore_metrics(db_session, TODAY).exit_code == exit_code


def test_alert_line_on_partial_failure(db_session, monkeypatch, caplog):
    failing_pool(db_session, monkeypatch)
    job.run_explore_metrics(db_session, TODAY)
    assert "EXPLORE_METRICS_ALERT pools_failed=1 pools_total=2" in caplog.text


def test_under_six_pool_has_returns_no_rank(db_session):
    seed(db_session, 5)
    job.run_explore_metrics(db_session, TODAY)
    for row in metrics(db_session):
        assert row.ret_3y is not None
        assert row.rank_1y is row.rank_3y is row.cat_rank is row.score is None
        assert row.peer_flag == "not_ranked"


def test_score_columns_empty_when_no_published_row(db_session):
    seed(db_session, 6)
    job.run_explore_metrics(db_session, TODAY)
    assert all(r.score is r.band is r.score_as_of is r.return_percentile is None for r in metrics(db_session))
    assert all(r.rank_3y == 1 and r.rank_3y_total == 6 for r in metrics(db_session))


def test_latest_published_score_copied_and_draft_ignored(db_session):
    funds = seed(db_session, 6)
    identifier = funds[0].id
    for day, status, score in [(1, "PUBLISHED", "70"), (2, "PUBLISHED", "80"), (3, "DRAFT", "99")]:
        db_session.add(FundScoreV2(scheme_id=identifier, as_of=date(2026,12,day), amfi_code="invented",
                        plan_type="direct", sebi_category=CATEGORY, tier="FULL", status=status,
                        score=Decimal(score), p_median=Decimal("75"), p_capture=Decimal("30"),
                        p_sortino=Decimal("40"), methodology_version="v2"))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    assert (row.score, row.score_as_of, row.return_percentile) == (Decimal("80"), date(2026,12,2), Decimal("75"))
    assert row.upside_participation_percentile == 30 and row.downside_risk_percentile == 40


def test_scheme_moved_between_pools_updates_existing_row(db_session):
    identifier = seed(db_session)[0].id
    job.run_explore_metrics(db_session, TODAY)
    db_session.get(Scheme, identifier).sebi_category = "Equity Scheme - Mid Cap Fund"
    db_session.commit()
    report = job.run_explore_metrics(db_session, TODAY)
    assert report.pools_failed == 0 and report.rows_written == 1
    assert db_session.get(ExploreFundMetrics, identifier).benchmark_key == "nifty_midcap_150"


def test_representative_replacement_marks_old_row_not_live(db_session):
    first = seed(db_session)[0]
    old_id, family = first.id, first.family_key
    job.run_explore_metrics(db_session, TODAY)
    second = seed(db_session)[0]
    second.family_key = family
    # Longer history wins with the same latest NAV.
    db_session.add(NavHistory(scheme_id=second.id, date=months_back(TODAY, 72), nav=Decimal("100")))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    assert not db_session.get(ExploreFundMetrics, old_id).is_live
    assert db_session.get(ExploreFundMetrics, second.id).is_live


def test_growth_representative_beats_newer_idcw(db_session):
    growth = seed(db_session)[0]
    growth_id, family = growth.id, growth.family_key
    income = seed(db_session, option="idcw_payout")[0]
    income.family_key = family
    db_session.query(NavHistory).filter_by(scheme_id=growth_id, date=TODAY).delete()
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    assert [r.scheme_id for r in metrics(db_session) if r.is_live] == [growth_id]


def test_legacy_growth_does_not_hide_modern_income_only_fund(db_session):
    legacy = seed(db_session)[0]
    legacy.name = "Cedar Institutional Growth"
    income = seed(db_session, option="idcw_payout")[0]
    income.family_key = legacy.family_key
    identifier = income.id
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    assert [r.scheme_id for r in metrics(db_session)] == [identifier]


def test_missing_inputs_recorded_and_exact_write_clock(db_session):
    from datetime import datetime, timezone
    identifier = seed(db_session)[0].id
    instant = datetime(2026,12,7,1,20,tzinfo=timezone.utc)
    job.run_explore_metrics(db_session, TODAY, now=instant)
    row = db_session.get(ExploreFundMetrics, identifier)
    assert {"ter", "aum", "holdings", "manager", "pe", "pb"} <= set(row.missing_inputs)
    assert row.computed_at.replace(tzinfo=timezone.utc) == instant
    assert db_session.get(JobRun, "explore-metrics").last_success_at.replace(tzinfo=timezone.utc) == instant


def test_pool_with_no_prices_is_flagged_without_failing(db_session):
    seed(db_session)
    identifier = seed(db_session, category="Unpriced category")[0].id
    db_session.query(NavHistory).filter_by(scheme_id=identifier).delete()
    db_session.commit()
    report = job.run_explore_metrics(db_session, TODAY)
    assert report.pools_failed == 0 and report.rows_written == 2
    row = db_session.get(ExploreFundMetrics, identifier)
    assert row.nav is None and "nav" in row.missing_inputs


def test_unknown_plan_keeps_metrics_without_rank(db_session):
    fund = seed(db_session)[0]
    identifier = fund.id
    fund.plan_type = None
    db_session.commit()
    report = job.run_explore_metrics(db_session, TODAY)
    assert report.rows_written == 1 and report.pools_failed == 0
    row = db_session.get(ExploreFundMetrics, identifier)
    assert row.is_live and row.eligibility == "plan_unknown" and row.plan_type is None
    assert row.ret_1y == 10 and row.rank_1y is row.score is None


def test_future_price_ignored_and_stale_fund_anchors_equal_page(db_session):
    seed(db_session, category="Fresh category")
    fund = seed(db_session, years=10)[0]
    # Every historical point precedes the injected clock by two days; a bad future observation
    # must not move the anchors from this fund's actual latest NAV.
    prices = list(db_session.execute(select(NavHistory.date, NavHistory.nav).where(NavHistory.scheme_id == fund.id)))
    db_session.query(NavHistory).filter_by(scheme_id=fund.id).delete()
    db_session.add_all(NavHistory(scheme_id=fund.id, date=d-timedelta(days=2), nav=v) for d, v in prices)
    db_session.add(NavHistory(scheme_id=fund.id, date=months_back(TODAY,60)-timedelta(days=1), nav=Decimal("80")))
    db_session.add(NavHistory(scheme_id=fund.id, date=months_back(TODAY,60)-timedelta(days=3), nav=Decimal("50")))
    db_session.add(NavHistory(scheme_id=fund.id, date=TODAY+timedelta(days=20), nav=Decimal("999")))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, fund.id)
    expected = inception_returns(db_session, fund, TODAY)
    for suffix in ("1m", "3m", "6m", "1y", "3y", "5y"):
        value = expected.rows["fund"][suffix.upper()]
        assert getattr(row, f"ret_{suffix}") == (Decimal(value) if value is not None else None)


def test_metadata_snapshots_composition_and_valuations(db_session):
    from app.models.enums import AssetType, DisclosureBatchStatus, MarketCapBucket
    from app.models.reference import (DisclosureBatch, MarketCapClassification, SchemeAaum,
                                     SchemeFundManager, SchemeHolding, SchemeReportedValuation)
    fund = seed(db_session)[0]
    db_session.add(SchemeAaum(scheme_id=fund.id, reference_period=date(2026,11,1), aaum_value=Decimal("500")))
    db_session.add(SchemeFundManager(scheme_id=fund.id, manager_name="Mira Cedar", match_method="MANUAL",
                                    managing_since=date(2021,12,7), reference_period=date(2026,11,1)))
    batch = DisclosureBatch(id=uuid4(), scheme_id=fund.id, amc_name="Cedar AMC",
                            as_of_date=date(2026,11,30), status=DisclosureBatchStatus.WRITTEN)
    db_session.add(batch)
    db_session.flush()
    for isin, weight, bucket in [("TEST00000001", "60", MarketCapBucket.LARGE),
                                  ("TEST00000002", "30", MarketCapBucket.SMALL)]:
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Invented Share", isin=isin,
                                    asset_type=AssetType.EQUITY_DOMESTIC, market_value=Decimal(weight), pct_to_nav=Decimal(weight)))
        db_session.add(MarketCapClassification(isin=isin, rank=1, bucket=bucket,
                            effective_date=date(2026,7,1), source_period=date(2026,6,30)))
    for metric, value in [("pe", "20"), ("pb", "3")]:
        db_session.add(SchemeReportedValuation(scheme_id=fund.id, reference_period=date(2026,11,30),
                            metric=metric, value=Decimal(value), basis="trailing", method="factsheet",
                            source_file="invented.pdf", page=1))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, fund.id)
    assert row.aum == 500 and row.manager_names == ["Mira Cedar"] and row.manager_count == 1
    assert row.stock_count == 2 and row.equity_pct == row.top10_weight == 90
    assert row.large_cap_pct == Decimal("66.6667") and row.small_cap_pct == Decimal("33.3333")
    assert row.pe == 20 and row.pb == 3 and row.pe_basis == "trailing"


def test_never_writes_user_tables(db_session):
    seed(db_session, 6)
    writes = []

    def audit(session, *_):
        for row in session.new | session.dirty | session.deleted:
            writes.append(type(row))
            assert isinstance(row, (ExploreFundMetrics, JobRun))
    event.listen(db_session, "before_flush", audit)
    try:
        job.run_explore_metrics(db_session, TODAY)
    finally:
        event.remove(db_session, "before_flush", audit)
    assert ExploreFundMetrics in writes and JobRun in writes


def test_values_equal_fund_page_for_twenty_funds(db_session):
    seed(db_session, 20)
    job.run_explore_metrics(db_session, TODAY)
    for row in metrics(db_session):
        page = inception_returns(db_session, db_session.get(Scheme, row.scheme_id), TODAY)
        assert row.ret_1m == row.ret_3m == row.ret_6m == row.ret_1y == Decimal("10")
        # 2023-12-07 to 2026-12-07 = 1096 days; 2021-12-07 to 2026-12-07 = 1826.
        assert row.ret_3y == Decimal("3.2250")
        assert row.ret_5y == Decimal("1.9234")
        for suffix in ("1m", "3m", "6m", "1y", "3y", "5y"):
            assert getattr(row, f"ret_{suffix}") == Decimal(page.rows["fund"][suffix.upper()])


def test_raw_category_benchmark_and_stored_keys(db_session):
    fund = seed(db_session)[0]
    identifier, key, family = fund.id, fund.search_key, fund.family_key
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    assert row.benchmark_key == "nifty_100"
    assert (row.category_raw, row.search_key, row.family_key) == (CATEGORY, key, family)


def test_young_periods_null_upsert_and_departed_funds(db_session):
    fund = seed(db_session, years=1)[0]
    identifier = fund.id
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    assert row.ret_3y is row.anchor_3y is None
    job.run_explore_metrics(db_session, TODAY)
    assert len(metrics(db_session)) == 1
    db_session.get(Scheme, identifier).is_active = False
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    assert not db_session.get(ExploreFundMetrics, identifier).is_live


@pytest.mark.parametrize("option,name", [("idcw_payout", "Cedar IDCW"), ("bonus", "Cedar Bonus"),
                                           ("growth", "Cedar ETF"), ("growth", "Cedar Segregated Portfolio")])
def test_unranked_options_and_side_pockets(db_session, option, name):
    funds = seed(db_session, 6, option=option)
    funds[0].name = name
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, funds[0].id)
    assert row.rank_3y is row.score is None
    if "Segregated" in name:
        assert row.eligibility != "ok"


def test_prices_bulk_read_once_per_pool(db_session):
    seed(db_session, 20)
    reads = []
    def audit(conn, cursor, statement, *args):
        if "nav_history" in statement.lower():
            reads.append(statement)
    event.listen(db_session.get_bind(), "before_cursor_execute", audit)
    try:
        job.run_explore_metrics(db_session, TODAY)
    finally:
        event.remove(db_session.get_bind(), "before_cursor_execute", audit)
    # Global freshness, pool bounds (load_pool), then two bulk price statements per pool, never
    # one per fund: the daily windows, then the boundary probes the windows cannot answer.
    assert len(reads) == 4


def test_ter_gap_and_risk_reuse(db_session):
    from app.services.fund_page.risk import compute_risk
    funds = seed(db_session, 6)
    for i, fund in enumerate(funds):
        db_session.add(SchemeTer(scheme_id=fund.id, reference_period=date(2026,11,1), ter_value=Decimal(i+1)))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    for fund in funds:
        row = db_session.get(ExploreFundMetrics, fund.id)
        risk = compute_risk(db_session, fund, TODAY)
        assert row.volatility_3y == Decimal(risk.volatility.value)
        assert row.max_drawdown_3y == Decimal(risk.max_drawdown.value)
        assert row.sharpe_3y == Decimal(risk.sharpe.value)
        assert row.ter_gap_bps == (row.ter - Decimal("3.5")) * 100


def test_beta_uses_fund_page_benchmark_choice(db_session):
    from app.models.enums import BenchmarkReturnType
    from app.models.reference import BenchmarkIndexHistory, BenchmarkIndexMaster, SchemeBenchmark
    from app.services.fund_page.risk import compute_risk
    fund = seed(db_session)[0]
    db_session.add(BenchmarkIndexMaster(key="invented_tri", nse_name="Invented TRI", family="test",
                                        source="tri_endpoint", return_type="tri", active=True))
    db_session.add(SchemeBenchmark(scheme_id=fund.id, declared_benchmark_name="Invented TRI",
                                  mapped_index_key="invented_tri", match_quality="exact",
                                  verified_on=TODAY, source="factsheet"))
    stored = set(db_session.scalars(select(NavHistory.date).where(NavHistory.scheme_id == fund.id)))
    for day in range(2, 150):
        when = TODAY-timedelta(days=day)
        if when not in stored:
            db_session.add(NavHistory(scheme_id=fund.id, date=when, nav=Decimal(100 + day % 11)))
        db_session.add(BenchmarkIndexHistory(index_name="invented_tri", date=when,
                      value=Decimal(200 + day % 7), return_type=BenchmarkReturnType.TRI))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    expected = compute_risk(db_session, fund, TODAY)
    assert expected.beta.value is not None
    assert db_session.get(ExploreFundMetrics, fund.id).beta_3y == Decimal(expected.beta.value)


def test_downside_reuses_existing_monthly_function(db_session):
    from app.services.analytics.risk_metrics import (_walk_series, compute_downside_deviation,
                                                    month_end_dates, monthly_returns)
    fund = seed(db_session)[0]
    db_session.add_all([
        NavHistory(scheme_id=fund.id, date=date(2026,9,30), nav=Decimal("100")),
        NavHistory(scheme_id=fund.id, date=date(2026,10,31), nav=Decimal("90")),
        NavHistory(scheme_id=fund.id, date=date(2026,11,30), nav=Decimal("99")),
    ])
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, fund.id)
    prices = list(db_session.execute(select(NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id == fund.id, NavHistory.date >= row.risk_window_start,
        NavHistory.date <= TODAY).order_by(NavHistory.date)))
    expected = compute_downside_deviation(monthly_returns(_walk_series(prices, month_end_dates(row.risk_window_start, TODAY))))
    assert expected is not None and expected > 0
    from app.services.fund_page.schemas import plain
    assert row.downside_dev == Decimal(plain(expected * 100, 4))


def test_job_registered_and_scheduled():
    from pathlib import Path
    from app.services.admin.job_catalog import CATALOG
    spec = next(s for s in CATALOG if s.name == "explore-metrics")
    assert spec.schedule == "45 6 * * *" and spec.expected_minutes == 90
    root = Path(__file__).resolve().parents[4]
    cron = (root / "deploy/leapswitch/crontab.leapswitch").read_text()
    assert any(line.split() == ["45", "6", "*", "*", "*", "$RUN", "explore-metrics",
                                "scripts/jobs/explore_metrics.py"] for line in cron.splitlines())
    assert (root / "backend/scripts/jobs/explore_metrics.py").is_file()


def test_stale_vs_pool_unranked_without_changing_returns(db_session):
    funds = seed(db_session, 7)
    identifier = funds[0].id
    db_session.query(NavHistory).filter_by(scheme_id=identifier, date=TODAY).delete()
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    assert row.ret_1y == 0 and row.nav_date == TODAY - timedelta(days=1)
    assert row.rank_1y is row.rank_3y is row.cat_rank is row.score is None
    assert row.peer_flag == "not_ranked" and "stale_vs_pool" in row.flags
    fresh = [r for r in metrics(db_session) if r.scheme_id != identifier]
    assert all(r.rank_1y == 1 and r.rank_1y_total == 6 and r.cat_size == 6 for r in fresh)


def test_no_per_scheme_reload_after_pool_commit(db_session):
    seed(db_session, 7)
    committed = False
    reads = []

    def after_commit(session):
        nonlocal committed
        committed = True

    def audit(conn, cursor, statement, *args):
        if committed and statement.lstrip().upper().startswith("SELECT"):
            if "FROM explore_fund_metrics" in statement or "FROM schemes" in statement:
                reads.append(statement)
    event.listen(db_session, "after_commit", after_commit)
    event.listen(db_session.get_bind(), "before_cursor_execute", audit)
    try:
        assert job.run_explore_metrics(db_session, TODAY).rows_written == 7
    finally:
        event.remove(db_session, "after_commit", after_commit)
        event.remove(db_session.get_bind(), "before_cursor_execute", audit)
    assert reads == []


def test_canonical_category_spellings_form_one_rankable_pool(db_session, monkeypatch):
    seed(db_session, 3)
    alias = "Equity Schemes - Large Cap Fund"
    seed(db_session, 3, category=alias)
    raw_lookup = job.benchmark_for
    calls = []

    def lookup(raw):
        calls.append(raw)
        return raw_lookup(raw)
    monkeypatch.setattr(job, "benchmark_for", lookup)
    report = job.run_explore_metrics(db_session, TODAY)
    assert (report.pools_total, report.pools_failed, report.rows_written) == (1, 0, 6)
    rows = metrics(db_session)
    assert {r.category_raw for r in rows} == {CATEGORY, alias}
    assert all(r.category_key == CATEGORY and r.cat_size == 6 and r.rank_3y_total == 6
               and r.rank_3y == 1 and r.benchmark_key == "nifty_100" for r in rows)
    assert CATEGORY in calls


def test_canonical_pool_conflicting_benchmarks_alerts_instead_of_splitting(db_session, monkeypatch, caplog):
    from app.services.explore.benchmarks import BenchmarkRef
    seed(db_session, 3)
    alias = "Equity Schemes - Large Cap Fund"
    seed(db_session, 3, category=alias)
    lookup = job.benchmark_for
    monkeypatch.setattr(job, "benchmark_for", lambda raw: BenchmarkRef("conflicting_tri", True)
                        if raw == alias else lookup(raw))
    report = job.run_explore_metrics(db_session, TODAY)
    assert report.pools_total == report.pools_failed == report.exit_code == 1
    assert not metrics(db_session)
    assert "EXPLORE_METRICS_ALERT" in caplog.text


def test_unmapped_category_benchmark_is_a_missing_input(db_session):
    seed(db_session, category="Invented unmapped category")
    job.run_explore_metrics(db_session, TODAY)
    row = metrics(db_session)[0]
    assert row.benchmark_key is None and "category_benchmark" in row.missing_inputs


@pytest.mark.parametrize("category,plan", [("Other category", "direct"), (CATEGORY, "regular")])
def test_score_copy_rejects_wrong_category_or_plan(db_session, category, plan):
    identifier = seed(db_session, 6)[0].id
    for day, cat, plan_type, score in [(1, CATEGORY, "direct", "70"), (2, category, plan, "99")]:
        db_session.add(FundScoreV2(scheme_id=identifier, as_of=date(2026,12,day), amfi_code="invented",
            sebi_category=cat, plan_type=plan_type, status="PUBLISHED", tier="FULL",
            score=Decimal(score), methodology_version="v2"))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    assert row.score == 70 and row.score_as_of == date(2026,12,1)


def test_composition_and_tenure_round_half_up_to_four_places(db_session):
    from app.models.enums import AssetType, DisclosureBatchStatus, MarketCapBucket
    from app.models.reference import DisclosureBatch, MarketCapClassification, SchemeFundManager, SchemeHolding
    from app.services.fund_page.schemas import plain
    identifier = seed(db_session)[0].id
    started = date(2021,12,6)
    db_session.add(SchemeFundManager(scheme_id=identifier, manager_name="Mira Cedar", match_method="MANUAL",
        managing_since=started, reference_period=date(2026,11,1)))
    batch = DisclosureBatch(id=uuid4(), scheme_id=identifier, amc_name="Cedar AMC",
        as_of_date=date(2026,11,30), status=DisclosureBatchStatus.WRITTEN)
    db_session.add(batch)
    db_session.flush()
    for isin, weight, bucket in [("TEST00000001", "0.5", MarketCapBucket.LARGE),
                                  ("TEST00000002", "63.5", MarketCapBucket.SMALL)]:
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Invented Share", isin=isin,
            asset_type=AssetType.EQUITY_DOMESTIC, market_value=Decimal(weight), pct_to_nav=Decimal(weight)))
        db_session.add(MarketCapClassification(isin=isin, rank=1, bucket=bucket,
            effective_date=date(2026,7,1), source_period=date(2026,6,30)))
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    assert row.large_cap_pct == Decimal("0.7813")
    assert row.longest_tenure_years == Decimal(plain(Decimal((TODAY-started).days) / 365, 4))


def test_downside_rounds_half_up_before_storage(db_session, monkeypatch):
    identifier = seed(db_session)[0].id
    monkeypatch.setattr(job, "compute_downside_deviation", lambda _: Decimal("0.0123445"))
    job.run_explore_metrics(db_session, TODAY)
    assert db_session.get(ExploreFundMetrics, identifier).downside_dev == Decimal("1.2345")


def test_refresh_preserves_values_owned_by_other_jobs(db_session):
    identifier = seed(db_session)[0].id
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    row.similar_ids = [str(uuid4())]
    row.idcw_frequency = "monthly"
    db_session.commit()
    job.run_explore_metrics(db_session, TODAY)
    row = db_session.get(ExploreFundMetrics, identifier)
    # X3-3 (8 Dec): J2 now owns similar_ids and overwrites it; idcw_frequency is still another job's.
    assert row.idcw_frequency == "monthly" and row.similar_ids == []


def test_rerun_of_only_the_failed_pool(db_session, monkeypatch, caplog):
    # Staging, 15 Dec: one pool failed (DiskFull); the log names it and --pool re-runs just it.
    original = job.compute_pool
    failing_pool(db_session, monkeypatch)
    first = job.run_explore_metrics(db_session, TODAY)
    assert first.pools_failed == 1
    assert "--pool 'Category 01:direct'" in caplog.text
    kept = {r.scheme_id: (r.computed_at, r.is_live) for r in metrics(db_session)}
    monkeypatch.setattr(job, "compute_pool", original)  # the failure has been fixed
    from datetime import datetime, timezone
    later = datetime(2026, 12, 7, 9, tzinfo=timezone.utc)
    report = job.run_explore_metrics(db_session, TODAY, now=later, only=[job.parse_pool_label("Category 01:direct")])
    assert (report.pools_total, report.pools_failed, report.rows_written, report.exit_code) == (1, 0, 1, 0)
    rows = metrics(db_session)
    assert len(rows) == 2
    for row in rows:
        if row.scheme_id in kept:
            assert (row.computed_at.replace(tzinfo=None), row.is_live) == (kept[row.scheme_id][0].replace(tzinfo=None), kept[row.scheme_id][1])
        else:
            assert row.category_key == "Category 01" and row.computed_at.replace(tzinfo=None) == later.replace(tzinfo=None)
    # A partial run is not a whole night: the success stamp stays absent.
    assert db_session.get(JobRun, "explore-metrics") is None


def test_rerun_of_an_unknown_pool_fails_loudly(db_session, caplog):
    seed(db_session)
    report = job.run_explore_metrics(db_session, TODAY, only=[("No Such Category", None)])
    assert (report.pools_total, report.pools_failed, report.rows_written, report.exit_code) == (0, 1, 0, 1)
    assert "unknown_pool=No Such Category:none" in caplog.text
    assert not metrics(db_session)


@pytest.mark.parametrize("label,expected", [
    ("Income:none", ("Income", None)), ("Equity Scheme - ELSS:direct", ("Equity Scheme - ELSS", "direct")),
    ("Equity Scheme - ELSS: Regular ", ("Equity Scheme - ELSS", "regular")),
])
def test_pool_labels_round_trip(label, expected):
    assert job.parse_pool_label(label) == expected
    assert job.parse_pool_label(job.pool_label(*expected)) == expected


@pytest.mark.parametrize("label", ["Income", ":direct", "Income:growth"])
def test_bad_pool_labels_are_refused(label):
    with pytest.raises(ValueError):
        job.parse_pool_label(label)
