from decimal import Decimal as D

import pytest

from app.services.analytics.scorer_v2 import pipeline
from app.services.metrics import library


def test_idempotent_pure_function(sample):
    assert pipeline.score_group(*sample) == pipeline.score_group(*sample)


def test_full_metrics_match_library_and_horizons(sample):
    group, bundle, as_of = sample
    result = pipeline.score_group(*sample)[0]
    prices = list(zip(bundle.month_ends, bundle.nav[result.scheme_id]))
    bench = list(zip(bundle.month_ends, bundle.bench))
    median = hit = D(0)
    for h, weight in ((12, D('.2')), (36, D('.4')), (60, D('.4'))):
        f, b = library.rolling_returns(prices, h), library.rolling_returns(bench, h)
        w = library.recency_weights(len(f))
        median += weight * library.weighted_median(f, w)
        hit += weight * library.hit_rate(f, b, w) * 100
    assert result.raw['median'].quantize(D('1e-24')) == median.quantize(D('1e-24'))
    assert result.raw['hit'].quantize(D('1e-24')) == hit.quantize(D('1e-24'))
    assert result.tier == 'FULL' and result.peer_count == 10
    assert result.rank is not None and result.band is not None


@pytest.mark.parametrize('missing,scored', [(['ir'], True), (['capture'], True), (['median', 'ir'], False)])
def test_missing_components_neutral_without_respread(sample, monkeypatch, missing, scored):
    original = pipeline._raw
    def raw(*args):
        values, display = original(*args)
        values.update({key: None for key in missing})
        return values, display
    monkeypatch.setattr(pipeline, '_raw', raw)
    result = pipeline.score_group(*sample)[0]
    assert (result.score is not None) == scored
    for key in missing:
        assert result.comps['p_' + key] == 50
        assert 'DATA_INCOMPLETE:' + key in result.flags
    if not scored:
        assert result.not_scored_reason == 'too_much_data_missing'
    else:
        from app.services.explore.score_math import combine
        comps = {key: result.comps['s_pe' if key == 'pe' else 'p_' + key]
                 for key in ('median', 'hit', 'capture', 'ir', 'sortino', 'pe', 'ter')}
        assert result.score == combine(comps).score


def test_missing_rf_aborts_not_6_5_percent(sample):
    sample[1].rf_annual = None
    with pytest.raises(ValueError, match='risk.free'):
        pipeline.score_group(*sample)


def test_capture_null_when_under_12_down_months(sample):
    sample[1].bench = [D(100) + i for i in range(85)]
    assert pipeline.score_group(*sample)[0].raw['capture'] is None


def test_zero_tracking_error_gives_null_ir(sample):
    sample[1].nav[sample[0].full[0].scheme_id] = sample[1].bench[:]
    assert pipeline.score_group(*sample)[0].raw['ir'] is None


def test_ties_take_average_rank_in_percentile(sample):
    group, bundle, _ = sample
    bundle.nav = {ref.scheme_id: bundle.bench[:] for ref in group.full}
    results = pipeline.score_group(*sample)
    assert {r.comps['p_median'] for r in results} == {D(50)}


def test_equal_scores_share_best_competition_rank(sample):
    group, bundle, _ = sample
    bundle.nav = {ref.scheme_id: bundle.bench[:] for ref in group.full}
    bundle.ter = {ref.scheme_id: D(1) for ref in group.full}
    results = pipeline.score_group(*sample)
    assert len({r.score for r in results}) == 1
    assert {r.rank for r in results} == {1}


def test_ter_lower_is_higher_percentile(sample):
    rows = pipeline.score_group(*sample)
    assert rows[0].comps['p_ter'] == 100
    assert rows[-1].comps['p_ter'] == 0


@pytest.mark.parametrize('relpe,score', [('1.30', '100'), ('1.80', '0'), ('.59', '100')])
def test_pe_score_bounds_and_data_check(sample, relpe, score):
    group, bundle, _ = sample
    bundle.pe_fund_3m[group.full[0].scheme_id] = D(relpe) * bundle.pe_bench_3m
    row = pipeline.score_group(*sample)[0]
    assert row.comps['s_pe'] == D(score)
    assert ('PE_DATA_CHECK' in row.flags) == (D(relpe) < D('.60'))
