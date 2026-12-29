"""The detective's specified evidence score; uncertainty never disappears."""
from collections.abc import Iterable
from typing import Literal, Protocol


class Verdict(Protocol):
    verdict: Literal['x', 'ok', 'q']


def confidence(guesses: Iterable[Verdict], *, event_before: bool = False) -> int:
    return min(90, 30 + 20 * sum(guess.verdict == 'x' for guess in guesses) + 20 * event_before)
