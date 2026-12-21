"""Serve the stored historical scenario library without calculating stand-ins."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scenario, ScenarioSchemeResult, Scheme
from app.services.explore.lists import _utc
from app.services.fund_page.schemas import plain


class ScenarioRow(BaseModel):
    scenario_id: UUID
    name: str
    scenario_type: str
    start_date: date | None
    end_date: date | None
    is_ongoing: bool
    display_rank: int | None
    status: Literal["ok", "estimated", "unavailable"]
    pct: str | None
    is_proxied: bool
    proxy_basis: str | None
    reason: Literal["fund_not_existing", "no_data"] | None


class ScenarioResult(BaseModel):
    scheme_id: UUID
    rows: list[ScenarioRow]
    computed_at: datetime | None


def scenarios_for_fund(db: Session, scheme_id: UUID) -> ScenarioResult:
    if db.get(Scheme, scheme_id) is None:
        raise HTTPException(404, "Scheme not found.")
    library = list(db.scalars(select(Scenario).where(
        Scenario.parent_scenario_id.is_(None), Scenario.scenario_type != "HYPOTHETICAL").order_by(
            Scenario.display_rank.asc().nulls_last(), Scenario.start_date.desc(), Scenario.name, Scenario.id)))
    # Read every stored timestamp for the envelope; only library rows enter the response.
    stored = list(db.scalars(select(ScenarioSchemeResult).where(ScenarioSchemeResult.scheme_id == scheme_id)))
    by_id = {row.scenario_id: row for row in stored}
    first = db.scalar(select(func.min(NavHistory.date)).where(NavHistory.scheme_id == scheme_id))
    rows = []
    for scenario in library:
        value = by_id.get(scenario.id)
        reason = None
        pct = None
        if (first is not None and first > date(2006, 4, 30) and
                scenario.start_date is not None and first > scenario.start_date):
            status, reason = "unavailable", "fund_not_existing"
        elif value is None or value.pct_change is None:
            status, reason = "unavailable", "no_data"
        else:
            status = "estimated" if value.is_proxied else "ok"
            pct = plain(value.pct_change, 2)
        rows.append(ScenarioRow(scenario_id=scenario.id, name=scenario.name,
            scenario_type=scenario.scenario_type, start_date=scenario.start_date, end_date=scenario.end_date,
            is_ongoing=scenario.is_ongoing, display_rank=scenario.display_rank, status=status, pct=pct,
            is_proxied=value.is_proxied if value else False, proxy_basis=value.proxy_basis if value else None,
            reason=reason))
    return ScenarioResult(scheme_id=scheme_id, rows=rows,
                          computed_at=max((_utc(row.computed_at) for row in stored), default=None))
