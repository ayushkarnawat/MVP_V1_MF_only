"""Read published reference scores for the Explore score card."""
from datetime import date, datetime, timezone
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, FundScoreV2, NavHistory, Scheme
from app.schemas.qa_fixes import NotScoredReason, PERMANENT_REASONS
from app.services.analytics.risk_metrics import years_ago
from app.services.analytics.scorer_v2.visibility import score_visible
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.benchmarks import CATEGORY_BENCHMARK
from app.services.explore.peer_rule import peer_flag
from app.services.explore.peer_pool import pool_for
from app.services.explore.score_config import BAR_KEYS, COMPONENT_KEYS, WEIGHTS
from app.services.fund_page.schemas import plain
from app.services.settings import get_setting

NOT_SCORED_TEXT_KEYS = {
    "plan_unknown": "not_scored.plan_unknown",
    "out_of_scope": "not_scored.out_of_scope",
    "small_group": "not_scored.small_group",
    "history_under_3_years": "not_scored.history_under_3_years",
    "no_published_score": "not_scored.no_published_score",
}
_COMPONENT_COLUMNS = ("p_median", "p_hit", "p_capture", "p_ir", "p_sortino", "s_pe", "p_ter")
_RAW_COLUMNS = ("median", "hit", "capture", "ir", "sortino", "relpe", "ter")


class Unavailable(BaseModel):
    status: Literal["unavailable"] = "unavailable"
    reason: Literal["score_off"] = "score_off"


class ScoreBar(BaseModel):
    key: str
    score: str | None
    raw: str | None
    weight: str
    neutral: bool


class PreviousScore(BaseModel):
    as_of: date
    score: str | None
    band: str | None


class ScoreCard(BaseModel):
    status: Literal["ready"] = "ready"
    scheme_id: UUID
    basis_scheme_id: UUID
    idcw_growth_twin: bool
    as_of: date
    computed_at: datetime
    state: Literal["ready", "held", "provisional", "data_incomplete", "small_peer_group", "not_scored"]
    reason: str | None = None
    text_key: str | None = None
    not_scored_reason: NotScoredReason | None = None
    show_disclaimer: bool = True
    score: str | None = None
    band: str | None = None
    score_as_of: date | None = None
    methodology_version: str | None = None
    category: str | None = None
    plan: str | None = None
    rank: int | None = None
    rank_visible: bool
    peer_count: int | None = None
    peer_scores: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)
    incomplete_metrics: list[str] = Field(default_factory=list)
    held_since: date | None = None
    previous: PreviousScore | None = None
    change: str | None = None
    bars: list[ScoreBar]
    display_only: dict[str, str | None] = Field(default_factory=dict)


def _basis(db: Session, scheme: Scheme) -> Scheme:
    if scheme.option_kind in {"idcw_payout", "idcw_reinvest", "bonus"} and scheme.family_key is not None:
        twin = db.scalars(select(Scheme).where(
            Scheme.family_key == scheme.family_key, Scheme.plan_type == scheme.plan_type,
            Scheme.option_kind == "growth", Scheme.is_active.is_(True),
        ).order_by(Scheme.id).limit(1)).first()
        if twin is not None:
            return twin
    return scheme


def _not_scored_reason(db: Session, scheme: Scheme, today: date) -> str:
    if scheme.plan_type is None:
        return "plan_unknown"
    category = canonical_category(scheme.sebi_category)
    if not scheme.is_active or category not in CATEGORY_BENCHMARK:
        return "out_of_scope"
    count = db.scalar(select(func.count()).select_from(ExploreFundMetrics).where(
        ExploreFundMetrics.category_key == category, ExploreFundMetrics.plan_type == scheme.plan_type.value,
        ExploreFundMetrics.is_live.is_(True), ExploreFundMetrics.eligibility == "ok",
    ))
    if peer_flag(count, db=db, on=today) == "not_ranked":
        return "small_group"
    first = db.scalar(select(func.min(NavHistory.date)).where(NavHistory.scheme_id == scheme.id))
    if first is None or first > years_ago(today, 3):
        return "history_under_3_years"
    return "no_published_score"


def not_scored_group(category: str | None, reason: str | None) -> NotScoredReason | None:
    if reason == "plan_unknown":
        return "plan_unknown"
    if reason == "small_group":
        return "small_group"
    if reason == "history_under_3_years":
        return "history_under_3_years"
    if reason is None:
        return None
    if reason == "out_of_scope":
        category = (category or "").lower()
        groups: tuple[tuple[tuple[str, ...], NotScoredReason], ...] = (
            (("liquid",), "liquid"),
            (("arbitrage",), "arbitrage"),
            (("index", "etf"), "index"),
            (("sectoral", "thematic"), "sectoral_thematic"),
            (("solution oriented",), "solution_oriented"),
            (("fof", "fund of funds"), "fund_of_funds"),
            (("hybrid",), "hybrid"),
            (("debt",), "debt"),
        )
        for words, code in groups:
            if any(word in category for word in words):
                return code
    return "data_missing"


def _bars(row: FundScoreV2 | None, flags: list[str]) -> list[ScoreBar]:
    bars = []
    for key, column, raw_column in zip(COMPONENT_KEYS, _COMPONENT_COLUMNS, _RAW_COLUMNS):
        component = getattr(row, column) if row is not None else None
        raw = getattr(row, raw_column) if row is not None else None
        bars.append(ScoreBar(
            key=BAR_KEYS[key], score=plain(component, 1) if component is not None else None,
            raw=plain(raw, 4) if raw is not None else None, weight=str(WEIGHTS[key]),
            neutral=f"data_incomplete:{key}" in flags,
        ))
    return bars


def score_card(db: Session, scheme_id: UUID, *, now: datetime | None = None) -> ScoreCard | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    today = now.date()
    if not score_visible(db, today):
        return Unavailable()
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        raise HTTPException(404, "Scheme not found.")
    basis = _basis(db, scheme)
    rank_visible = get_setting(db, "explore.rank_visible.fund_page", False, on=today)
    category = canonical_category(basis.sebi_category)
    snapshot_basis = (func.upper(FundScoreV2.plan_type) == (basis.plan_type.value.upper() if basis.plan_type else None),  # writer stores DIRECT/REGULAR
                      FundScoreV2.sebi_category.in_({category, category.rsplit(" - ", 1)[-1]}))
    published = db.scalars(select(FundScoreV2).where(
        FundScoreV2.scheme_id == basis.id, FundScoreV2.status == "PUBLISHED", FundScoreV2.as_of <= today,
        *snapshot_basis,
    ).order_by(FundScoreV2.as_of.desc()).limit(1)).first() if basis.plan_type is not None else None
    common = dict(scheme_id=scheme_id, basis_scheme_id=basis.id, idcw_growth_twin=basis.id != scheme_id,
                  as_of=today, computed_at=now, rank_visible=rank_visible)
    reason = _not_scored_reason(db, basis, today)
    if published is None or reason in {'plan_unknown', 'out_of_scope', 'small_group'}:
        group = not_scored_group(basis.sebi_category, reason)
        return ScoreCard(**common, state="not_scored", reason=reason,
                         not_scored_reason=group, show_disclaimer=group not in PERMANENT_REASONS,
                         text_key=NOT_SCORED_TEXT_KEYS[reason], bars=_bars(None, []))
    held = db.scalars(select(FundScoreV2).where(
        FundScoreV2.scheme_id == basis.id, FundScoreV2.status == "HELD", FundScoreV2.as_of > published.as_of,
        FundScoreV2.as_of <= today,
        or_(FundScoreV2.held_reason.is_(None), FundScoreV2.held_reason != 'owner_kept'),
        *snapshot_basis,
    ).order_by(FundScoreV2.as_of.desc()).limit(1)).first()
    flags = [flag.lower() for flag in (published.flags or [])]
    small = peer_flag(published.peer_count or 0, db=db, on=today) == "small_peer_group"
    if published.tier == "PROVISIONAL" and "provisional" not in flags:
        flags.append("provisional")
    if small and "small_peer_group" not in flags:
        flags.append("small_peer_group")
    incomplete = [flag.partition(":")[2] for flag in flags if flag.startswith("data_incomplete:")]
    state = ("held" if held is not None else "provisional" if published.tier == "PROVISIONAL" else
             "data_incomplete" if incomplete else "small_peer_group" if small else "ready")
    peers = db.scalars(select(FundScoreV2.score).where(
        FundScoreV2.status == "PUBLISHED", FundScoreV2.as_of == published.as_of,
        FundScoreV2.sebi_category == published.sebi_category, FundScoreV2.plan_type == published.plan_type,
        FundScoreV2.methodology_version == published.methodology_version,
        FundScoreV2.tier == "FULL", FundScoreV2.score.is_not(None),
    ).order_by(FundScoreV2.score)).all()
    # a score is only compared with one built by the same methodology (H4-16, 8 Dec)
    previous = db.scalars(select(FundScoreV2).where(
        FundScoreV2.scheme_id == basis.id, FundScoreV2.status == "PUBLISHED", FundScoreV2.as_of < published.as_of,
        FundScoreV2.methodology_version == published.methodology_version,
        *snapshot_basis,
    ).order_by(FundScoreV2.as_of.desc()).limit(1)).first()
    row = db.get(ExploreFundMetrics, basis.id)
    current_candidate = False
    if (row is not None and row.is_live and row.eligibility == "ok"
            and row.option_kind == "growth" and not row.is_index_fund):
        pool = pool_for(db, row)
        current_candidate = (peer_flag(len(pool), db=db, on=today) != "not_ranked"
                             and row.nav_date is not None
                             and row.nav_date == max((p.nav_date for p in pool if p.nav_date is not None), default=None))
    return ScoreCard(
        **common, state=state, score=plain(published.score, 1) if published.score is not None else None,
        band=published.band, score_as_of=published.as_of, methodology_version=published.methodology_version,
        category=published.sebi_category.rsplit(" - ", 1)[-1].removesuffix(" Fund"), plan=published.plan_type.lower(),
        rank=published.rank if rank_visible and published.tier == "FULL" and current_candidate else None,
        peer_count=published.peer_count, peer_scores=[plain(value, 1) for value in peers] if rank_visible else [], flags=flags,
        incomplete_metrics=incomplete, held_since=held.as_of if held is not None else None,
        previous=PreviousScore(as_of=previous.as_of,
            score=plain(previous.score, 1) if previous.score is not None else None,
            band=previous.band) if previous is not None else None,
        change=plain(published.score - previous.score, 1) if previous is not None and
            published.score is not None and previous.score is not None else None,
        bars=_bars(published, flags), display_only=published.display_only or {},
    )
