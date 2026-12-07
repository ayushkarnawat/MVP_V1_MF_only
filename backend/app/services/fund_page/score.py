from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, Scheme
from app.services.analytics.schemas import FundScoreRow
from app.services.analytics.scorer import compute_fund_score
from app.services.fund_classification import AssetClass, classify_fund
from app.services.dashboard.household_members import list_household_members
from app.services.fund_page.schemas import ExploreScoreResponse, ScoreResponse, Unavailable, plain
from app.services.fund_page.scope import ScopeContext
from app.services.fund_page.sections import stored_section
from app.services.fund_page.summary import _household_holds_scheme
from app.services.settings import get_setting


def _metrics_score(db: Session, scheme: Scheme, today: date) -> ExploreScoreResponse | Unavailable:
    if not get_setting(db, "explore.score_visible", False, on=today):
        return Unavailable(reason="score_off")
    row = db.get(ExploreFundMetrics, scheme.id)
    if row is None or row.score is None:
        return Unavailable(reason="score_off")
    computed_at = row.computed_at
    if computed_at.tzinfo is None:
        computed_at = computed_at.replace(tzinfo=timezone.utc)
    return ExploreScoreResponse(
        scheme_id=str(scheme.id), scheme_name=scheme.name, computed_at=computed_at,
        score=plain(row.score, 6), band=row.band,
        return_percentile=plain(row.return_percentile, 6) if row.return_percentile is not None else None,
        consistency_percentile=plain(row.consistency_percentile, 6) if row.consistency_percentile is not None else None,
        downside_risk_percentile=plain(row.downside_risk_percentile, 6) if row.downside_risk_percentile is not None else None,
        risk_adjusted_percentile=plain(row.risk_adjusted_percentile, 6) if row.risk_adjusted_percentile is not None else None,
        upside_participation_percentile=plain(row.upside_participation_percentile, 6) if row.upside_participation_percentile is not None else None,
        valuation_percentile=plain(row.valuation_percentile, 6) if row.valuation_percentile is not None else None,
        cost_efficiency_percentile=plain(row.cost_efficiency_percentile, 6) if row.cost_efficiency_percentile is not None else None,
        flags=row.flags or [], score_as_of=row.score_as_of, not_scored_reason=row.not_scored_reason,
    )


async def build_score(
    db: Session,
    scheme: Scheme,
    ctx: ScopeContext,
    user_id: uuid.UUID,
    today: date,
    now: datetime,
) -> ScoreResponse | ExploreScoreResponse | Unavailable:
    member_ids = [member.id for member in list_household_members(db, user_id)]
    if not _household_holds_scheme(db, scheme, member_ids):
        return _metrics_score(db, scheme, today)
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
