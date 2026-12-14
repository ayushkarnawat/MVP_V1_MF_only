from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from app.services.analytics.benchmark_registry import get_index
from app.services.explore.benchmarks import CATEGORY_BENCHMARK, benchmark_for, ter_gap_bps

EXPECTED = {
    "Large Cap Fund": "nifty_100",
    "Large & Mid Cap Fund": "nifty_largemidcap_250",
    "Mid Cap Fund": "nifty_midcap_150",
    "Small Cap Fund": "nifty_smallcap_250",
    "Multi Cap Fund": "nifty500_multicap_50_25_25",
    "Flexi Cap Fund": "nifty_500",
    "Focused Fund": "nifty_500",
    "ELSS": "nifty_500",
    "Value Fund": "nifty_500",
    "Contra Fund": "nifty_500",
    "Dividend Yield Fund": "nifty_500",
}


def test_all_eleven_categories_mapped():
    assert set(CATEGORY_BENCHMARK) == {f"Equity Scheme - {name}" for name in EXPECTED}
    for category, key in EXPECTED.items():
        ref = benchmark_for(f"Equity Scheme - {category}")
        assert ref.index_name == key
        assert get_index(ref.index_name).return_type == "tri"
        assert ref.verified is True


def test_multi_cap_series_is_the_blend():
    ref = benchmark_for("Equity Scheme - Multi Cap Fund")
    assert get_index(ref.index_name).nse_name == "Nifty500 Multicap 50:25:25"
    assert ref.verified is True
    with pytest.raises(FrozenInstanceError):
        ref.verified = False


def test_other_category_returns_none():
    assert benchmark_for("Debt Scheme - Liquid Fund") is None
    assert benchmark_for("Equity Scheme - Sectoral/ Thematic") is None
    assert benchmark_for("unknown") is None


@pytest.mark.parametrize("ter,median,expected", [
    ("1.25", "1.00", "25.00"), ("0.75", "1.00", "-25.00"),
    ("1.00", "1.00", "0.00"), ("1.00005", "1.00", "0.01"),
    ("0.99995", "1.00", "-0.01"),
])
def test_ter_gap_in_bps(ter, median, expected):
    gap = ter_gap_bps(Decimal(ter), Decimal(median))
    assert isinstance(gap, Decimal) and gap == Decimal(expected)
    assert gap.as_tuple().exponent == -2
