"""Fund-at-a-glance facts from existing stored reference data."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import NavHistory, Scheme, SchemeFacts
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.benchmarks import benchmark_for
from app.services.explore.report_card import Resolved, riskometer_word
from app.services.explore.rolling_stats import TenYearShort, Unavailable, vs_benchmark
from app.services.fund_page.benchmark_select import BENCHMARK_LABELS
from app.services.settings import get_setting


class GlanceRank(BaseModel):
    status: Literal["ready"] = "ready"
    rank: int
    peers: int
    basis: Literal["ret_3y"] = "ret_3y"


class GlanceRankUnavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["not_ranked", "history_under_3_years"]


class GlanceBenchmark(BaseModel):
    status: Literal["ready"] = "ready"
    label: str
    fund_pct: str
    benchmark_pct: str
    difference_pts: str


class GlanceBenchmarkUnavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["no_prices", "history_under_3_years", "no_category_benchmark", "benchmark_history_short",
                    "benchmark_stale", "price_data_invalid", "short_history"]


class Glance(BaseModel):
    category_rank: GlanceRank | GlanceRankUnavailable | None
    riskometer: Literal["Low", "Low to Moderate", "Moderate", "Moderately High", "High", "Very High"] | None
    riskometer_as_of: date | None
    min_sip: Decimal | None
    min_lumpsum: Decimal | None
    benchmark: GlanceBenchmark | GlanceBenchmarkUnavailable


def _rank(db: Session, resolved: Resolved | None, now: datetime) -> GlanceRank | GlanceRankUnavailable | None:
    if not get_setting(db, "explore.rank_visible.fund_page", False, on=now.date()):
        return None
    if resolved is None or resolved.subject.via_twin:
        return GlanceRankUnavailable(reason="not_ranked")
    basis = resolved.subject.basis
    if basis.ret_3y is None:
        return GlanceRankUnavailable(reason="history_under_3_years")
    if basis.rank_3y is None:
        return GlanceRankUnavailable(reason="not_ranked")
    return GlanceRank(rank=basis.rank_3y, peers=basis.rank_3y_total)


def _benchmark(db: Session, scheme: Scheme, today: date) -> GlanceBenchmark | GlanceBenchmarkUnavailable:
    first = db.scalar(select(NavHistory.date).where(
        NavHistory.scheme_id == scheme.id, NavHistory.date <= today,
    ).order_by(NavHistory.date).limit(1))
    if first is None:
        return GlanceBenchmarkUnavailable(reason="no_prices")
    choice = benchmark_for(canonical_category(scheme.sebi_category))
    key = choice.index_name if choice else None
    result = vs_benchmark(db, scheme.id, first, today, key, years=3)
    if isinstance(result, Unavailable):
        return GlanceBenchmarkUnavailable(reason="price_data_invalid" if result.reason == "price_data_invalid" else "no_prices")
    if isinstance(result, TenYearShort):
        return GlanceBenchmarkUnavailable(reason="history_under_3_years")
    if result.benchmark_reason is not None:
        return GlanceBenchmarkUnavailable(reason=result.benchmark_reason)
    return GlanceBenchmark(label=BENCHMARK_LABELS.get(key, key), fund_pct=result.fund_pct,
                           benchmark_pct=result.benchmark_pct, difference_pts=result.difference_pts)


def glance_for(db: Session, scheme_id: UUID, resolved: Resolved | None, *, now: datetime) -> Glance:
    with db.no_autoflush:
        scheme = db.get(Scheme, scheme_id)
        assert scheme is not None
        facts = db.get(SchemeFacts, scheme_id)
        if facts is not None and facts.extraction_status != "extracted":
            facts = None
        word = riskometer_word(facts)
        return Glance(category_rank=_rank(db, resolved, now), riskometer=word,
                      riskometer_as_of=facts.as_of if facts and word else None,
                      min_sip=facts.min_sip if facts else None,
                      min_lumpsum=facts.min_lumpsum if facts else None,
                      benchmark=_benchmark(db, scheme, now.date()))
