# backend/app/api/scenarios.py
import asyncio
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException

from sqlalchemy.orm import Session as DbSession
from app.db.session import get_db
from app.services.auth.session import get_data_user
from app.services.analytics.scenario_flags import hypotheticals_enabled
from app.models.reference import Scenario
from app.models.user import User
from app.services.analytics.scenario_engine import (
    _async_get_scenario_result_for_household,
    get_scenario_summary,
)
from app.services.analytics.schemas import ScenarioResultRow, ScenarioSummaryRow
from app.services.dashboard.household_members import list_household_members
from app.services.dashboard.member_details import require_member

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get("", response_model=list[ScenarioSummaryRow])
async def list_scenarios(
    curated: bool = False,
    user: User = Depends(get_data_user),
    db: DbSession = Depends(get_db),
):
    return await asyncio.to_thread(_list_scenarios, db, curated, None)


def _list_scenarios(db: DbSession, curated: bool, enabled: bool | None) -> list[ScenarioSummaryRow]:
    query = db.query(Scenario).filter(Scenario.parent_scenario_id.is_(None))
    # Release gate: keep hypothetical values hidden until the owner approves
    # the assumptions and the Admin flag is approved.
    if enabled is False:
        query = query.filter(Scenario.scenario_type != "HYPOTHETICAL")
    if curated:
        query = query.filter(Scenario.display_rank.isnot(None)).order_by(Scenario.display_rank)
    else:
        query = query.order_by(Scenario.name)
    scenarios = query.all()
    if enabled is None and any(s.scenario_type == "HYPOTHETICAL" for s in scenarios):
        if not hypotheticals_enabled(db):
            scenarios = [s for s in scenarios if s.scenario_type != "HYPOTHETICAL"]
    parent_ids = {parent_id for (parent_id,) in db.query(Scenario.parent_scenario_id).filter(
        Scenario.parent_scenario_id.in_([s.id for s in scenarios])
    ).distinct().all()}
    return [get_scenario_summary(db, s, has_phases=s.id in parent_ids) for s in scenarios]


@router.get("/{scenario_id}/results", response_model=ScenarioResultRow)
async def get_scenario_results(
    scenario_id: uuid.UUID,
    member_id: uuid.UUID | None = None,
    rate_pp: Decimal | None = None,
    user: User = Depends(get_data_user),
    db: DbSession = Depends(get_db),
):
    if rate_pp is not None and (not rate_pp.is_finite() or rate_pp not in (
        Decimal("0.5"), Decimal("1"), Decimal("2"), Decimal("-1"),
    )):
        raise HTTPException(status_code=422, detail="rate_pp must be one of 0.5, 1, 2, -1.")
    scenario = db.get(Scenario, scenario_id)
    hidden = scenario is not None and scenario.scenario_type == "HYPOTHETICAL" and not hypotheticals_enabled(db)
    if scenario is None or hidden:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    if member_id is None:
        ids = [member.id for member in list_household_members(db, user.id)]
    else:
        require_member(db, user.id, member_id)
        ids = [member_id]
    return await _async_get_scenario_result_for_household(db, scenario, ids, rate_pp=rate_pp)
