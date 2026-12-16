"""Owner review of held monthly score snapshots."""
from datetime import date, datetime, timezone
import re
from typing import Literal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.reference import FundScoreV2, Scheme
from app.services.admin.audit import audit
from app.services.admin.settings_admin import _change
from app.services.admin.today import TodayContribution, _utc
from app.services.fund_page.schemas import plain


class HeldRow(BaseModel):
    scheme_id: UUID
    fund_name: str
    plan: Literal["Direct", "Regular"]
    old_score: str | None
    old_band: str | None
    new_score: str | None
    new_band: str | None
    move: str | None
    held_reason: str | None
    why: str
    incomplete_reason: str | None = None


class HeldScores(BaseModel):
    as_of: date | None
    rows: list[HeldRow]


def _why(reason: str | None) -> str:
    if reason is None:
        return "Review needed"
    if reason.startswith("moved ") and reason.endswith(" points"):
        return "Moved more than 15 points"
    return {"data_gap": "Data was missing for this fund", "owner_kept": "Kept by owner"}.get(
        reason, reason.replace("_", " ").capitalize())


def _unresolved():
    return (FundScoreV2.status == "HELD",
            or_(FundScoreV2.held_reason.is_(None), FundScoreV2.held_reason != "owner_kept"))


def _incomplete_reason(row: FundScoreV2) -> str | None:
    conditions = [value.lower() for value in [row.held_reason, *(row.flags or [])] if value]
    for condition in conditions:
        if re.fullmatch(r"pe_missing_month:\d{4}-(0[1-9]|1[0-2])", condition):
            return condition
    if "equity_coverage_below_60" in conditions:
        return "equity_coverage_below_60"
    if "ter_missing" in conditions or "data_incomplete:ter" in conditions:
        return "ter_missing"
    return None


def held_scores(db: Session, on: date) -> HeldScores:
    month = db.scalar(select(func.max(FundScoreV2.as_of)).where(*_unresolved(), FundScoreV2.as_of <= on))
    if month is None:
        return HeldScores(as_of=None, rows=[])
    rows = db.execute(select(FundScoreV2, Scheme.name).join(Scheme, Scheme.id == FundScoreV2.scheme_id)
        .where(*_unresolved(), FundScoreV2.as_of == month)
        .order_by(Scheme.name, FundScoreV2.as_of, FundScoreV2.scheme_id))
    result = []
    for row, name in rows:
        old = db.scalar(select(FundScoreV2).where(
            FundScoreV2.scheme_id == row.scheme_id, FundScoreV2.status == "PUBLISHED",
            FundScoreV2.as_of < row.as_of,
        ).order_by(FundScoreV2.as_of.desc()).limit(1))
        old_score = old.score if old is not None else None
        move = plain(row.score-old_score, 1) if row.score is not None and old_score is not None else None
        if move is not None:
            move = "−" + move[1:] if move.startswith("-") else "+" + move
        result.append(HeldRow(scheme_id=row.scheme_id, fund_name=name, plan=row.plan_type.title(),
            old_score=plain(old_score, 1) if old_score is not None else None, old_band=old.band if old else None,
            new_score=plain(row.score, 1) if row.score is not None else None, new_band=row.band,
            move=move, held_reason=row.held_reason, why=_why(row.held_reason),
            incomplete_reason=_incomplete_reason(row)))
    return HeldScores(as_of=month, rows=result)


def _review(db: Session, as_of: date, scheme_ids: list[UUID] | None, actor: AdminUser, *,
            reason: str, publish: bool, now: datetime | None = None) -> int:
    with _change(db, actor, "scorer.review", reason) as actor:
        query = select(FundScoreV2).where(*_unresolved(), FundScoreV2.as_of == as_of)
        if scheme_ids is not None:
            query = query.where(FundScoreV2.scheme_id.in_(scheme_ids))
        rows = db.scalars(query.order_by(FundScoreV2.scheme_id).with_for_update()
                          .execution_options(populate_existing=True)).all()
        if publish:
            # A held row without a score (data gap) can only be kept, never published: it would blank the card.
            rows = [row for row in rows if row.score is not None]
        stamp = now if now is not None else datetime.now(timezone.utc)
        ids = [str(row.scheme_id) for row in rows]
        before = {"as_of": as_of.isoformat(), "scheme_ids": ids, "status": "HELD",
                  "held_reasons": [row.held_reason for row in rows]}
        for row in rows:
            if publish:
                row.status = "PUBLISHED"
                row.published_at = stamp
            else:
                row.held_reason = "owner_kept"
        audit(db, actor, "scorer.publish" if publish else "scorer.keep", f"scorer-v2:{as_of.isoformat()}",
              before=before, after={"as_of": as_of.isoformat(), "scheme_ids": ids,
                  "status": "PUBLISHED" if publish else "HELD",
                  "held_reasons": [row.held_reason for row in rows],
                  "published_at": stamp.isoformat() if publish else None}, reason=reason)
    return len(rows)


def publish_held(db: Session, as_of: date, scheme_ids: list[UUID] | None, actor: AdminUser, *,
                 reason: str, now: datetime | None = None) -> int:
    return _review(db, as_of, scheme_ids, actor, reason=reason, publish=True, now=now)


def keep_held(db: Session, as_of: date, scheme_ids: list[UUID] | None, actor: AdminUser, *, reason: str) -> int:
    return _review(db, as_of, scheme_ids, actor, reason=reason, publish=False)


def contribution(db: Session, now: datetime) -> TodayContribution:
    from app.services.admin.cron import IST
    from app.services.admin.today_modules import _line

    count = db.scalar(select(func.count()).select_from(FundScoreV2).where(
        *_unresolved(), FundScoreV2.as_of <= _utc(now).astimezone(IST).date()))
    return TodayContribution(None, [_line("Fund scores", f"{count} scores waiting for your review", "jobs")]
                             if count else [], [])


def register_provider() -> None:
    from app.services.admin import today

    if "scorer_v2" not in today._PROVIDERS:
        today.register_today_provider("scorer_v2", 90, contribution)
