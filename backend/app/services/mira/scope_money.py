"""Sectors and funds of exactly the people an answer is about.

`build_map(..., None, ...)` reads the whole family as the pages do, children included. A suggestion may only
count the people it speaks for, so each of them is read alone and added up here.
"""
from dataclasses import dataclass
from decimal import Decimal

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
    maps = [build_map(ctx.db, ctx.user, member_id, ctx.today) for member_id in scope.member_ids]
    total = sum((m.total_value for m in maps), ZERO)

    def merged(exposures) -> dict[str, Holding]:
        amounts: dict[str, tuple[str, Decimal, bool]] = {}
        for item in exposures:
            name, amount, known = amounts.get(item.key, (item.name, ZERO, True))
            amounts[item.key] = (name, amount + (item.amount or ZERO), known and item.share_pct is not None)
        return {key: Holding(name, amount, amount / total * 100 if known and total else None)
                for key, (name, amount, known) in amounts.items()}

    unknown = sum((m.excluded_share * m.total_value for m in maps), ZERO)
    return ScopeMoney(total, merged(e for m in maps for e in m.sectors),
                      merged(e for m in maps for e in m.funds if e.kind == 'fund'),
                      unknown / total if total else ZERO)
