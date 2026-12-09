"""Publication decision against the last published monthly score."""
from decimal import Decimal, ROUND_HALF_UP


def decide_status(previous_published: Decimal | None, new: Decimal | None) -> tuple[str, str | None]:
    if new is None:
        return 'HELD', 'data_gap'
    if previous_published is not None:
        delta = (new - previous_published).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
        if abs(delta) > Decimal(15):
            return 'HELD', f'moved {delta:+.1f} points'
    return 'PUBLISHED', None
