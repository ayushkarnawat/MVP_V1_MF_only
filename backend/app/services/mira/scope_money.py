"""Sectors and funds of exactly the people an answer is about.

`build_map(..., None, ...)` reads the whole family as the pages do, children included. A suggestion may only
count the people it speaks for, so each of them is read alone and added up here.
"""
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select

from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.user import HouseholdMember

from app.services.mira.money_map import build_map

ZERO = Decimal('0')


@dataclass(frozen=True)
class Holding:
    name: str
    amount: Decimal
    share_pct: Decimal | None      # None: at least one part is not known, so do not compare it with a limit


@dataclass(frozen=True)
class ScopeMoney:
    total: Decimal
    sectors: dict[str, Holding]    # by sector key
    funds: dict[str, Holding]      # by scheme id as text
    unknown_pct: Decimal           # share of the money whose holdings are not published


def scope_money(ctx, scope) -> ScopeMoney:
    members = list(ctx.db.scalars(select(HouseholdMember).where(HouseholdMember.id.in_(scope.member_ids))))
    # Retain the bulk-loaded schemes while page readers use Session.get; the identity map is weak.
    schemes = list(ctx.db.scalars(select(Scheme).join(Folio, Folio.scheme_id == Scheme.id).where(
        Folio.household_member_id.in_(scope.member_ids)).distinct()))
    maps = [build_map(ctx.db, ctx.user, member_id, ctx.today) for member_id in scope.member_ids]
    total = sum((m.total_value for m in maps), ZERO)

    def merged(exposures) -> dict[str, Holding]:
        amounts: dict[str, tuple[str, Decimal, bool]] = {}
        for item in exposures:
            name, amount, known = amounts.get(item.key, (item.name, ZERO, True))
            amounts[item.key] = (name, amount + (item.amount or ZERO), known and item.share_pct is not None)
        return {key: Holding(name, amount, amount / total * 100 if known and total else None)
                for key, (name, amount, known) in amounts.items()}

    unknown = sum((m.excluded_share * sum((e.amount or ZERO for e in m.funds if e.kind == 'fund'), ZERO) for m in maps), ZERO)
    return ScopeMoney(total, merged(e for m in maps for e in m.sectors),
                      merged(e for m in maps for e in m.funds if e.kind == 'fund'),
                      unknown / total if total else ZERO)
