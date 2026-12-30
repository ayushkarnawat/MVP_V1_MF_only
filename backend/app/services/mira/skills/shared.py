"""What several packs need. Holds no skill of its own."""
import asyncio
from contextlib import asynccontextmanager

from sqlalchemy import select

from app.models.folio import Folio
from app.services.dashboard.holdings import compute_holdings
from app.services.folio_health.missing import missing_folios
from app.services.mira.money_text import day
from app.services.mira.templates import PersonWords
from app.services.mira.templates.portfolio import TEXTS as PORTFOLIO


def line(ctx, texts, key, **slots) -> str:
    """An approved sentence for `missing`, in the person's language."""
    if 'who' in slots:
        slots['who'] = PersonWords(slots['who'], ctx.language)
    return texts[key][ctx.language][0].format(**slots)


def period_words(period, language):
    from app.services.mira.money_text import MONTHS
    words = {
        'en': {'1D': 'the last day', '1W': 'the last week', '1M': 'the last month', '3M': '3 months',
               '6M': '6 months', '1Y': 'the last year', '3Y': '3 years', '5Y': '5 years', 'since_inception': 'since launch'},
        'hi': {'1D': 'पिछला दिन', '1W': 'पिछला सप्ताह', '1M': 'पिछला महीना', '3M': '3 महीने',
               '6M': '6 महीने', '1Y': 'पिछला साल', '3Y': '3 साल', '5Y': '5 साल', 'since_inception': 'शुरुआत से'},
    }
    if period in words[language]:
        return words[language][period]
    year, month = map(int, period.split('-'))
    return f'{MONTHS[language][month - 1]} {year}'


def stored_holdings(ctx, scope):
    """The holdings every page shows, from stored prices. Never asks a website."""
    return asyncio.run(compute_holdings(ctx.db, list(scope.member_ids), allow_stale_today=True, stored_only=True))


async def stored_disclosure(db, member_ids):
    from app.services.analytics.lookthrough import compute_disclosure_scope
    holdings = await compute_holdings(db, list(member_ids), allow_stale_today=True, stored_only=True)
    return await compute_disclosure_scope(db, list(member_ids), holdings=holdings)


@asynccontextmanager
async def stored_analytics(db, member_ids):
    """Supply fresh stored-price inputs to page functions; retain no session memo."""
    from app.services.analytics.lookthrough import build_lookthrough_table
    scope = await stored_disclosure(db, member_ids)
    key = tuple(sorted(member_ids))
    previous = {name: db.info.get(name) for name in ('disclosure_scope', 'lookthrough')}
    db.info['disclosure_scope'] = {key: scope}
    db.info['lookthrough'] = {key: build_lookthrough_table(scope)}
    try:
        yield scope
    finally:
        for name, value in previous.items():
            if value is None:
                db.info.pop(name, None)
            else:
                db.info[name] = value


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
