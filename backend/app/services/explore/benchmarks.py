"""Scorer V2 category TRI keys, separate from the displayed fund benchmark."""
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from types import MappingProxyType


@dataclass(frozen=True)
class BenchmarkRef:
    index_name: str
    verified: bool


# Canonical SEBI categories; index_name is the stored benchmark registry key.
# Multi Cap verification: Scorer V2 decisions (3 Dec 2026), section 7.
CATEGORY_BENCHMARK: Mapping[str, BenchmarkRef] = MappingProxyType({
    "Equity Scheme - Large Cap Fund": BenchmarkRef("nifty_100", True),
    "Equity Scheme - Large & Mid Cap Fund": BenchmarkRef("nifty_largemidcap_250", True),
    "Equity Scheme - Mid Cap Fund": BenchmarkRef("nifty_midcap_150", True),
    "Equity Scheme - Small Cap Fund": BenchmarkRef("nifty_smallcap_250", True),
    "Equity Scheme - Multi Cap Fund": BenchmarkRef("nifty500_multicap_50_25_25", True),
    "Equity Scheme - Flexi Cap Fund": BenchmarkRef("nifty_500", True),
    "Equity Scheme - Focused Fund": BenchmarkRef("nifty_500", True),
    "Equity Scheme - ELSS": BenchmarkRef("nifty_500", True),
    "Equity Scheme - Value Fund": BenchmarkRef("nifty_500", True),
    "Equity Scheme - Contra Fund": BenchmarkRef("nifty_500", True),
    "Equity Scheme - Dividend Yield Fund": BenchmarkRef("nifty_500", True),
})


def benchmark_for(category_key: str) -> BenchmarkRef | None:
    return CATEGORY_BENCHMARK.get(category_key)


def ter_gap_bps(ter: Decimal, same_plan_category_median: Decimal) -> Decimal:
    return ((ter - same_plan_category_median) * Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP,
    )
