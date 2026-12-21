"""Risk tiles and category context, using the shared metric library."""
from datetime import date, datetime, timezone
from decimal import Decimal
from statistics import median
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, IndexPeMonthly, Scheme
from app.services import metrics as library
from app.services.explore.peer_pool import pool_for, resolve_subject
from app.services.explore.peer_rule import PeerFlag, peer_flag
from app.services.explore.pool_monthly import effective_annual_from_tbill, load_pool_monthly, monthly_returns
from app.services.fund_page.schemas import plain
from app.services.settings import get_setting

WINDOW_RETURNS = 36
PROVISIONAL_MIN_RETURNS = 24
MetricKey = Literal["volatility_3y", "sharpe_3y", "sortino", "beta", "max_drawdown_3y",
                    "down_capture", "alpha", "up_capture", "information_ratio", "r_squared"]
MetricReason = Literal["not_computable", "no_category_benchmark", "benchmark_history_short", "risk_free_series_missing"]
BenchmarkReason = Literal["no_category_benchmark", "benchmark_history_short"]


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["metrics_not_ready", "history_under_24_months"]


class Window(BaseModel):
    start: date
    end: date
    months: int
    months_used: int
    state: Literal["ready", "provisional"]


class Benchmark(BaseModel):
    key: str | None
    reason: BenchmarkReason | None


class RiskFree(BaseModel):
    series: str
    reason: Literal["risk_free_series_missing"] | None


class Peers(BaseModel):
    pool_size: int
    ranked: int
    flag: PeerFlag


class Placement(BaseModel):
    pct: str
    peers: int


class Metric(BaseModel):
    key: MetricKey
    value: str | None
    unit: Literal["percent", "ratio"]
    better: Literal["higher", "lower", "none"]
    basis: Literal["stored_3y_daily", "monthly_36m"]
    reason: MetricReason | None
    placement: Placement | None
    placement_reason: Literal["window_shorter_than_peers", "pool_under_minimum"] | None
    category_median: str | None


class FundValuationValue(BaseModel):
    value: str | None
    basis: str | None


class FundValuation(BaseModel):
    pe: FundValuationValue
    pb: FundValuationValue


class CategoryValuation(BaseModel):
    pe: str | None
    pb: str | None
    funds: int


class BenchmarkValuation(BaseModel):
    key: str | None
    pe: str | None
    month: date | None
    reason: Literal["no_index_pe"] | None


class Valuation(BaseModel):
    as_of: date | None
    fund: FundValuation
    category: CategoryValuation
    benchmark: BenchmarkValuation


class AgainstPeer(BaseModel):
    scheme_id: UUID
    name: str
    amc_name: str
    volatility_3y: str | None
    sharpe_3y: str | None
    max_drawdown_3y: str | None


class RiskSection(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    basis_scheme_id: UUID
    idcw_growth_twin: bool
    as_of: date
    computed_at: datetime
    window: Window
    benchmark: Benchmark
    risk_free: RiskFree
    peers: Peers
    metrics: list[Metric]
    valuation: Valuation
    against_peers: list[AgainstPeer]


# Order is the S15 tile order, followed by the two research metrics.
_METRICS: list[tuple[MetricKey, str, str, str | None]] = [
    ("volatility_3y", "percent", "lower", "volatility_3y"),
    ("sharpe_3y", "ratio", "higher", "sharpe_3y"),
    ("sortino", "ratio", "higher", None),
    ("beta", "ratio", "none", "beta_3y"),
    ("max_drawdown_3y", "percent", "higher", "max_drawdown_3y"),
    ("down_capture", "percent", "lower", None),
    ("alpha", "percent", "higher", None),
    ("up_capture", "percent", "higher", None),
    ("information_ratio", "ratio", "higher", None),
    ("r_squared", "ratio", "none", None),
]


def _tail_count(returns: list[Decimal | None]) -> int:
    count = 0
    for value in reversed(returns):
        if value is None:
            break
        count += 1
    return count


def _printed(value: Decimal | None, places: int = 4) -> str | None:
    return plain(value, places) if value is not None else None


def _valuation(db: Session, basis: ExploreFundMetrics, pool: list[ExploreFundMetrics],
               key: str | None, on: date) -> Valuation:
    pe = [row.pe for row in pool if row.pe is not None]
    pb = [row.pb for row in pool if row.pb is not None]
    index = db.scalars(select(IndexPeMonthly).where(
        IndexPeMonthly.index_key == key, IndexPeMonthly.month <= on, IndexPeMonthly.pe.is_not(None),
    ).order_by(IndexPeMonthly.month.desc()).limit(1)).first() if key else None
    return Valuation(
        as_of=basis.holdings_as_of,
        fund=FundValuation(pe=FundValuationValue(value=_printed(basis.pe, 2), basis=basis.pe_basis),
                           pb=FundValuationValue(value=_printed(basis.pb, 2), basis=basis.pb_basis)),
        category=CategoryValuation(pe=_printed(median(pe), 2) if len(pe) >= 6 else None,
                                   pb=_printed(median(pb), 2) if len(pb) >= 6 else None,
                                   funds=sum(row.pe is not None or row.pb is not None for row in pool)),
        benchmark=BenchmarkValuation(key=key, pe=_printed(index.pe, 2) if index else None,
                                      month=index.month if index else None, reason=None if index else "no_index_pe"),
    )


def risk_section(db: Session, scheme_id: UUID, *, now: datetime | None = None) -> RiskSection | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    with db.no_autoflush:
        if db.get(Scheme, scheme_id) is None:
            raise HTTPException(404, "Scheme not found.")
        subject = resolve_subject(db, scheme_id)
        if subject is None:
            return Unavailable(reason="metrics_not_ready")
        basis = subject.basis
        pool = pool_for(db, basis)
        reference = max((row.nav_date for row in pool if row.nav_date is not None), default=None)
        if reference is None:
            return Unavailable(reason="history_under_24_months")
        # the stored benchmark_key already applies the category map (metrics_job.compute_pool);
        # null means no category benchmark (H4-16)
        key = basis.benchmark_key
        series = get_setting(db, "risk_free.series", "tbill_91d", on=now.date())
        data = load_pool_monthly(db, [row.scheme_id for row in pool], benchmark_key=key,
                                 tbill_series=series, reference=reference, points=WINDOW_RETURNS + 1)
        returns = {sid: monthly_returns(prices) for sid, prices in data.prices.items()}
        counts = {sid: _tail_count(values) for sid, values in returns.items()}
        months = counts[basis.scheme_id]
        if months < PROVISIONAL_MIN_RETURNS:
            return Unavailable(reason="history_under_24_months")
        provisional = months < WINDOW_RETURNS
        benchmark_reason: BenchmarkReason | None = (
            "no_category_benchmark" if key is None else
            "benchmark_history_short" if data.benchmark is None or any(x is None for x in data.benchmark) else None
        )
        bench = monthly_returns(data.benchmark) if benchmark_reason is None else []
        # Non-positive TRI prices also invalidate benchmark-dependent metrics.
        if benchmark_reason is None and any(x is None for x in bench):
            benchmark_reason = "benchmark_history_short"
        rf_reason = "risk_free_series_missing" if data.tbill_pct is None or any(x is None for x in data.tbill_pct) else None
        rf = [effective_annual_from_tbill(x) for x in data.tbill_pct] if rf_reason is None else []
        calculated: dict[UUID, dict[str, Decimal | None]] = {}
        for row in pool:
            sid = row.scheme_id
            n = counts[sid]
            if n < WINDOW_RETURNS and sid != basis.scheme_id:
                continue
            f = returns[sid][-n:]
            b = bench[-n:]
            rates = rf[-(n + 1):]
            values = {"sortino": library.sortino(f, rates) if rf_reason is None else None}
            if benchmark_reason is None:
                values.update(down_capture=library.capture(f, b, "down"),
                              up_capture=library.capture(f, b, "up"),
                              information_ratio=library.information_ratio(f, b), r_squared=library.r_squared(f, b),
                              alpha=library.alpha(f, b, rates[1:]) if rf_reason is None else None)
                if values["alpha"] is not None:
                    values["alpha"] *= Decimal(100)
            calculated[sid] = values

        items = []
        sortino_count = 0
        for metric, unit, better, stored in _METRICS:
            value = getattr(basis, stored) if stored else calculated[basis.scheme_id].get(metric)
            ranked = [getattr(row, stored) if stored else calculated.get(row.scheme_id, {}).get(metric)
                      for row in pool if stored or counts[row.scheme_id] == WINDOW_RETURNS]
            ranked = [x for x in ranked if x is not None]
            if metric == "sortino":
                sortino_count = len(ranked)
            flag = peer_flag(len(ranked), db=db, on=now.date())
            reason = None
            if stored is None and metric != "sortino" and benchmark_reason is not None:
                reason = benchmark_reason
            elif metric in ("sortino", "alpha") and rf_reason is not None:
                reason = rf_reason
            elif value is None:
                reason = "not_computable"
            placement = None
            placement_reason = None
            category_median = None
            if value is not None:
                if flag != "not_ranked":
                    category_median = _printed(median(ranked))
                if provisional:
                    placement_reason = "window_shorter_than_peers"
                elif flag == "not_ranked":
                    placement_reason = "pool_under_minimum"
                else:
                    directed = [-x for x in ranked] if better == "lower" else ranked
                    target = -value if better == "lower" else value
                    if target not in directed:
                        # The basis fund's own figure is missing from the peer list (it ranks only funds with a full
                        # window): show the number and skip only this placement, never fail the card (21 Dec QA).
                        from app.services.admin import degraded
                        degraded.record_degraded("Explore risk section", "value_not_in_peer_list", str(scheme_id), metric)
                        placement_reason = None  # no wrong reason shown; the number stays, the placement is skipped
                    else:
                        pct = library.percentile_average_rank(directed, target)
                        if pct is not None:
                            placement = Placement(pct=plain(pct, 1), peers=len(ranked))
            items.append(Metric(key=metric, value=_printed(value), unit=unit, better=better,
                                basis="stored_3y_daily" if stored else "monthly_36m", reason=reason,
                                placement=placement, placement_reason=placement_reason, category_median=category_median))

        others = sorted((row for row in pool if row.scheme_id != basis.scheme_id),
                        key=lambda row: (row.aum is None, -row.aum if row.aum is not None else Decimal(0), row.scheme_id))[:5]
        return RiskSection(
            scheme_id=scheme_id, basis_scheme_id=basis.scheme_id, idcw_growth_twin=subject.via_twin,
            as_of=now.date(), computed_at=now,
            window=Window(start=data.grid[0], end=data.grid[-1], months=WINDOW_RETURNS, months_used=months,
                          state="provisional" if provisional else "ready"),
            benchmark=Benchmark(key=key, reason=benchmark_reason), risk_free=RiskFree(series=series, reason=rf_reason),
            peers=Peers(pool_size=len(pool), ranked=sortino_count, flag=peer_flag(sortino_count, db=db, on=now.date())),
            metrics=items, valuation=_valuation(db, basis, pool, key, now.date()),
            against_peers=[AgainstPeer(scheme_id=row.scheme_id, name=row.name, amc_name=row.amc_name,
                                      volatility_3y=_printed(row.volatility_3y), sharpe_3y=_printed(row.sharpe_3y),
                                      max_drawdown_3y=_printed(row.max_drawdown_3y)) for row in others],
        )
