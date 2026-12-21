import uuid
from datetime import date, datetime
from typing import Literal

from app.services.freshness import FamilyFreshnessRow, Route
from app.services.home.schemas import HomeModel


class SourceCoverageOut(HomeModel):
    source: Literal["cas", "mfcentral"]
    covered_to: date
    detail: Literal["detailed", "summary"] | None


class FreshnessRowOut(HomeModel):
    member_id: uuid.UUID
    name: str
    relation: str
    status: Literal["up_to_date", "due_soon", "outdated", "no_statements"]
    days: int | None
    last_date: date | None
    source: Literal["cas", "mfcentral"] | None
    detail: Literal["detailed", "summary"] | None
    next_due: date | None
    sources: list[SourceCoverageOut]
    last_route: Route | None
    routes: list[Route]
    note: Literal["wait_until", "paused", "not_responding"] | None
    wait_until: date | None
    fetched_at: datetime | None
    reminders_on: bool

    @classmethod
    def from_row(cls, row: FamilyFreshnessRow) -> "FreshnessRowOut":
        latest = row.sources[0] if row.sources else None
        return cls(member_id=row.member_id, name=row.name, relation=row.relation,
            status=row.freshness.status, days=row.freshness.days, last_date=row.freshness.last_date,
            source=latest.source if latest else None, detail=latest.detail if latest else None,
            next_due=row.freshness.next_due,
            sources=[SourceCoverageOut(source=s.source, covered_to=s.covered_to, detail=s.detail) for s in row.sources],
            last_route=row.last_route, routes=list(row.offer.routes), note=row.offer.note,
            wait_until=row.offer.wait_until, fetched_at=row.fetched_at, reminders_on=row.reminders_on)


class FreshnessResponse(HomeModel):
    as_of: date
    amber_days: int
    red_days: int
    mfc_live: bool
    rows: list[FreshnessRowOut]
