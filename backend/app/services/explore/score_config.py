"""Shared Scorer V2 score configuration."""
from collections.abc import Mapping
from decimal import Decimal
from types import MappingProxyType

# Spec section 9.4, stored component order.
COMPONENT_KEYS = ("median", "hit", "capture", "ir", "sortino", "pe", "ter")
# Pratik's corrected weights, 3 Dec 2026, decisions section 1.
WEIGHTS: Mapping[str, Decimal] = MappingProxyType(dict(zip(
    COMPONENT_KEYS, map(Decimal, (20, 15, 25, 10, 15, 10, 5)),
)))
# X4-14 score-card bar contract.
BAR_KEYS = {"median": "rolling_returns", "hit": "beats_benchmark", "capture": "market_capture",
            "ir": "information_ratio", "sortino": "sortino", "pe": "valuation", "ter": "cost"}
# Spec section 6.3, neutral substitution without weight redistribution.
NEUTRAL = Decimal("50")
# Spec section 6.3, fraction of total weight allowed to be missing.
MAX_MISSING_WEIGHT = Decimal("0.25")
# Spec section 7, band floors on the displayed score.
BAND_FLOORS = (("Excellent", Decimal("80")), ("Good", Decimal("65")),
               ("Average", Decimal("50")), ("Below Average", Decimal("35")))
# Spec section 7, below the lowest floor.
BAND_LOWEST = "Weak"
# Decisions section 2, displayed score precision.
SCORE_DP = 1
# Scorer V2 developer specification version.
METHODOLOGY_VERSION = "2.0"
