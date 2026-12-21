"""J2 materializes reference data one category/plan transaction at a time."""
from collections import defaultdict
from collections.abc import Collection
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import logging
from statistics import median
from threading import Lock
from uuid import UUID

from sqlalchemy import Date, Uuid, case, column, func, select, text, tuple_, union_all, update, values
from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session

from app.models.enums import AssetType, BenchmarkReturnType, DisclosureBatchStatus
from app.models.news import JobRun
from app.models.reference import (
    BenchmarkIndexHistory, DisclosureBatch, ExploreFundMetrics, FundScoreV2,
    NavHistory, Scheme, SchemeAaum, SchemeFundManager, SchemeHolding, SchemeTer,
    SchemeReportedValuation, StockMaster,
)
from app.services.analytics.cap_allocation import classify_isins
from app.services.analytics.valuation import fund_valuation
from app.services.analytics.risk_free import risk_free_for_period
from app.services.analytics.risk_metrics import (
    _walk_series, compute_downside_deviation, month_end_dates, monthly_returns,
)
from app.services.analytics.scheme_universe import canonical_category, is_index_fund, load_pool
from app.services.classifier_overrides import overrides_for
from app.services.explore.benchmarks import benchmark_for, ter_gap_bps
from app.services.explore.history_status import SHORT_HISTORY, min_depth, nav_counts
from app.services.explore.peer_rule import PoolRow, peer_flag, pick_pool_rows
from app.services.explore.similar import top_similar
from app.services.fund_classification import AssetClass, DebtType, classify_fund
from app.services.fund_page.performance import months_back
from app.services.fund_page.benchmark_select import benchmark_choices
from app.services.fund_page.returns import _return_pct, _row_on_or_before
from app.services.fund_page.risk import beta, cagr, daily_returns, max_drawdown, sample_std
from app.services.fund_page.schemas import plain
from app.services.settings import get_setting

logger = logging.getLogger(__name__)
JOB_NAME = "explore-metrics"
FAILED_RUN_NAME = "explore-metrics-failed"
LOCK_KEY = 710206
FORMULA_VERSION = "fund-page-v1"
_SQLITE_LOCKS: dict[object, Lock] = {}
_LOCKS_GUARD = Lock()
_PERIODS = {"1m": 1, "3m": 3, "6m": 6, "1y": 12, "3y": 36, "5y": 60}
_SCORES = {
    "score": "score", "band": "band", "return_percentile": "p_median",
    "consistency_percentile": "p_hit", "downside_risk_percentile": "p_sortino",
    "risk_adjusted_percentile": "p_ir", "upside_participation_percentile": "p_capture",
    "valuation_percentile": "s_pe", "cost_efficiency_percentile": "p_ter",
    "flags": "flags", "score_as_of": "as_of",
}


@dataclass(frozen=True)
class MetricsRunReport:
    pools_total: int = 0
    pools_failed: int = 0
    rows_written: int = 0
    exit_code: int = 0


@contextmanager
def metrics_lock(db: Session):
    """Keep the Postgres session lock across pool commits; SQLite uses a process lock."""
    bind = db.get_bind()
    engine = bind.engine if isinstance(bind, Connection) else bind
    if bind.dialect.name == "postgresql":
        with engine.connect() as connection:
            acquired = bool(connection.scalar(text("SELECT pg_try_advisory_lock(:key)"), {"key": LOCK_KEY}))
            try:
                yield acquired
            finally:
                if acquired:
                    connection.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": LOCK_KEY})
    else:
        # File-backed engines pointing at the same DB share a lock; distinct memory DBs do not.
        key = engine if engine.url.database in (None, "", ":memory:") else str(engine.url)
        with _LOCKS_GUARD:
            lock = _SQLITE_LOCKS.setdefault(key, Lock())
        acquired = lock.acquire(blocking=False)
        try:
            yield acquired
        finally:
            if acquired:
                lock.release()


_WINDOW_BRANCHES = 100
# Boundary probes per branch (funds), a few branches per statement, so a legacy pool of thousands
# of funds never becomes one huge statement.
_PROBE_FUNDS = 500
_PROBE_BRANCHES = 10


def _union(statements):
    return statements[0] if len(statements) == 1 else union_all(*statements)


def _chunks(targets: dict[UUID, date]):
    keys = sorted(targets)
    return [{key: targets[key] for key in keys[i:i + _PROBE_FUNDS]} for i in range(0, len(keys), _PROBE_FUNDS)]


def _newest_on_or_before(targets: dict[UUID, date], *, oldest: bool = False, dialect: str = "sqlite"):
    """One (scheme, date, nav) row per scheme: its newest price on or before its own target
    (its oldest one, when `oldest`), each a correlated LIMIT 1 probe of the (scheme_id, date) key
    instead of an aggregate over the whole history."""
    days = set(targets.values())
    if len(days) == 1 or dialect != "postgresql":
        # A shared target stays a literal so Postgres prunes partitions while planning. SQLite
        # (tests, small) cannot name VALUES columns, so it maps each scheme to its target in a CASE.
        driver, key = Scheme, Scheme.id
        bound = next(iter(days)) if len(days) == 1 else case(targets, value=Scheme.id)
        where = [Scheme.id.in_(sorted(targets))]
    else:
        # Per-fund targets (a legacy pool's funds each ended on their own day): a VALUES list makes
        # the target a plain outer value. The CASE form is searched linearly once per partition per
        # probe; at 3,000 funds that alone took a minute on the synthetic staging data.
        driver = values(column("scheme_id", Uuid), column("target", Date), name="targets").data(
            sorted(targets.items()))
        key, bound, where = driver.c.scheme_id, driver.c.target, []
    order = NavHistory.date.asc() if oldest else NavHistory.date.desc()
    probe = select(NavHistory.date).where(NavHistory.scheme_id == key, NavHistory.date <= bound)
    return select(
        key,
        probe.order_by(order).limit(1).scalar_subquery(),
        probe.with_only_columns(NavHistory.nav).order_by(order).limit(1).scalar_subquery(),
    ).select_from(driver).where(*where)


def _prices(db: Session, pool: list[PoolRow], today: date):
    """Each fund's prices of its last 36 months plus the boundary prices its returns need.

    The rows are exactly those of the single J2 statement this replaced (differential test:
    tests/services/explore/test_metrics_prices.py): every price in [months_back(end, 36), today],
    plus the newest price on or before each return target and the first price on or before today.
    That statement's per-row CASE start and OR/tuple-IN boundary set defeated the (scheme_id, date)
    index, and each boundary was a MAX over a fund's whole history: on staging (21.9M prices) one
    pool's statement ran for minutes. Here the window is a range scan per fund (funds grouped by
    their common start date) and a boundary is a LIMIT 1 probe, made only when the window cannot
    answer it: if the window holds a price on or before the target, the newest such price is the
    boundary, because every older price lies before the window."""
    ends = {r.scheme_id: min(r.nav_date, today) for r in pool if r.nav_date is not None}
    result = defaultdict(list)
    if not ends:
        return result
    by_start = defaultdict(list)
    for identifier, end in ends.items():
        by_start[months_back(end, 36)].append(identifier)
    windows = [select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav).where(
        NavHistory.scheme_id.in_(sorted(group)), NavHistory.date >= start, NavHistory.date <= today)
        for start, group in sorted(by_start.items())]
    # Live funds share one start; stale and matured ones each bring their own, so a pool full of
    # them is read in a few statements of bounded size rather than one with thousands of branches.
    for offset in range(0, len(windows), _WINDOW_BRANCHES):
        for identifier, day, nav in db.execute(_union(windows[offset:offset + _WINDOW_BRANCHES])):
            result[identifier].append((day, nav))
    for rows in result.values():
        rows.sort()
    # Ten years is read for forward compatibility; 0078 has no ret_10y/anchor_10y columns.
    kinds = [lambda end, months=months: months_back(end, months) for months in (*_PERIODS.values(), 120)]
    kinds.append(lambda end: end - timedelta(days=1))
    probes, dialect = [], db.get_bind().dialect.name
    for kind in kinds:
        pending = {}
        for identifier, end in ends.items():
            target = kind(end)
            rows = result.get(identifier, ())
            if not rows or rows[0][0] > target:
                pending[identifier] = target
        probes.extend(_newest_on_or_before(chunk, dialect=dialect) for chunk in _chunks(pending))
    # Funds without any price up to `today` have no `end` and no first price either.
    probes.extend(_newest_on_or_before(chunk, oldest=True, dialect=dialect)
                  for chunk in _chunks(dict.fromkeys(ends, today)))
    seen = {identifier: {row[0] for row in rows} for identifier, rows in result.items()}
    for offset in range(0, len(probes), _PROBE_BRANCHES):
        for identifier, day, nav in db.execute(_union(probes[offset:offset + _PROBE_BRANCHES])):
            days = seen.setdefault(identifier, set())
            if day is not None and day not in days:  # A boundary may also be a window price or another one.
                days.add(day)
                result[identifier].append((day, nav))
    for rows in result.values():
        rows.sort()
    return result


def _latest(db: Session, model, ids: list[UUID], period, today: date, *conditions):
    """Bulk-read the latest reference snapshot without leaking future observations."""
    ranked = select(model, func.row_number().over(
        partition_by=model.scheme_id, order_by=period.desc()).label("position")
    ).where(model.scheme_id.in_(ids), period <= today, *conditions).subquery()
    from sqlalchemy.orm import aliased
    return {row.scheme_id: row for row in db.scalars(select(aliased(model, ranked)).where(ranked.c.position == 1))}


def _risk(db: Session, scheme: Scheme, prices, benchmark, today: date, free_cache, overrides):
    """Reuse Risk tab primitives and its one-year minimum and shared-date rules."""
    if not prices or (prices[-1][0] - prices[0][0]).days < 365:
        return {}
    end = prices[-1][0]
    start = max(prices[0][0], months_back(end, 36))
    rows = [row for row in prices if row[0] >= start]
    returns = daily_returns(rows)
    volatility = sample_std(returns) * Decimal(252).sqrt()
    annual = cagr(rows)
    if (start, end) not in free_cache:
        free_cache[start, end] = risk_free_for_period(db, start, end).rate
    rate = free_cache[start, end]
    classification = classify_fund(scheme.sebi_category, scheme.name, override=overrides.get(scheme.id))
    sharpe = (annual - rate) / volatility if annual is not None and volatility else None
    if classification.debt_type in {DebtType.OVERNIGHT_LIQUID, DebtType.MONEY_MARKET}:
        sharpe = None
    fund_by_day = dict(rows)
    shared = sorted(set(fund_by_day) & set(benchmark))
    beta_value = None
    if classification.asset_class != AssetClass.DEBT and len(shared) >= 120:
        beta_value = beta(daily_returns([(d, fund_by_day[d]) for d in shared]),
                          daily_returns([(d, benchmark[d]) for d in shared]))
    def rounded(value):
        return Decimal(plain(value, 4)) if value is not None else None
    # The shared function returns a monthly, unannualized fraction; store percent.
    downside = compute_downside_deviation(monthly_returns(_walk_series(rows, month_end_dates(start, end))))
    return dict(volatility_3y=rounded(volatility * 100), max_drawdown_3y=rounded(max_drawdown(rows)),
                sharpe_3y=rounded(sharpe), beta_3y=rounded(beta_value), risk_free_rate=rate,
                downside_dev=rounded(downside * 100) if downside is not None else None,
                risk_window_start=start, risk_window_end=end, risk_points=len(returns))


def _composition(db: Session, ids: list[UUID], today: date, nav_dates):
    """Return composition and its latest written holdings; pending and future batches stay out."""
    latest = select(DisclosureBatch.scheme_id, func.max(DisclosureBatch.as_of_date).label("as_of")).where(
        DisclosureBatch.scheme_id.in_(ids), DisclosureBatch.as_of_date <= today,
        DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
    ).group_by(DisclosureBatch.scheme_id).subquery()
    rows = db.execute(select(DisclosureBatch.scheme_id, DisclosureBatch.as_of_date, SchemeHolding)
        .join(latest, (latest.c.scheme_id == DisclosureBatch.scheme_id) & (latest.c.as_of == DisclosureBatch.as_of_date))
        .outerjoin(SchemeHolding, SchemeHolding.batch_id == DisclosureBatch.id)).all()
    grouped = defaultdict(list)
    dates = {}
    for identifier, as_of, holding in rows:
        dates[identifier] = as_of
        if holding is not None:
            grouped[identifier].append(holding)
    isins = {h.isin for _, _, h in rows if h is not None and h.isin}
    caps = {as_of: classify_isins(db, isins, as_of) for as_of in set(dates.values())}
    master = {s.isin: s for s in db.scalars(select(StockMaster).where(StockMaster.isin.in_(isins)))}
    reported = defaultdict(list)
    for reading in db.scalars(select(SchemeReportedValuation).where(
            SchemeReportedValuation.scheme_id.in_(ids), SchemeReportedValuation.metric.in_(["pe", "pb"]),
            SchemeReportedValuation.reference_period <= today).order_by(SchemeReportedValuation.reference_period.desc())):
        reported[reading.scheme_id, reading.metric].append(reading)
    result = {}
    equity = {AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL}
    for identifier, as_of in dates.items():
        holdings = grouped[identifier]
        stocks = [h for h in holdings if h.asset_type in equity]
        values = dict(holdings_as_of=as_of,
            stock_count=len({h.isin for h in stocks if h.isin}),
            equity_pct=sum((h.pct_to_nav for h in stocks), Decimal(0)),
            top10_weight=sum(sorted((h.pct_to_nav for h in stocks), reverse=True)[:10], Decimal(0)))
        totals = defaultdict(Decimal)
        for holding in stocks:
            bucket = caps[as_of].get(holding.isin)
            if bucket:
                totals[bucket.value] += holding.pct_to_nav
        total = sum(totals.values(), Decimal(0))
        for label, bucket in (("large", "LARGE"), ("mid", "MID"), ("small", "SMALL")):
            values[f"{label}_cap_pct"] = Decimal(plain(totals[bucket] / total * 100, 4)) if total else None
        nav_date = nav_dates.get(identifier)
        if nav_date:
            readings = {metric: next((r for r in reported[identifier, metric] if r.reference_period <= nav_date), None)
                        for metric in ("pe", "pb")}
            ratios = fund_valuation([(h, h.pct_to_nav) for h in stocks], master, readings, nav_date)
            for metric, value in ratios.resolved.items():
                values[metric] = Decimal(value.value) if value.value is not None else None
                values[f"{metric}_basis"] = value.basis
        result[identifier] = values
    return result, grouped


def compute_pool(db: Session, category: str, plan: str | None, schemes: dict[UUID, Scheme], today: date,
                 computed_at: datetime):
    """Build a pool in memory; the caller alone commits or rolls it back."""
    category_key = canonical_category(category)
    spellings = sorted({s.sebi_category for s in schemes.values()
                        if canonical_category(s.sebi_category) == category_key
                        and (s.plan_type.value if s.plan_type is not None else None) == plan})
    references = {raw: benchmark_for(raw) for raw in spellings}
    mapped = [raw for raw, ref in references.items() if ref is not None]
    if len({references[raw].index_name for raw in mapped}) > 1:
        raise ValueError(f"EXPLORE_METRICS_ALERT conflicting category benchmarks: {spellings}")
    # Union raw loader results before choosing representatives or counting peers.
    candidates = [r for raw in spellings for r in load_pool(db, raw, plan, on=today)
                  if r.scheme_id in schemes and not r.is_legacy_class]
    # Prefer Growth for deduplication; an income-only fund still gets an unranked row.
    growth = {(r.fund_key, r.plan_type) for r in candidates if r.option_kind == "growth"}
    pool = pick_pool_rows([r for r in candidates if r.option_kind == "growth"
                          or (r.fund_key, r.plan_type) not in growth])
    if not pool:
        return []
    prices = _prices(db, pool, today)
    ids = [r.scheme_id for r in pool]
    ters = _latest(db, SchemeTer, ids, SchemeTer.reference_period, today)
    sizes = _latest(db, SchemeAaum, ids, SchemeAaum.reference_period, today)
    scores = _latest(db, FundScoreV2, ids, FundScoreV2.as_of, today,
        FundScoreV2.status == "PUBLISHED", func.upper(FundScoreV2.plan_type) == str(plan).upper(),
        tuple_(FundScoreV2.scheme_id, FundScoreV2.sebi_category).in_(
            [(sid, schemes[sid].sebi_category) for sid in ids]))
    managers = defaultdict(list)
    for row in db.scalars(select(SchemeFundManager).where(SchemeFundManager.scheme_id.in_(ids),
        SchemeFundManager.reference_period <= today).order_by(SchemeFundManager.reference_period.desc(),
                                                             SchemeFundManager.sequence_order)):
        if not managers[row.scheme_id] or row.reference_period == managers[row.scheme_id][0].reference_period:
            managers[row.scheme_id].append(row)
    composition, holdings = _composition(db, ids, today, {sid: rows[-1][0] for sid, rows in prices.items() if rows})
    benchmark_ref = benchmark_for(mapped[0] if mapped else category)  # Raw mapped SEBI spelling.
    # Beta uses the fund page's chosen benchmark, not the category benchmark.
    choices = benchmark_choices(db, {sid: schemes[sid] for sid in ids})
    benchmark_keys = {choice.index_key for choice in choices.values() if choice.index_key is not None}
    benchmark = defaultdict(dict)
    if benchmark_keys:
        start = min((max(rows[0][0], months_back(rows[-1][0], 36)) for rows in prices.values() if rows), default=today)
        for key, day, value in db.execute(select(BenchmarkIndexHistory.index_name, BenchmarkIndexHistory.date,
                                                BenchmarkIndexHistory.value).where(
            BenchmarkIndexHistory.index_name.in_(benchmark_keys),
            BenchmarkIndexHistory.return_type == BenchmarkReturnType.TRI,
            BenchmarkIndexHistory.date >= start, BenchmarkIndexHistory.date <= today)):
            benchmark[key][day] = value
    overrides = overrides_for(db, on=today)
    # Owner decision 15 Dec 2026: too few stored prices means no returns, risk or rank (history_status.py).
    # `values` holds every price of the last 36 months plus boundary anchors, so a fund with at least
    # `depth` of them has enough; only the others need a full count, which keeps the night's reads small.
    depth = min_depth(db, today)
    counts = nav_counts(db, [sid for sid in ids if len(prices[sid]) < depth], today)
    free_cache = {}
    result = []
    for picked in pool:
        scheme = schemes[picked.scheme_id]
        values = prices[scheme.id]
        first, last = (values[0], values[-1]) if values else (None, None)
        short = counts.get(scheme.id, (len(values), None))[0] < depth
        side_pocket = any(word in scheme.name.lower() for word in ("segregated", "side pocket", "side-pocket"))
        index = is_index_fund(scheme.name, scheme.sebi_category)
        eligibility = ("side_pocket" if side_pocket else "plan_unknown" if plan is None
                       else SHORT_HISTORY if short else "ok")
        row = ExploreFundMetrics(scheme_id=scheme.id, name=scheme.name, base_name=scheme.base_name,
            amc_name=scheme.amc_name, category_key=category_key, category_raw=scheme.sebi_category,
            plan_type=plan, option_kind=scheme.option_kind, isin=scheme.isin, isin_reinvest=scheme.isin_reinvest,
            amfi_code=scheme.amfi_code, search_key=scheme.search_key, family_key=scheme.family_key,
            is_live=bool(last and (today-last[0]).days <= 30), is_index_fund=index, eligibility=eligibility,
            nav=last[1] if last else None, nav_date=last[0] if last else None,
            source_nav_date=last[0] if last else None, first_nav_date=first[0] if first else None,
            history_days=(last[0]-first[0]).days if last else 0,
            nav_stale_days=(today-last[0]).days if last else None,
            computed_at=computed_at, formula_version=FORMULA_VERSION,
            benchmark_key=benchmark_ref.index_name if benchmark_ref else None)
        if last and not short:
            for suffix, months in _PERIODS.items():
                anchor = _row_on_or_before(values, months_back(last[0], months))
                setattr(row, f"anchor_{suffix}", anchor[0] if anchor else None)
                value = _return_pct(anchor, last, annualised=months > 12) if anchor else None
                setattr(row, f"ret_{suffix}", Decimal(value) if value is not None else None)
            row.anchor_since_inception = first[0]
            value = _return_pct(first, last, annualised=(last[0]-first[0]).days > 365)
            row.ret_since_inception = Decimal(value) if value is not None else None
            previous = _row_on_or_before(values, last[0]-timedelta(days=1))
            value = _return_pct(previous, last, annualised=False) if previous else None
            row.ret_1d = Decimal(value) if value is not None else None
            for key, value in _risk(db, scheme, values, benchmark[choices[scheme.id].index_key], today, free_cache, overrides).items():
                setattr(row, key, value)
        ter = ters.get(scheme.id)
        if ter:
            row.ter, row.ter_period = ter.ter_value, ter.reference_period
        size = sizes.get(scheme.id)
        if size:
            row.aum, row.aum_period = size.aaum_value, size.reference_period
        names = managers[scheme.id]
        if names:
            row.manager_names = [m.manager_name for m in names]
            row.manager_count, row.manager_ref_period = len(names), names[0].reference_period
            starts = [m.managing_since for m in names if m.managing_since is not None and m.managing_since <= today]
            if starts:
                row.manager_since = min(starts)
                row.longest_tenure_years = Decimal(plain(Decimal((today-min(starts)).days) / Decimal(365), 4))
        for key, value in composition.get(scheme.id, {}).items():
            setattr(row, key, value)
        result.append(row)
    # Opus re-check: the reference end date comes from rank candidates only, so one index fund or
    # side pocket with a later price cannot unrank a whole category.
    candidates = [r for r in result if r.is_live and r.eligibility == "ok"
                  and r.option_kind == "growth" and not r.is_index_fund and r.nav_date is not None]
    pool_latest = max((r.nav_date for r in candidates), default=None)
    eligible = [r for r in candidates if r.nav_date == pool_latest]
    flag = peer_flag(len(eligible), db=db, on=today)
    ter_values = [r.ter for r in eligible if r.ter is not None]
    for row in result:
        ranked = row in eligible and flag != "not_ranked"
        row.peer_flag = flag if row in eligible else "not_ranked"
        row.cat_size = len(eligible)
        row.not_scored_reason = None if ranked and row.scheme_id in scores else "no_published_score" if ranked else "not_ranked"
        if ranked and row.scheme_id in scores:
            for target, source in _SCORES.items():
                setattr(row, target, getattr(scores[row.scheme_id], source))
            row.cat_rank = scores[row.scheme_id].rank
        if row in candidates and row.nav_date != pool_latest:
            row.flags = [*(row.flags or []), "stale_vs_pool"]
        if row.ter is not None and ter_values:
            row.ter_gap_bps = ter_gap_bps(row.ter, median(ter_values))
        row.missing_inputs = [label for label, value in (
            ("nav", row.nav), ("ret_3y", row.ret_3y), ("risk", row.volatility_3y),
            ("ter", row.ter), ("aum", row.aum), ("manager", row.manager_ref_period),
            ("holdings", row.holdings_as_of), ("pe", row.pe), ("pb", row.pb),
            ("category_benchmark", row.benchmark_key),
        ) if value is None]
    # Same category and plan; reuse the latest written disclosure holdings already read for composition.
    peers = [r for r in result if r.is_live and r.eligibility != "side_pocket"]
    similar = top_similar({r.scheme_id: holdings.get(r.scheme_id, []) for r in peers})
    for row in result:
        row.similar_ids = [str(sid) for sid in similar.get(row.scheme_id, [])]
    for suffix in ("1y", "3y", "5y"):
        peers = [r for r in eligible if getattr(r, f"ret_{suffix}") is not None]
        period_flag = peer_flag(len(peers), db=db, on=today)
        for row in peers:
            setattr(row, f"rank_{suffix}_total", len(peers))
            if period_flag != "not_ranked":
                value = getattr(row, f"ret_{suffix}")
                setattr(row, f"rank_{suffix}", 1 + sum(getattr(p, f"ret_{suffix}") > value for p in peers))
    return result


def _record_failed_night(db: Session, stamp: datetime) -> None:
    # job_runs has no status column; a failed night gets its own row, whose last_success_at
    # holds when that failed run happened (owner decision 8 Dec evening, item 7). No migration.
    run = db.get(JobRun, FAILED_RUN_NAME)
    if run is None:
        db.add(JobRun(job_name=FAILED_RUN_NAME, last_success_at=stamp))
    else:
        run.last_success_at = stamp
    db.commit()


def pool_label(category: str, plan: str | None) -> str:
    """The --pool argument of scripts/jobs/explore_metrics.py that re-runs just this pool."""
    return f"{canonical_category(category)}:{plan or 'none'}"


def parse_pool_label(label: str) -> tuple[str, str | None]:
    category, sep, plan = label.rpartition(":")
    if not sep or not category.strip() or plan.strip().lower() not in {"direct", "regular", "none"}:
        raise ValueError(f"expected CATEGORY:direct|regular|none, got {label!r}")
    plan = plan.strip().lower()
    return canonical_category(category), None if plan == "none" else plan


def run_explore_metrics(db: Session, today: date, *, now: datetime | None = None,
                        only: Collection[tuple[str, str | None]] | None = None) -> MetricsRunReport:
    """Refuse unsafe inputs; isolate failures so earlier pools remain committed.

    `only` re-runs just those (canonical category, plan) pools, e.g. the ones a night logged as
    failed. Such a partial run leaves every other pool's rows, their is_live flags and the night's
    job_runs success stamp alone; it still records a failed night if one of its pools fails."""
    stamp = now or datetime.combine(today, datetime.min.time(), tzinfo=timezone.utc)
    with metrics_lock(db) as acquired:
        if not acquired:
            logger.warning("explore-metrics: another run holds the lock")
            return MetricsRunReport()
        if not get_setting(db, "explore.gap_repair_done", False, on=today):
            logger.warning("EXPLORE_METRICS_ALERT refused=gap_repair_not_done; explore.gap_repair_done is not true")
            _record_failed_night(db, stamp)
            return MetricsRunReport()
        newest = db.scalar(select(func.max(NavHistory.date)).where(NavHistory.date <= today))
        if newest is None or newest < today-timedelta(days=4):
            logger.warning("EXPLORE_METRICS_ALERT refused=stale_prices; newest stored price is missing or older than 4 days")
            _record_failed_night(db, stamp)
            return MetricsRunReport()
        # Scalar snapshots prevent expire_all() from causing an implicit SELECT per scheme.
        records = db.execute(select(*Scheme.__table__.c).where(Scheme.is_active.is_(True))).mappings().all()
        schemes = {r["id"]: Scheme(**r) for r in records}
        groups = defaultdict(list)
        for scheme in schemes.values():
            groups[canonical_category(scheme.sebi_category),
                   scheme.plan_type.value if scheme.plan_type is not None else None].append(scheme.sebi_category)
        # Keep a raw spelling for the loader/benchmark interfaces; group by canonical key.
        pools = [(min(raws), plan) for (_, plan), raws in sorted(
            groups.items(), key=lambda item: (item[0][0], item[0][1] or ""))]
        written = failed = 0
        if only is not None:
            wanted = {(canonical_category(c), p) for c, p in only}
            found = {(canonical_category(c), p) for c, p in pools}
            for category, plan in sorted(wanted - found, key=lambda item: (item[0], item[1] or "")):
                logger.warning("EXPLORE_METRICS_ALERT unknown_pool=%s", pool_label(category, plan))
                failed += 1
            pools = [(c, p) for c, p in pools if (canonical_category(c), p) in wanted]
            logger.info("explore-metrics: partial run of %d pool(s)", len(pools))
        postgres = db.get_bind().dialect.name == "postgresql"
        live_ids = set()
        for category, plan in pools:
            try:
                if postgres:
                    # Staging, 15 Dec: parallel workers of one big legacy pool's statement exhausted the
                    # container's /dev/shm (DiskFull). The loader's statements are index probes that gain
                    # nothing from parallelism; SET LOCAL ends with this pool's transaction.
                    db.execute(text("SET LOCAL max_parallel_workers_per_gather = 0"))
                rows = compute_pool(db, category, plan, schemes, today, stamp)
                # Load existing metrics once, then update ORM objects so before_flush can audit writes.
                existing = {r.scheme_id: r for r in db.scalars(select(ExploreFundMetrics).where(
                    ExploreFundMetrics.scheme_id.in_([r.scheme_id for r in rows])))}
                for row in rows:
                    previous = existing.get(row.scheme_id)
                    if previous is None:
                        db.add(row)
                    else:
                        for column in ExploreFundMetrics.__table__.columns:
                            if column.name not in {"scheme_id", "idcw_frequency"}:
                                setattr(previous, column.name, getattr(row, column.name))
                pool_live_ids = [r.scheme_id for r in rows if r.is_live]
                db.commit()
                written += len(rows)
                live_ids.update(pool_live_ids)
            except Exception:
                db.rollback()
                failed += 1
                live_ids.update(s.id for s in schemes.values() if canonical_category(s.sebi_category) == canonical_category(category)
                                and (s.plan_type.value if s.plan_type is not None else None) == plan)
                logger.exception("explore-metrics: pool failed category=%s plan=%s; re-run it alone with --pool %r",
                                 category, plan, pool_label(category, plan))
            finally:
                db.expire_all()
                rows = None
                existing = None
        # Failed pools retain their last good snapshot; obsolete representatives are never deleted.
        # A partial run saw only some pools, so it cannot tell which other rows went stale.
        if only is None:
            db.execute(update(ExploreFundMetrics).where(ExploreFundMetrics.scheme_id.not_in(live_ids)).values(is_live=False))
        if failed:
            logger.warning("EXPLORE_METRICS_ALERT pools_failed=%d pools_total=%d", failed, len(pools))
            _record_failed_night(db, stamp)
        elif only is not None:
            logger.info("explore-metrics: partial run succeeded; the night's success stamp is unchanged")
        else:
            run = db.get(JobRun, JOB_NAME)
            if run is None:
                db.add(JobRun(job_name=JOB_NAME, last_success_at=stamp))
            else:
                run.last_success_at = stamp
        db.commit()
        return MetricsRunReport(len(pools), failed, written, int(failed * 10 > len(pools)))
