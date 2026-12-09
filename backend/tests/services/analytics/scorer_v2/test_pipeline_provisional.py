from copy import deepcopy
from decimal import Decimal as D
from uuid import UUID

import pytest

from app.services.analytics.scorer_v2 import pipeline
from app.services.analytics.scorer_v2.universe import SchemeRef
from app.services.metrics import library


def add_provisional(sample):
    group, bundle, _ = sample
    ref = SchemeRef(UUID(int=99), '100099', 'DIRECT', 37)
    group.provisional.append(ref)
    bundle.nav[ref.scheme_id] = [None] * 48 + bundle.nav[group.full[0].scheme_id][-37:]
    bundle.ter[ref.scheme_id] = D('.1')
    bundle.pe_fund_3m[ref.scheme_id] = D(20)
    return ref


def test_provisional_fund_has_no_rank_and_flag_provisional(sample):
    ref = add_provisional(sample)
    row = next(r for r in pipeline.score_group(*sample) if r.scheme_id == ref.scheme_id)
    assert row.tier == 'PROVISIONAL' and row.rank is None and row.peer_count == 10
    assert 'PROVISIONAL' in row.flags


def test_provisional_percentiles_use_all_peers_on_36_months(sample):
    ref = add_provisional(sample)
    group, bundle, _ = sample
    row = pipeline.score_group(*sample)[-1]
    values = [pipeline._raw(bundle, r, 36, pipeline._PROVISIONAL_HORIZONS)[0]['median']
              for r in group.full + group.provisional]
    assert row.comps['p_median'] == library.percentile_average_rank(values, values[-1])
    assert row.comps['p_ter'] == 100


def test_full_funds_results_identical_with_and_without_provisional_peers(sample):
    before = pipeline.score_group(*sample)
    add_provisional(sample)
    assert pipeline.score_group(*sample)[:10] == before


def test_horizons_for_provisional_are_one_third_two_thirds(sample):
    ref = add_provisional(sample)
    row = pipeline.score_group(*sample)[-1]
    bundle = sample[1]
    prices = list(zip(bundle.month_ends[-37:], bundle.nav[ref.scheme_id][-37:]))
    bench = list(zip(bundle.month_ends[-37:], bundle.bench[-37:]))
    medians, hits = [], []
    for h in (12, 36):
        f, b = library.rolling_returns(prices, h), library.rolling_returns(bench, h)
        weights = library.recency_weights(len(f))
        medians.append(library.weighted_median(f, weights))
        hits.append(library.hit_rate(f, b, weights) * 100)
    assert abs(row.raw['median'] - (medians[0] + 2 * medians[1]) / 3) < D('1e-25')
    assert abs(row.raw['hit'] - (hits[0] + 2 * hits[1]) / 3) < D('1e-25')


@pytest.mark.parametrize('count', [5, 6, 9, 10])
def test_peer_boundaries(sample, count):
    group, _, _ = sample
    group.full = group.full[:count]
    group.flag = 'not_ranked' if count < 6 else 'small_peer_group' if count < 10 else 'none'
    add_provisional(sample)
    rows = pipeline.score_group(*sample)
    if count < 6:
        assert rows == []
    else:
        assert all(('LOW_CONFIDENCE' in row.flags) == (count < 10) for row in rows)
        assert all(row.peer_count == count for row in rows)


@pytest.mark.parametrize('hole,tier', [(10, 'PROVISIONAL'), (70, 'FULL')])
def test_nav_hole_inside_window_makes_fund_not_full_tier(sample, hole, tier):
    group, bundle, _ = sample
    bad = group.full[-1]
    # A late hole cannot be repaired by joining disjoint clean segments.
    bundle.nav[bad.scheme_id][hole] = None
    rows = pipeline.score_group(*sample)
    bad_row = next(r for r in rows if r.scheme_id == bad.scheme_id)
    if hole == 10:
        assert bad_row.tier == tier and bad_row.score is not None and bad_row.rank is None
    else:
        assert bad_row.score is None
        assert bad_row.not_scored_reason == 'not_scored.history_under_3_years'
    clean = deepcopy(sample)
    clean[0].full = clean[0].full[:-1]
    # The damaged fund is excluded from full percentiles; clean funds are unchanged.
    assert [r.score for r in rows[:-1]] == [r.score for r in pipeline.score_group(*clean)]
