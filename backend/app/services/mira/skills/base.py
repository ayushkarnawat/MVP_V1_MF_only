from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.enums import Relationship
from app.models.user import HouseholdMember, User
from app.services.dashboard.member_details import require_member
from app.services.home.context import ScopeContext
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Lang, NextBlock, Strict


# Ids and links: needed by the app, never shown to a person.
TECHNICAL = {'scheme_id', 'member_id', 'folio_id', 'href', 'a', 'b'}


@dataclass(frozen=True)
class Figure:
    key: str
    value: Decimal | date | str
    unit: Literal['inr', 'pct', 'units', 'count', 'date', 'text']
    owner: str
    period: str | None
    as_of: date | None


@dataclass(frozen=True)
class Quote:
    """Words of the person's own note or paper, letter for letter. Shown once, never put into a receipt or a log."""
    kind: Literal['note', 'paper']
    text: str
    small: str
    href: str | None = None


@dataclass(frozen=True)
class SkillResult:
    figures: tuple[Figure, ...]
    rows: Mapping[str, tuple[Mapping[str, Figure], ...]]
    missing: tuple[str, ...]
    formula: str
    data_dates: Mapping[str, date]
    card: str | None
    quotes: tuple[Quote, ...] = field(default=(), kw_only=True)   # by name only, so a skill may add fields of its own
    next: tuple[NextBlock, ...] = field(default=(), kw_only=True)   # buttons under the answer, such as "open the wide sheet"


@dataclass(frozen=True)
class SkillContext:
    db: Session
    user: User
    member_ids: list[UUID]
    member_label: str
    today: date
    language: Lang


class MemberIn(Strict):
    member_id: UUID | None = None


def _child_error(ctx):
    error = MiraError('not_found', ctx.language)
    error.reason = 'guard.child'
    return error


def scope_for(ctx: SkillContext, q: MemberIn) -> ScopeContext:
    """The adults a question is about. A child's money is never part of an answer, whichever pack asks."""
    try:
        for member_id in ctx.member_ids:
            require_member(ctx.db, ctx.user.id, member_id)
        if q.member_id is not None:
            require_member(ctx.db, ctx.user.id, q.member_id)
            if q.member_id not in ctx.member_ids:
                raise MiraError('not_found', ctx.language)
    except HTTPException:
        raise MiraError('not_found', ctx.language) from None
    asked = (q.member_id,) if q.member_id else tuple(ctx.member_ids)
    people = [person for person in (ctx.db.get(HouseholdMember, mid) for mid in asked) if person.relationship != Relationship.CHILD]
    if asked and not people:
        raise _child_error(ctx)
    ids = tuple(dict.fromkeys(person.id for person in people))
    # One person's figures never carry the family's name. A figure's owner is always scope.member_name.
    owner = people[0].name if len(people) == 1 and len(ctx.member_ids) > 1 else ctx.member_label
    return ScopeContext('member' if len(ids) == 1 else 'aggregate', ids[0] if len(ids) == 1 else None, ids, (), owner)
