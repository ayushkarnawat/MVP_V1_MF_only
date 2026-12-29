"""Overlap and look-through figures already calculated by the pages."""
import asyncio
from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from app.models.enums import AssetType
from app.models.reference import Scheme
from app.services.analytics.lookthrough import get_lookthrough_table
from app.services.analytics.overlap import compute_overlap
from app.services.fund_page.overlap import build_fund_comparison, build_fund_overlap
from app.services.fund_page.schemas import Unavailable
from app.services.mira.money_text import percent
from app.services.mira.registry import skill
from app.services.mira.skills.fund import fund_scope
from app.services.mira.skills.portfolio import PackIn, examples, figure, pack_scope, packed
from app.services.mira.skills.shared import line
from app.services.mira.templates.overlap import TEXTS


class OverlapIn(PackIn):
    fund_b: UUID | None = None
    sector: str | None = None
    stock: str | None = None


def _missing(ctx, scope, key, covered=Decimal('0')):
    return packed(ctx, scope, key, missing=(line(ctx, TEXTS, 'overlap.missing', share=percent(covered)),))


def _coverage(ctx, pct):
    return (line(ctx, TEXTS, 'overlap.missing', share=percent(Decimal(pct))),) if Decimal(pct) < 100 else ()


@skill(key='overlap.two_funds', pack='overlap', version=1, inputs=OverlapIn, consent='mira', card='explore-compare-overlap',
       examples=examples('overlap between two funds', 'Do funds ka overlap'),
       covers='Compares two held funds using the fund page; the largest portfolio pair is overlap.all_funds.')
def two_funds(ctx, q):
    scope = pack_scope(ctx, q)
    a, b = ctx.db.get(Scheme, q.fund) if q.fund else None, ctx.db.get(Scheme, q.fund_b) if q.fund_b else None
    if a is None or b is None:
        return _missing(ctx, scope, 'overlap.two_funds')
    page = asyncio.run(build_fund_comparison(ctx.db, a, b, fund_scope(ctx, scope), ctx.today))
    if isinstance(page, Unavailable):
        return _missing(ctx, scope, 'overlap.two_funds')
    return packed(ctx, scope, 'overlap.two_funds', (figure(scope, 'overlap_share', Decimal(page.overlap_pct), 'pct'),),
        missing=(line(ctx, TEXTS, 'overlap.note'),), card='explore-compare-overlap')


@skill(key='overlap.all_funds', pack='overlap', version=1, inputs=OverlapIn, consent='mira', card='explore-compare-overlap',
       examples=examples('my portfolio overlap', 'Mere sare funds ka overlap'),
       covers='Shows the Analytics overlap pairs, or one fund against the held portfolio; two specified funds use overlap.two_funds.')
def all_funds(ctx, q):
    scope = pack_scope(ctx, q)
    if q.fund:
        scheme = ctx.db.get(Scheme, q.fund)
        page = asyncio.run(build_fund_overlap(ctx.db, scheme, fund_scope(ctx, scope), ctx.today)) if scheme else None
        if page is None or isinstance(page, Unavailable):
            return _missing(ctx, scope, 'overlap.all_funds')
        return packed(ctx, scope, 'overlap.all_funds', (figure(scope, 'overlap_share', Decimal(page.overlap_pct), 'pct'),),
            missing=_coverage(ctx, page.coverage.covered_value_pct) + (line(ctx, TEXTS, 'overlap.note'),),
            dates={'holdings': page.holdings_as_of}, card='explore-compare-overlap')
    page = asyncio.run(compute_overlap(ctx.db, list(scope.member_ids)))
    if page.hide_headlines or not page.matrix:
        return _missing(ctx, scope, 'overlap.all_funds', page.coverage.covered_value_pct)
    pairs = sorted(page.matrix, key=lambda pair: -pair.overlap_pct)
    rows = tuple({'name': figure(scope, 'name', pair.fund_a.scheme_name, 'text'),
                  'fund_b': figure(scope, 'fund_b', pair.fund_b.scheme_name, 'text'),
                  'share': figure(scope, 'overlap_share', pair.overlap_pct, 'pct')} for pair in pairs)
    return packed(ctx, scope, 'overlap.all_funds', (rows[0]['share'],), rows={'pairs': rows},
        missing=_coverage(ctx, page.coverage.covered_value_pct) + (line(ctx, TEXTS, 'overlap.note'),),
        dates={'holdings': page.holdings_as_of} if page.holdings_as_of else {}, card='explore-compare-overlap')


@skill(key='overlap.sector', pack='overlap', version=1, inputs=OverlapIn, consent='mira', card='explore-compare-overlap',
       examples=examples('my sector exposure', 'Mera sector exposure'),
       covers='Groups existing look-through rupees and shares by disclosed sector; individual companies use overlap.stock.')
def sector(ctx, q):
    scope = pack_scope(ctx, q)
    page = asyncio.run(get_lookthrough_table(ctx.db, list(scope.member_ids)))
    totals = defaultdict(lambda: [Decimal('0'), Decimal('0')])
    for row in page.rows:
        if row.asset_type in (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL) and row.sector_raw and (q.sector is None or row.sector_raw.casefold() == q.sector.casefold()):
            totals[row.sector_raw][0] += row.exposure_value
            totals[row.sector_raw][1] += row.exposure_pct
    if page.hide_headlines or not totals:
        return _missing(ctx, scope, 'overlap.sector', page.coverage.covered_value_pct)
    rows = tuple({'name': figure(scope, 'name', name, 'text'), 'amount': figure(scope, 'sector_amount', amount),
                  'share': figure(scope, 'sector_share', pct, 'pct')} for name, (amount, pct) in sorted(totals.items(), key=lambda item: -item[1][0]))
    return packed(ctx, scope, 'overlap.sector', (rows[0]['amount'], rows[0]['share']), rows={'sectors': rows},
        missing=_coverage(ctx, page.coverage.covered_value_pct), dates={'holdings': page.holdings_as_of} if page.holdings_as_of else {})


@skill(key='overlap.stock', pack='overlap', version=1, inputs=OverlapIn, consent='mira', card='explore-compare-overlap',
       examples=examples('my company exposure', 'Mera company exposure'),
       covers='Shows existing stock look-through amounts and contributing funds; sector totals use overlap.sector.')
def stock(ctx, q):
    scope = pack_scope(ctx, q)
    page = asyncio.run(get_lookthrough_table(ctx.db, list(scope.member_ids)))
    selected = [row for row in page.rows if row.asset_type in (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL)
                and (q.stock is None or q.stock.casefold() in (row.instrument_name.casefold(), (row.isin or '').casefold()))]
    if page.hide_headlines or not selected:
        return _missing(ctx, scope, 'overlap.stock', page.coverage.covered_value_pct)
    rows = tuple({'name': figure(scope, 'name', row.instrument_name, 'text'),
                  'amount': figure(scope, 'stock_amount', row.exposure_value),
                  'share': figure(scope, 'stock_share', row.exposure_pct, 'pct'),
                  'funds': figure(scope, 'fund_count', Decimal(len(row.contributing_funds)), 'count')} for row in selected)
    return packed(ctx, scope, 'overlap.stock', (rows[0]['amount'], rows[0]['share']), rows={'stocks': rows},
        missing=_coverage(ctx, page.coverage.covered_value_pct), dates={'holdings': page.holdings_as_of} if page.holdings_as_of else {})
