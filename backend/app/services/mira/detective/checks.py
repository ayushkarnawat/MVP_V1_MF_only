"""Evidence timing for daily Indian prices, which do not supply an intraday time."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Literal, Protocol

IST = timezone(timedelta(hours=5, minutes=30))
FUND_SIMILAR_GAP_PCT = Decimal('0.5')
MARKET_MOVE_FRACTION = Decimal('1') / 3
SECTOR_MOVE_FRACTION = Decimal('0.5')
SECTOR_MIN_WEIGHT_PCT = Decimal('20')
MIN_SIMILAR_FUNDS = 5
SIP_WINDOW_DAYS = 7
INDIAN_MARKET_OPENS = time(9, 15)
INDIAN_MARKET_CLOSES = time(15, 30)
Verdict = Literal['x', 'ok', 'q']


class DatedEvent(Protocol):
    starts_at: datetime


def event_precedes_move(event: DatedEvent, on: date, *, since: date | None = None) -> bool:
    stamp = event.starts_at
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    local = stamp.astimezone(IST)
    foreign = any(tag.get('foreign') for tag in getattr(event, 'main_tags', ()))
    start = datetime.combine(since or on - timedelta(days=1), INDIAN_MARKET_CLOSES, IST)
    end = datetime.combine(on, INDIAN_MARKET_OPENS if foreign else INDIAN_MARKET_CLOSES, IST)
    return start < local < end if foreign else start < local <= end


def event_after_move(event: DatedEvent, on: date) -> bool:
    stamp = event.starts_at
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    foreign = any(tag.get('foreign') for tag in getattr(event, 'main_tags', ()))
    cutoff = datetime.combine(on, INDIAN_MARKET_OPENS if foreign else INDIAN_MARKET_CLOSES, IST)
    return stamp.astimezone(IST) >= cutoff if foreign else stamp.astimezone(IST) > cutoff


def fund_verdict(moved: Decimal, similar: Decimal | None) -> Verdict:
    if similar is None:
        return 'q'
    sign = (moved > 0) - (moved < 0)
    return 'ok' if (moved - similar) * sign >= FUND_SIMILAR_GAP_PCT else 'x'


def market_verdict(moved: Decimal, market: Decimal | None) -> Verdict:
    if market is None:
        return 'q'
    return 'x' if moved * market <= 0 or abs(market) < abs(moved) * MARKET_MOVE_FRACTION else 'ok'


def sector_verdict(moved: Decimal, sector: Decimal | None, weight: Decimal) -> Verdict:
    if sector is None:
        return 'q'
    return 'ok' if (moved * sector > 0 and abs(sector) >= abs(moved) * SECTOR_MOVE_FRACTION
                    and weight >= SECTOR_MIN_WEIGHT_PCT) else 'x'
