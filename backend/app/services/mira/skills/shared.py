"""What several packs need. Holds no skill of its own."""
import asyncio

from sqlalchemy import select

from app.models.folio import Folio
from app.services.dashboard.holdings import compute_holdings
from app.services.folio_health.missing import missing_folios
from app.services.mira.money_text import day
from app.services.mira.templates.portfolio import TEXTS as PORTFOLIO


def line(ctx, texts, key, **slots) -> str:
    """An approved sentence for `missing`, in the person's language."""
    return texts[key][ctx.language][0].format(**slots)


def stored_holdings(ctx, scope):
    """The holdings every page shows, from stored prices. Never asks a website."""
    return asyncio.run(compute_holdings(ctx.db, list(scope.member_ids), allow_stale_today=True, stored_only=True))


def missing_lines(ctx, scope, not_counted=()) -> tuple[str, ...]:
    """What the figures leave out: funds without a price, folios absent from newer statements, folios without a start."""
    lines = []
    if not_counted:
        lines.append(line(ctx, PORTFOLIO, 'portfolio.not_counted', items=', '.join(fund.name for fund in not_counted)))
    old = {item.folio_id: item.last_seen_as_of for member_id in scope.member_ids
           for item in missing_folios(ctx.db, member_id)}
    folios = ctx.db.scalars(select(Folio).where(Folio.household_member_id.in_(scope.member_ids))
                            .order_by(Folio.folio_number)).all()
    for folio in folios:
        if folio.id in old:
            seen = old[folio.id]
            lines.append(line(ctx, PORTFOLIO, 'portfolio.missing', folio=folio.folio_number,
                              date=day(seen, ctx.language, year=seen.year != ctx.today.year)))
        if folio.has_coverage_gap:
            lines.append(line(ctx, PORTFOLIO, 'portfolio.early_history', folio=folio.folio_number))
    return tuple(lines)
