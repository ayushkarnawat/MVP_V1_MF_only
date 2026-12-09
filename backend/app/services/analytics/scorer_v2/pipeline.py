"""Pure monthly scoring orchestration over the shared metric library."""
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal, localcontext
from statistics import median as ordinary_median
from typing import TYPE_CHECKING, Literal
from uuid import UUID

from app.services.analytics.scorer_v2.universe import PeerGroup, SchemeRef
from app.services.explore.benchmarks import ter_gap_bps
from app.services.explore.peer_rule import peer_flag
from app.services.explore.score_card import NOT_SCORED_TEXT_KEYS
from app.services.explore.score_config import COMPONENT_KEYS
from app.services.explore.score_math import band_for, combine, rank_scores
from app.services.fund_page.schemas import plain
from app.services.metrics import library

if TYPE_CHECKING:
    from app.services.analytics.scorer_v2.inputs import SeriesBundle

_COLUMNS = dict(zip(COMPONENT_KEYS, ('p_median', 'p_hit', 'p_capture', 'p_ir', 'p_sortino', 's_pe', 'p_ter')))
_FULL_HORIZONS = ((12, Decimal('.2')), (36, Decimal('.4')), (60, Decimal('.4')))
_PROVISIONAL_HORIZONS = ((12, Decimal(1) / 3), (36, Decimal(2) / 3))


@dataclass
class FundResult:
    scheme_id: UUID
    tier: Literal['FULL', 'PROVISIONAL']
    raw: dict[str, Decimal | None]
    comps: dict[str, Decimal | None]
    score: Decimal | None
    band: str | None
    rank: int | None
    peer_count: int
    flags: list[str]
    display_only: dict[str, str | None]
    not_scored_reason: str | None
    benchmark_gaps: list[tuple[str, date]] = field(default_factory=list)


def _raw(bundle: 'SeriesBundle', ref: SchemeRef, months: int,
         horizons: tuple[tuple[int, Decimal], ...]) -> tuple[dict[str, Decimal | None], dict[str, Decimal | None]]:
    dates = bundle.month_ends[-months - 1:]
    values = bundle.nav[ref.scheme_id][-months - 1:]
    prices = list(zip(dates, values))
    benchmark = bundle.bench[-months - 1:]
    bench_ok = len(benchmark) == len(values) and all(v is not None and v > 0 for v in benchmark)
    median, hit = Decimal(0), Decimal(0) if bench_ok else None
    for horizon, weight in horizons:
        rolling = library.rolling_returns(prices, horizon)
        weights = library.recency_weights(len(rolling))
        median += weight * library.weighted_median(rolling, weights)
        if bench_ok:
            rolling_bench = library.rolling_returns(list(zip(dates, benchmark)), horizon)
            hit += weight * library.hit_rate(rolling, rolling_bench, weights) * Decimal(100)
    returns = [current / previous - 1 for previous, current in zip(values, values[1:])]
    bench_returns = [current / previous - 1 for previous, current in zip(benchmark, benchmark[1:])] if bench_ok else []
    annual_rf = bundle.rf_annual if months == 84 else getattr(bundle, 'rf_annual_provisional', None)
    if annual_rf is None:
        raise ValueError(f'risk-free input missing for {months}-return run')
    pe_fund = bundle.pe_fund_3m.get(ref.scheme_id)
    pe_bench = bundle.pe_bench_3m
    raw = dict(median=median, hit=hit,
               capture=library.capture_ratio(returns, bench_returns),
               ir=library.information_ratio(returns, bench_returns),
               sortino=library.sortino(returns, [annual_rf]),
               relpe=pe_fund / pe_bench if pe_fund is not None and pe_fund > 0 and pe_bench is not None and pe_bench > 0 else None,
               ter=bundle.ter.get(ref.scheme_id))
    rf = [annual_rf] * len(returns)
    return raw, dict(max_drawdown=library.max_drawdown(prices),
                     up_capture=library.capture(returns, bench_returns, 'up'),
                     down_capture=library.capture(returns, bench_returns, 'down'),
                     alpha=library.alpha(returns, bench_returns, rf),
                     beta=library.beta(returns, bench_returns),
                     r_squared=library.r_squared(returns, bench_returns),
                     tracking_error=library.tracking_error(returns, bench_returns))


def _components(raw: dict[UUID, dict[str, Decimal | None]]) -> dict[UUID, dict[str, Decimal | None]]:
    result = {identity: {} for identity in raw}
    for key in COMPONENT_KEYS:
        values = {identity: (row['relpe'] if key == 'pe' else
                            -row[key] if key == 'ter' and row[key] is not None else row[key])
                  for identity, row in raw.items()}
        peers = [value for value in values.values() if value is not None]
        for identity, value in values.items():
            result[identity][key] = (library.pe_score(value) if key == 'pe' else
                                     library.percentile_average_rank(peers, value) if value is not None else None)
    return result


def _run(group: PeerGroup, bundle: 'SeriesBundle', funds: list[SchemeRef], months: int,
         horizons: tuple[tuple[int, Decimal], ...], peer_count: int) -> list[FundResult]:
    metrics = {ref.scheme_id: _raw(bundle, ref, months, horizons) for ref in funds}
    components = _components({identity: pair[0] for identity, pair in metrics.items()})
    results = []
    for ref in funds:
        raw, display = metrics[ref.scheme_id]
        combined = combine(components[ref.scheme_id])
        flags = list(combined.flags)
        if group.flag == 'small_peer_group':
            flags.append('LOW_CONFIDENCE')
        if raw['relpe'] is not None and raw['relpe'] < Decimal('.60'):
            flags.append('PE_DATA_CHECK')
        results.append(FundResult(ref.scheme_id, 'FULL', raw,
                       {_COLUMNS[key]: value for key, value in combined.components.items()},
                       combined.score, band_for(combined.score) if combined.scored else None,
                       None, peer_count, flags, {},
                       None if combined.scored else 'too_much_data_missing'))
    scored = [row for row in results if row.score is not None]
    alpha_ok = bool(scored) and all(metrics[row.scheme_id][1]['r_squared'] is not None
                                  and metrics[row.scheme_id][1]['r_squared'] >= Decimal('.70') for row in scored)
    ters = [row.raw['ter'] for row in results if row.raw['ter'] is not None]
    ter_median = ordinary_median(ters) if ters else None
    for row in results:
        display = metrics[row.scheme_id][1].copy()
        display['alpha'] = display['alpha'] * 100 if alpha_ok and display['alpha'] is not None else None
        if display['tracking_error'] is not None:
            display['tracking_error'] *= 100
        display['ter_vs_median_bps'] = ter_gap_bps(row.raw['ter'], ter_median) if row.raw['ter'] is not None and ter_median is not None else None
        row.display_only = {key: plain(value, 1) if value is not None else None for key, value in display.items()}
    ranks = rank_scores({str(row.scheme_id): row.score for row in results})
    for row in results:
        row.rank = ranks[str(row.scheme_id)]
    return results


def score_group(group: PeerGroup, bundle: 'SeriesBundle', as_of: date) -> list[FundResult]:
    if not bundle.month_ends or bundle.month_ends[-1] != as_of:
        raise ValueError('series must end at as_of')
    with localcontext() as ctx:
        ctx.prec = 50
        def clean(ref: SchemeRef, count: int) -> bool:
            values = bundle.nav.get(ref.scheme_id, [])
            return (len(values) == len(bundle.month_ends) and len(values) >= count
                    and all(value is not None and value > 0 for value in values[-count:]))

        full = [ref for ref in group.full if clean(ref, 85)]
        provisional = [ref for ref in group.provisional if clean(ref, 37)]
        peer_count = len(full)
        group = replace(group, flag=peer_flag(peer_count, minimum=group.peer_minimum))
        gaps = [(group.category_key, month) for month, value in zip(bundle.month_ends, bundle.bench)
                if value is None]
        if group.flag != 'not_ranked' and (bundle.rf_annual is None or
                (provisional and getattr(bundle, 'rf_annual_provisional', None) is None)):
            raise ValueError('risk-free input missing for scoring run')
        if group.flag == 'not_ranked':
            identities = dict.fromkeys([ref.scheme_id for ref in group.full + group.provisional] + list(group.not_scored))
            return [FundResult(identity, 'FULL', {}, {}, None, None, None, peer_count, [], {},
                               group.not_scored.get(identity, 'small_group').removeprefix('not_scored.'), gaps)
                    for identity in identities]
        rows = _run(group, bundle, full, 84, _FULL_HORIZONS, peer_count)
        if provisional:
            horizons = ((12, Decimal(1) / 3), (36, Decimal(2) / 3))
            provisional_ids = {ref.scheme_id for ref in provisional}
            for row in _run(group, bundle, full + provisional, 36, horizons, peer_count):
                if row.scheme_id in provisional_ids:
                    row.tier, row.rank = 'PROVISIONAL', None
                    row.flags.append('PROVISIONAL')
                    rows.append(row)
        by_id = {row.scheme_id: row for row in rows}
        reasons = dict(group.not_scored)
        for ref in group.full + group.provisional:
            if ref.scheme_id not in by_id:
                reasons[ref.scheme_id] = 'data_gap' if ref in group.full else NOT_SCORED_TEXT_KEYS['history_under_3_years']
        for identity, reason in reasons.items():
            by_id[identity] = FundResult(identity, 'FULL', {}, {}, None, None, None, peer_count, [], {}, reason)
        order = [ref.scheme_id for ref in group.full + group.provisional] + list(group.not_scored)
        for row in by_id.values():
            row.benchmark_gaps = gaps
        return [by_id[identity] for identity in dict.fromkeys(order)]
