"""Household fund rows read from the shared published score card."""
from app.services.settings import get_setting
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.services.analytics.scorer_v2.visibility import score_visible
from app.services.dashboard.member_details import require_member
from app.services.explore.held import _held_members
from app.services.explore.score_card import Unavailable, score_card
from app.services.fund_page.schemas import plain


@dataclass(frozen=True)
class ScopeRef:
    user_id: UUID
    member_id: UUID | None = None


class FundScoreRowV2(BaseModel):
    scheme_id: UUID
    fund_name: str
    member: str
    state: Literal["ready", "held", "provisional", "data_incomplete", "small_peer_group", "not_scored"]
    band: str | None
    score: str | None
    rank: int | None
    not_ranked_reason: Literal["provisional", "small_group", "data_gap"] | None = None
    peer_count: int | None
    change: str | None
    flags: list[str]
    text_key: str | None
    idcw_growth_twin: bool


class FundScoreCounts(BaseModel):
    scored: int
    total: int
    not_scored: int


class FundScoresPayload(BaseModel):
    status: Literal["ready"] = "ready"
    counts: FundScoreCounts
    rows: list[FundScoreRowV2]


def held_fund_scores(db: Session, user_scope: ScopeRef, on: date) -> FundScoresPayload | Unavailable:
    if user_scope.member_id is not None:
        require_member(db, user_scope.user_id, user_scope.member_id)
    if not score_visible(db, on):
        return Unavailable()
    # This shared positive-unit loader also powers Explore's held markers and
    # is checked against compute_holdings, including reversals and empty folios.
    members = _held_members(user_scope.user_id).subquery()
    query = select(Scheme, members.c.name).join(members, members.c.scheme_id == Scheme.id)
    if user_scope.member_id is not None:
        query = query.where(members.c.member_id == user_scope.member_id)
    held: dict[UUID, tuple[Scheme, list[str]]] = {}
    for scheme, name in db.execute(query.order_by(members.c.name, members.c.member_id)):
        held.setdefault(scheme.id, (scheme, []))[1].append(name)
    rows = []
    ranks_on = bool(get_setting(db, "explore.rank_visible.fund_page", False, on=on))
    now = datetime.combine(on, time.min, tzinfo=timezone.utc)
    for scheme, names in held.values():
        card = score_card(db, scheme.id, now=now)
        if isinstance(card, Unavailable):
            return card
        change = None
        if card.change is not None:
            value = Decimal(plain(Decimal(card.change), 1))
            change = format(value, "+.1f")
        not_ranked_reason = None
        # Only a fund that has a score can be "not ranked yet"; the owner's rank switch is read once, outside the loop.
        if card.rank is None and ranks_on and (card.score is not None or card.reason == "small_group"):
            not_ranked_reason = ("small_group" if card.reason == "small_group" else
                                 "provisional" if "provisional" in card.flags or card.state == "provisional"
                                 or (card.reason or "").startswith("history_under") else "data_gap")
        rows.append(FundScoreRowV2(
            scheme_id=scheme.id, fund_name=scheme.name, member=", ".join(names), state=card.state,
            band=card.band, score=card.score, rank=card.rank, peer_count=card.peer_count,
            not_ranked_reason=not_ranked_reason,
            change=change, flags=card.flags, text_key=card.text_key, idcw_growth_twin=card.idcw_growth_twin,
        ))
    rows.sort(key=lambda row: (row.score is None, -Decimal(row.score) if row.score is not None else Decimal(0),
                               row.fund_name, row.scheme_id))
    scored = sum(row.score is not None for row in rows)
    return FundScoresPayload(counts=FundScoreCounts(scored=scored, total=len(rows), not_scored=len(rows)-scored), rows=rows)
