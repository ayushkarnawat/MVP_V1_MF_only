"""Evidence timing for daily Indian prices, which do not supply an intraday time."""
from datetime import date, datetime, timedelta, timezone
from typing import Protocol

IST = timezone(timedelta(hours=5, minutes=30))


class DatedEvent(Protocol):
    starts_at: datetime


def event_precedes_move(event: DatedEvent, on: date) -> bool:
    stamp = event.starts_at
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(IST).date() < on
