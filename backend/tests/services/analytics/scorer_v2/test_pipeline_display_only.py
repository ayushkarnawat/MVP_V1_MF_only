from decimal import Decimal as D

from app.services.analytics.scorer_v2 import pipeline
from app.services.metrics import library


def test_display_only_keys_match_score_card_expectations(sample):
    from app.services.explore.score_card import ScoreCard
    row = pipeline.score_group(*sample)[0]
    assert set(row.display_only) == {'max_drawdown', 'up_capture', 'down_capture', 'alpha',
                                     'beta', 'r_squared', 'tracking_error', 'ter_vs_median_bps'}
    assert ScoreCard.model_fields['display_only'].annotation == dict[str, str | None]
    assert all(value is None or D(value).as_tuple().exponent == -1 for value in row.display_only.values())


def test_alpha_none_when_any_scored_fund_r2_below_0_70(sample):
    group, bundle, _ = sample
    first = pipeline.score_group(*sample)
    assert any(row.display_only['alpha'] is not None for row in first)
    prices = [D(100)]
    for i in range(84):
        prices.append(prices[-1] * (D('.98') if i % 2 else D('1.04')))
    bundle.nav[group.full[-1].scheme_id] = prices
    assert all(row.display_only['alpha'] is None for row in pipeline.score_group(*sample))


def test_ter_vs_median_in_bps_same_plan(sample):
    rows = pipeline.score_group(*sample)
    assert rows[0].display_only['ter_vs_median_bps'] == '-45.0'
    assert rows[-1].display_only['ter_vs_median_bps'] == '45.0'
