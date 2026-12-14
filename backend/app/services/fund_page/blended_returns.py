from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import NamedTuple

from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.services.analytics.category_ranking import (
    _aum_weighted_average, _category_returns, _latest_aaum_by_scheme,
)
from app.services.analytics.risk_metrics import (
    build_monthly_series_bulk, compute_downside_deviation, compute_consistency_hit_rate,
    month_end_dates, monthly_returns, rolling_12m_returns, years_ago,
)
from app.services.analytics.scheme_universe import canonical_category, get_category_peers
from app.services.dashboard.household_members import list_household_members
from app.services.fund_classification import AssetClass, classify_fund
from app.services.fund_page.scope import ScopeContext
from app.services.fund_page.sections import stored_section
from app.services.fund_page.summary import _household_holds_scheme


class BlendedReturns(NamedTuple):
    scheme_return: str | None = None
    category_avg_return: str | None = None


async def build_blended_returns(
    db: Session, scheme: Scheme, ctx: ScopeContext, user_id: uuid.UUID,
    today: date, now: datetime,
) -> BlendedReturns:
    member_ids = [member.id for member in list_household_members(db, user_id)]
    if not _household_holds_scheme(db, scheme, member_ids):
        return BlendedReturns()
    if classify_fund(scheme.sebi_category, scheme.name).asset_class in {AssetClass.DEBT, AssetClass.ARBITRAGE}:
        return BlendedReturns()
    stored = stored_section(db, user_id, ctx.scope_key, "score", ctx.member_ids)
    if stored is not None:
        match = next((row for row in stored.payload.get("funds", [])
                      if row.get("scheme_id") == str(scheme.id)), None)
        if match is not None:
            return BlendedReturns(match.get("scheme_return"), match.get("category_avg_return"))
    if not scheme.sebi_category:
        return BlendedReturns()
    peers = await get_category_peers(db, scheme.sebi_category, scheme.plan_type)
    series_id = peers.representative_of.get(scheme.id)
    if series_id is None:
        return BlendedReturns()
    cache_key = ("peers", canonical_category(scheme.sebi_category), scheme.plan_type)
    returns = await _category_returns(db, peers.schemes, today, cache_key=cache_key)
    if series_id not in returns:
        return BlendedReturns()
    # V1 exposed these returns only when monthly history also supported its
    # risk and consistency inputs. Preserve that availability without scoring.
    month_ends = month_end_dates(years_ago(today, 5), today)
    series = build_monthly_series_bulk(db, list(returns), month_ends).get(series_id, [])
    rolling = rolling_12m_returns(series)
    if (compute_downside_deviation(monthly_returns(series)) is None
            or compute_consistency_hit_rate(rolling, rolling) is None):
        return BlendedReturns()
    aaum = _latest_aaum_by_scheme(db, list(returns))
    average = _aum_weighted_average(returns, aaum)
    return BlendedReturns(str(returns[series_id]), str(average) if average is not None else None)
