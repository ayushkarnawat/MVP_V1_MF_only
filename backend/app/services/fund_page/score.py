from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.services.analytics.schemas import FundScoreRow
from app.services.analytics.scorer import compute_fund_score
from app.services.fund_classification import AssetClass, classify_fund
from app.services.dashboard.household_members import list_household_members
from app.services.fund_page.schemas import ScoreResponse, Unavailable
from app.services.fund_page.scope import ScopeContext
from app.services.fund_page.sections import stored_section
from app.services.fund_page.summary import _household_holds_scheme


async def build_score(
    db: Session,
    scheme: Scheme,
    ctx: ScopeContext,
    user_id: uuid.UUID,
    today: date,
    now: datetime,
) -> ScoreResponse | Unavailable:
    member_ids = [member.id for member in list_household_members(db, user_id)]
    if not _household_holds_scheme(db, scheme, member_ids):
        return Unavailable(reason="score_off")
    if classify_fund(scheme.sebi_category, scheme.name).asset_class in {AssetClass.DEBT, AssetClass.ARBITRAGE}:
        return ScoreResponse(
            scheme_id=str(scheme.id), scheme_name=scheme.name,
            category_unavailable=False, insufficient_history=False, thin_category=False,
            risk_adjusted_tier=None, cost_adjustment=None, final_score=None,
            return_percentile=None, risk_percentile=None, consistency_hit_rate=None,
            scheme_return=None, category_avg_return=None, downside_deviation=None,
            category_avg_downside_deviation=None, consistency_hits=None, consistency_total_windows=None,
            source="computed", computed_at=now, not_scored_reason="diversified_equity_only",
        )
    stored = stored_section(db, user_id, ctx.scope_key, "score", ctx.member_ids)
    if stored is not None:
        match = next(
            (
                row for row in stored.payload.get("funds", [])
                if row.get("scheme_id") == str(scheme.id)
            ),
            None,
        )
        if match is not None:
            row = FundScoreRow.model_validate(match)
            computed_at = stored.computed_at
            if computed_at.tzinfo is None:
                computed_at = computed_at.replace(tzinfo=timezone.utc)
            return ScoreResponse(
                **row.model_dump(), source="stored", computed_at=computed_at,
            )
    # Pass the request's date: the scorer's own default is the real UTC date, which moves the
    # 1/3/5-year NAV windows (and any fixture built from them) on every calendar day.
    row = await compute_fund_score(db, scheme, today=today)
    return ScoreResponse(**row.model_dump(), source="computed", computed_at=now)
