"""Overlap and look-through figures already calculated by the pages."""
import asyncio
from collections import defaultdict
from decimal import Decimal
from uuid import UUID
import re

from app.models.enums import AssetType
from app.models.reference import Scheme, StockMaster
from app.services.analytics.lookthrough import build_lookthrough_table
from app.services.analytics.overlap import compute_overlap as page_overlap
from app.services.fund_page.overlap import build_fund_comparison, build_fund_overlap
from app.services.fund_page.schemas import Unavailable
from app.services.mira.money_text import percent
from app.services.mira.registry import skill
from app.services.mira.skills.fund import fund_scope
from app.services.mira.skills.portfolio import PackIn, examples, figure, pack_scope, packed
from app.services.mira.skills.shared import line, stored_disclosure, stored_analytics
from app.services.mira.templates.overlap import TEXTS
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.news.config import SECTOR_LABELS
from app.services.news.normalise import sector_key


class OverlapIn(PackIn):
    fund_b: UUID | None = None
    sector: str | None = None
    stock: str | None = None


async def get_lookthrough_table(db, member_ids):
    return build_lookthrough_table(await stored_disclosure(db, member_ids))


async def compute_overlap(db, member_ids):
    async with stored_analytics(db, member_ids):
        return await page_overlap(db, member_ids)


def _reason(ctx, scope, key, reason, fund=None, name=None):
    if reason == 'not_found' and not name:
        return packed(ctx, scope, key, missing=(line(ctx, COMMON, 'error.not_found'),))
    return packed(ctx, scope, key, missing=(line(ctx, TEXTS, 'overlap.' + reason,
                  fund=fund or '', name=name or '', who=scope.member_name),))


def _missing(ctx, scope, key, covered=Decimal('0')):
    if not Decimal(covered):
        disclosure = asyncio.run(stored_disclosure(ctx.db, scope.member_ids))
        absent = [disclosure.schemes[sid].name for sid in disclosure.values if sid not in disclosure.selected]
        if absent:
            return packed(ctx, scope, key, missing=tuple(line(ctx, TEXTS, 'overlap.no_file', fund=name) for name in absent))
        return packed(ctx, scope, key, missing=(line(ctx, COMMON, 'error.not_found'),))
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
        return _reason(ctx, scope, 'overlap.two_funds', 'not_found', name='')
    if a.id == b.id:
        return _reason(ctx, scope, 'overlap.two_funds', 'only_one')
    page = asyncio.run(build_fund_comparison(ctx.db, a, b, fund_scope(ctx, scope), ctx.today))
    if isinstance(page, Unavailable):
        disclosure = asyncio.run(stored_disclosure(ctx.db, scope.member_ids))
        available = disclosure.values if page.reason == 'not_held' else disclosure.selected
        absent = next((fund for fund in (a, b) if fund.id not in available), a)
        return _reason(ctx, scope, 'overlap.two_funds', 'not_held' if page.reason == 'not_held' else 'no_file', fund=absent.name)
    return packed(ctx, scope, 'overlap.two_funds',
        (figure(scope, 'overlap_share', Decimal(page.overlap_pct), 'pct'),
         figure(scope, 'fund', a.name, 'text'), figure(scope, 'fund_b', b.name, 'text')),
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
            reason = 'not_found' if page is None else 'not_held' if page.reason == 'not_held' else 'no_file'
            return _reason(ctx, scope, 'overlap.all_funds', reason, fund=scheme.name if scheme else '', name='')
        if not page.top_overlap_funds:
            return _reason(ctx, scope, 'overlap.all_funds', 'only_one')
        return packed(ctx, scope, 'overlap.all_funds',
            (figure(scope, 'overlap_share', Decimal(page.overlap_pct), 'pct'), figure(scope, 'fund', scheme.name, 'text')),
            missing=_coverage(ctx, page.coverage.covered_value_pct) + (line(ctx, TEXTS, 'overlap.note'),),
            dates={'holdings': page.holdings_as_of}, card='explore-compare-overlap')
    page = asyncio.run(compute_overlap(ctx.db, list(scope.member_ids)))
    if page.hide_headlines:
        return _missing(ctx, scope, 'overlap.all_funds', page.coverage.covered_value_pct)
    if not page.pairs_above_low:
        return _reason(ctx, scope, 'overlap.all_funds', 'only_one' if page.total_fund_count < 2 else 'not_found', name='')
    pairs = sorted(page.pairs_above_low, key=lambda pair: -pair.overlap_pct)
    rows = tuple({'name': figure(scope, 'name', pair.fund_a.scheme_name, 'text'),
                  'fund_b': figure(scope, 'fund_b', pair.fund_b.scheme_name, 'text'),
                  'share': figure(scope, 'overlap_share', pair.overlap_pct, 'pct')} for pair in pairs)
    return packed(ctx, scope, 'overlap.all_funds',
        (rows[0]['share'], figure(scope, 'fund', rows[0]['name'].value, 'text'), rows[0]['fund_b']), rows={'pairs': rows},
        missing=_coverage(ctx, page.coverage.covered_value_pct) + (line(ctx, TEXTS, 'overlap.note'),),
        dates={'holdings': page.holdings_as_of} if page.holdings_as_of else {}, card='explore-compare-overlap')


@skill(key='overlap.sector', pack='overlap', version=1, inputs=OverlapIn, consent='mira', card='explore-compare-overlap',
       examples=examples('my sector exposure', 'Mera sector exposure'),
       covers='Groups existing look-through rupees and shares by disclosed sector; individual companies use overlap.stock.')
def sector(ctx, q):
    scope = pack_scope(ctx, q)
    page = asyncio.run(get_lookthrough_table(ctx.db, list(scope.member_ids)))
    totals = defaultdict(lambda: [Decimal('0'), Decimal('0')])
    isins = {row.isin for row in page.rows if row.isin}
    sectors = {row.isin: row.sector for row in ctx.db.query(StockMaster).filter(StockMaster.isin.in_(isins)).all()}
    for row in page.rows:
        sector_name = sectors.get(row.isin) or row.sector_raw or 'Unclassified'
        if row.asset_type in (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL) and (q.sector is None or sector_name.casefold() == q.sector.casefold() or sector_key(sector_name) == q.sector):
            if q.sector in SECTOR_LABELS:        # everyday "IT" covers every official name of that sector
                sector_name = SECTOR_LABELS[q.sector]
            totals[sector_name][0] += row.exposure_value
            totals[sector_name][1] += row.exposure_pct
    if page.hide_headlines:
        return _missing(ctx, scope, 'overlap.sector', page.coverage.covered_value_pct)
    if not totals:
        if q.sector and not totals:
            return _reason(ctx, scope, 'overlap.sector', 'not_found', name=SECTOR_LABELS.get(q.sector, q.sector))
        return _missing(ctx, scope, 'overlap.sector', page.coverage.covered_value_pct)
    rows = tuple({'name': figure(scope, 'name', name, 'text'), 'amount': figure(scope, 'sector_amount', amount),
                  'share': figure(scope, 'sector_share', pct, 'pct')} for name, (amount, pct) in sorted(totals.items(), key=lambda item: -item[1][0]))
    return packed(ctx, scope, 'overlap.sector', (rows[0]['name'], rows[0]['amount'], rows[0]['share']), rows={'sectors': rows},
        missing=_coverage(ctx, page.coverage.covered_value_pct), dates={'holdings': page.holdings_as_of} if page.holdings_as_of else {})


@skill(key='overlap.stock', pack='overlap', version=1, inputs=OverlapIn, consent='mira', card='explore-compare-overlap',
       examples=examples('my company exposure', 'Mera company exposure'),
       covers='Shows existing stock look-through amounts and contributing funds; sector totals use overlap.sector.')
def stock(ctx, q):
    scope = pack_scope(ctx, q)
    page = asyncio.run(get_lookthrough_table(ctx.db, list(scope.member_ids)))
    def company(text):
        return ' '.join(word for word in re.findall(r'\w+', text.casefold()) if word not in ('limited', 'ltd'))
    selected = [row for row in page.rows if row.asset_type in (AssetType.EQUITY_DOMESTIC, AssetType.EQUITY_INTERNATIONAL)
                and (q.stock is None or company(q.stock) in company(row.instrument_name)
                     or q.stock.casefold() == (row.isin or '').casefold())]
    if page.hide_headlines:
        return _missing(ctx, scope, 'overlap.stock', page.coverage.covered_value_pct)
    if not selected:
        if q.stock and not selected:
            return _reason(ctx, scope, 'overlap.stock', 'not_found', name=q.stock)
        return _missing(ctx, scope, 'overlap.stock', page.coverage.covered_value_pct)
    rows = tuple({'name': figure(scope, 'name', row.instrument_name, 'text'),
                  'amount': figure(scope, 'stock_amount', row.exposure_value),
                  'share': figure(scope, 'stock_share', row.exposure_pct, 'pct'),
                  'funds': figure(scope, 'fund_count', Decimal(len(row.contributing_funds)), 'count')} for row in selected)
    return packed(ctx, scope, 'overlap.stock', (rows[0]['name'], rows[0]['amount'], rows[0]['share'], rows[0]['funds']), rows={'stocks': rows},
        missing=_coverage(ctx, page.coverage.covered_value_pct), dates={'holdings': page.holdings_as_of} if page.holdings_as_of else {})
