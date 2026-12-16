from decimal import Decimal
from pathlib import Path

import pytest

from app.services.explore.score_config import COMPONENT_KEYS, WEIGHTS
from app.services.explore.score_math import band_for, combine, rank_scores
from app.services.fund_page.schemas import plain
from tests.services.metrics.spec_9_4_fixture import ROWS


def components(row):
    values = dict(zip(COMPONENT_KEYS, row.percentiles))
    if row.name.startswith("DSP"):
        values["ir"] = None
    if row.name.startswith("Taurus"):
        values["capture"] = None
    return values


def test_example_9_4_reproduces_nippon_77_7_and_dsp_84_2():
    dsp, nippon = [combine(components(row)) for row in ROWS[:2]]
    assert (dsp.scored, dsp.score, dsp.missing_weight, dsp.flags) == (
        True, Decimal("84.245"), Decimal("0.10"), ("DATA_INCOMPLETE:ir",))
    assert (band_for(dsp.score), plain(dsp.score, 1)) == ("Excellent", "84.2")
    assert (nippon.score, nippon.flags, band_for(nippon.score), plain(nippon.score, 1)) == (
        Decimal("77.705"), (), "Good", "77.7")


def test_all_25_exact_scores_and_rank_order():
    results = {row.name: combine(components(row)) for row in ROWS}
    for row in ROWS:
        assert results[row.name].score == row.exact_corrected, row.name
        assert results[row.name].scored
    indices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 11, 13, 15, 14, 16, 17, 18, 19, 21, 20, 22, 23, 24]
    assert rank_scores({name: result.score for name, result in results.items()}) == {
        ROWS[index].name: rank for rank, index in enumerate(indices, 1)}
    bands = ["Excellent"] + ["Good"] * 7 + ["Average"] * 7 + ["Below Average"] * 7 + ["Weak"] * 3
    assert [band_for(results[ROWS[i].name].score) for i in indices] == bands
    taurus = results[ROWS[4].name]
    assert (taurus.missing_weight, taurus.flags) == (Decimal("0.25"), ("DATA_INCOMPLETE:capture",))


def test_t7_ir_missing_is_incomplete_but_scored():
    result = combine({k: Decimal("90") for k in COMPONENT_KEYS if k != "ir"})
    assert result.scored and result.missing_weight == Decimal("0.10")
    assert result.flags == ("DATA_INCOMPLETE:ir",)
    assert result.components["ir"] == Decimal("50")


def test_t8_three_missing_not_scored():
    result = combine({k: Decimal("90") for k in COMPONENT_KEYS if k not in ("capture", "ir", "sortino")})
    assert (result.scored, result.score, result.missing_weight) == (False, None, Decimal("0.50"))
    assert result.flags == ("DATA_INCOMPLETE:capture", "DATA_INCOMPLETE:ir", "DATA_INCOMPLETE:sortino")


def test_t9_weights_sum_to_exactly_100():
    assert tuple(WEIGHTS) == COMPONENT_KEYS
    assert list(WEIGHTS.values()) == list(map(Decimal, (20, 15, 25, 10, 15, 10, 5)))
    assert sum(WEIGHTS.values()) == Decimal("100")


def test_exactly_25_percent_missing_is_scored():
    values = {k: Decimal("100") for k in COMPONENT_KEYS}
    values["capture"] = None
    result = combine(values)
    assert (result.scored, result.missing_weight, result.score) == (True, Decimal("0.25"), Decimal("87.5"))


def test_30_percent_missing_not_scored():
    result = combine({k: Decimal("100") for k in COMPONENT_KEYS if k not in ("capture", "ter")})
    assert (result.scored, result.score, result.missing_weight) == (False, None, Decimal("0.30"))


def test_missing_never_respread():
    values = components(ROWS[0])
    assert combine(values).score == Decimal("84.245")
    assert combine(values).score != sum(WEIGHTS[k] * v for k, v in values.items() if v is not None) / Decimal("90")


@pytest.mark.parametrize("score,band", [("79.95", "Excellent"), ("79.94", "Good"),
    ("64.95", "Good"), ("49.95", "Average"), ("34.95", "Below Average"), ("34.94", "Weak")])
def test_band_edges(score, band):
    assert band_for(Decimal(score)) == band


def test_rank_ties_share_the_lowest_rank():
    assert rank_scores(dict(zip("abcd", map(Decimal, (90, 80, 80, 70))))) == dict(zip("abcd", (1, 2, 2, 4)))
    assert rank_scores({"a": Decimal("80.01"), "b": Decimal("80.02")}) == {"b": 1, "a": 2}


def test_rank_empty():
    assert rank_scores({}) == {}


def test_unknown_component_key_raises():
    with pytest.raises(ValueError):
        combine({"other": Decimal("50")})


def test_weights_are_read_only():
    with pytest.raises(TypeError):
        WEIGHTS["ir"] = Decimal("20")


def test_no_float_in_score_modules():
    for name in ("score_config.py", "score_math.py"):
        assert "float" not in (Path(__file__).parents[3] / "app/services/explore" / name).read_text()
