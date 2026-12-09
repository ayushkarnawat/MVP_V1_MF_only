"""Pure score combination, displayed bands and competition ranks."""
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from app.services.explore.score_config import (
    BAND_FLOORS, BAND_LOWEST, COMPONENT_KEYS, MAX_MISSING_WEIGHT, NEUTRAL, SCORE_DP, WEIGHTS,
)


@dataclass(frozen=True)
class ScoreResult:
    score: Decimal | None
    scored: bool
    missing_weight: Decimal
    components: dict[str, Decimal]
    flags: tuple[str, ...]


def combine(components: Mapping[str, Decimal | None]) -> ScoreResult:
    if components.keys() - WEIGHTS.keys():
        raise ValueError("Unknown score component")
    missing = tuple(key for key in COMPONENT_KEYS if components.get(key) is None)
    filled = {key: NEUTRAL if components.get(key) is None else components[key] for key in COMPONENT_KEYS}
    missing_weight = sum((WEIGHTS[key] for key in missing), Decimal("0")) / Decimal("100")
    scored = missing_weight <= MAX_MISSING_WEIGHT
    score = sum((WEIGHTS[key] * filled[key] for key in COMPONENT_KEYS), Decimal("0")) / Decimal("100") if scored else None
    return ScoreResult(score, scored, missing_weight, filled, tuple(f"DATA_INCOMPLETE:{key}" for key in missing))


def band_for(score: Decimal) -> str:
    rounded = score.quantize(Decimal(1).scaleb(-SCORE_DP), rounding=ROUND_HALF_UP)
    return next((band for band, floor in BAND_FLOORS if rounded >= floor), BAND_LOWEST)


def rank_scores(scores: Mapping[str, Decimal | None]) -> dict[str, int | None]:
    result: dict[str, int | None] = {key: None for key in scores}
    previous: Decimal | None = None
    rank = 0
    scored = [(key, score.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))
              for key, score in scores.items() if score is not None]
    for position, (key, score) in enumerate(sorted(scored, key=lambda pair: pair[1], reverse=True), 1):
        if score != previous:
            rank = position
        result[key] = rank
        previous = score
    return result
