"""The detective's specified evidence score; uncertainty never disappears."""
from collections.abc import Iterable
from typing import Literal, Protocol


class Verdict(Protocol):
    text: str
    verdict: Literal['x', 'ok', 'q']


def confidence(guesses: Iterable[Verdict], *, event_before: bool = False) -> int:
    reasons = [g for g in guesses if g.text in {'guess.fund', 'guess.market', 'guess.sector'}]
    ruled_out = {g.text for g in reasons if g.verdict == 'x'}
    if any(g.text == 'guess.sector' and g.verdict == 'q'
           and getattr(g, 'evidence', {}).get('weight', 100) >= 20 for g in reasons):
        ruled_out.discard('guess.sector')
    event = event_before and any(g.text == 'guess.sector' and g.verdict == 'ok' for g in reasons)
    cap = 90 if any(g.verdict == 'ok' for g in reasons) else 50
    return min(cap, 30 + 20 * len(ruled_out) + 20 * event)
