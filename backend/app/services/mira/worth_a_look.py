"""Worth a look (screen k4) and category list sorting (screen k5)."""
from __future__ import annotations

import asyncio
import bisect
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from statistics import median
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.folio import Folio
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.analytics.peer_median import peer_median_levels
from app.services.analytics.scheme_universe import canonical_category
from app.services.dashboard.holdings import FifoState
from app.services.explore.fit import FitResult, portfolio_fit
from app.services.explore.held import held_scheme_ids
from app.services.explore.lists import category_funds
from app.services.fund_classification import AssetClass, classify_fund
from app.services.mira.errors import MiraError
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_text import percent
from app.services.mira.schemas import Do, Open
from app.services.mira.scope_money import scope_money
from app.services.mira.skills.base import Figure, MemberIn, SkillContext
from app.services.mira.skills.overlap import compute_overlap
from app.services.mira.skills.portfolio import pack_scope
from app.services.mira.skills.shared import stored_holdings
from app.services.news.config import SECTOR_KEY_BY_RAW, SECTOR_LABELS
from app.services.news.normalise import sector_key
from app.services.settings import flag_enabled

_ZERO = Decimal('0')
_IST = ZoneInfo('Asia/Kolkata')
_HINDI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_PCT_RE = re.compile(r'(\d+(?:\.\d+)?)\s*(?:%|percent|per\s*cent|प्रतिशत)', re.I)
_MIN_LIMIT_RE = re.compile(
    r'(?:\bat\s+least\b|\bmin(?:imum)?\b|\bkam\s+se\s+kam\b|कम\s+से\s+कम)',
    re.I,
)
_MAX_LIMIT_RE = re.compile(
    r'(?:\bno\b.*\b(?:above|over|more\s+than)\b|\bnot\b.*\b(?:above|over|more\s+than|cross|exceed)\b|'
    r'\bnever\b.*\b(?:above|over|more\s+than|cross|exceed)\b|'
    r'\bno\s+more\s+than\b|\bnot\s+more\s+than\b|\bmax(?:imum)?\b|\bat\s+most\b|\blimit\b|\bcap\b|\bunder\b|\bbelow\b|'
    r'\bse\s+zyada\s+nahi\b|\bzyada\s+nahi\b|\bse\s+upar\s+nahi\b|\bupar\s+nahi\b|'
    r'से\s*ज़्यादा\s*नहीं|से\s*ज्यादा\s*नहीं|ज़्यादा\s*नहीं|ज्यादा\s*नहीं|से\s*ऊपर\s*नहीं|ऊपर\s*नहीं|से\s*अधिक\s*नहीं)',
    re.I,
)
_NON_LIMIT_RE = re.compile(
    r'(?:\bfell\b|\bfall\b|\bdrop(?:ped)?\b|\bcrash(?:ed)?\b|\bdown\b|\bloss\b|\bdeclin(?:e|ed)\b|\bdip\b|\bcorrection\b|'
    r'\breturns?\b|\bxirr\b|\bcagr\b|\bgains?\b|\bprofit\b|\byield\b|'
    r'\bnav\b|\bprices?\b|\bcost\b|\bexpense\b|\bter\b|\bexit\s+load\b|'
    r'\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b|'
    r'\b(?:19|20)\d{2}\b|\b(?:last|next|this)\s+year\b|\btoday\b|\byesterday\b|'
    r'\bgira\b|\bgirawat\b|\bmunafa\b|\bdaam\b|\bkimat\b|\bsaal\b|\bmahin[ae]\b|'
    r'गिरा|गिरावट|नुकसान|रिटर्न|मुनाफ़ा|मुनाफा|फ़ायदा|फायदा|दाम|कीमत|खर्च|ख़र्च|साल|महीने|महीना|तारीख)',
    re.I,
)
_MONEY_SHARE_RE = re.compile(
    r'(?:\bof\s+(?:my\s+|our\s+|the\s+)?(?:money|portfolio|total)\b|\bin\s+(?:one|a|any|single)\b|'
    r'\bmere\s+paise\b|\bportfolio\b|मेरे\s+पैसे|पोर्टफोलियो|मेरा\s+पैसा)',
    re.I,
)
_FUND_WORD_RE = re.compile(r'(?:\bfunds?\b|फंड)', re.I)
_SECTOR_WORD_RE = re.compile(r'(?:\bsectors?\b|सेक्टर)', re.I)
_GENERIC_LIMIT_RE = re.compile(r'(?:\bone\b|\bany\b|\bsingle\b|एक|किसी\s+एक)', re.I)
_SECTOR_QUALIFIER_RE = r'(?:\s+(?:sector|stocks?|shares?|funds?))(?![a-z])'
_CLAUSE_SEP_RE = re.compile(r'\s*(?:,|;|\band\b|और)\s*', re.I)
_FUND_NAME_AFTER_PREP_RE = re.compile(
    r'(?:\bin\b|\binto\b|\bfor\b|\bon\b)\s+([A-Za-z0-9][A-Za-z0-9\s&\'-]*?)\s+(?:\bfunds?\b|फंड)',
    re.I,
)
_FUND_FILLER_RE = re.compile(
    r'(?:\bno\b|\bnot\b|\bnever\b|\bmore\b|\bthan\b|\bmax(?:imum)?\b|\bat\b|\bmost\b|\blimit\b|\bcap\b|'
    r'\bunder\b|\bbelow\b|\babove\b|\bover\b|\bshould\b|\bcross\b|\bexceed\b|'
    r'\bin\b|\binto\b|\bfor\b|\bon\b|\bof\b|\bmy\b|\bour\b|\bthe\b|\ba\b|\ban\b|'
    r'\bse\b|\bzyada\b|\bnahi\b|\bupar\b|\bme\b|\bmein\b|\bek\b|\bkisi\b|'
    r'से|ज़्यादा|ज्यादा|नहीं|ऊपर|में|एक|किसी|फंड|\bfunds?\b)',
    re.I,
)


@dataclass(frozen=True)
class Limit:
    kind: Literal['sector', 'fund']
    name: str | None
    pct: Decimal


@dataclass(frozen=True)
class Look:
    key: str
    slots: dict[str, str]
    rupees: Decimal
    do: Do | None = None


@dataclass(frozen=True)
class SortedFund:
    scheme_id: UUID
    name: str
    value: Decimal | None
    unit: str
    as_of: date | None
    overlap_pct: Decimal | None
    held: bool
    held_by_other_members: tuple[str, ...] = ()


@dataclass(frozen=True)
class SortListResult:
    category: str
    by: str
    as_of: date | None
    total: int
    funds: tuple[SortedFund, ...]
    note_key: str | None
    figures: tuple[Figure, ...]


def limit_names_fund(limit: Limit, fund_name: str) -> bool:
    """True when limit applies to any fund, or every word of limit.name is a whole word of fund_name."""
    if limit.name is None:
        return True
    limit_words = re.findall(r'\w+', limit.name.casefold())
    if not limit_words:
        return False
    fund_words = set(re.findall(r'\w+', fund_name.casefold()))
    return all(word in fund_words for word in limit_words)


def _match_short_term(text: str, term: str) -> bool:
    """Short sector names (e.g. 'IT', 'FMCG', 'Auto') match only in ALL CAPS or with sector/stocks/shares/funds."""
    upper_pat = r'(?<![A-Za-z])' + re.escape(term.upper()) + r'(?![A-Za-z])'
    if re.search(upper_pat, text):
        return True
    qual_pat = r'(?<![a-z])' + re.escape(term.casefold()) + _SECTOR_QUALIFIER_RE
    return re.search(qual_pat, text.casefold()) is not None


def _match_sector(text: str) -> str | None:
    lowered = text.casefold()
    for raw, key in sorted(SECTOR_KEY_BY_RAW.items(), key=lambda item: -len(item[0])):
        if len(raw) <= 4:
            if _match_short_term(text, raw):
                return key
        elif re.search(r'(?<![a-z])' + re.escape(raw) + r'(?![a-z])', lowered):
            return key
    for key, label in sorted(SECTOR_LABELS.items(), key=lambda item: -len(item[1])):
        if len(label) <= 4:
            if _match_short_term(text, label):
                return key
        elif re.search(r'(?<![a-z])' + re.escape(label.casefold()) + r'(?![a-z])', lowered):
            return key
    for token in re.findall(r'[A-Za-z]+', text):
        if len(token) <= 4 and not _match_short_term(text, token):
            continue
        if matched := sector_key(token):
            return matched
    return None


def _split_limit_clauses(norm: str) -> list[str]:
    if len(_PCT_RE.findall(norm)) <= 1:
        return [norm]
    clauses: list[str] = []
    start = 0
    for match in _CLAUSE_SEP_RE.finditer(norm):
        left = norm[start:match.start()].strip()
        right = norm[match.end():].strip()
        if _PCT_RE.search(left) and _PCT_RE.search(right):
            clauses.append(left)
            start = match.end()
    tail = norm[start:].strip()
    if tail:
        clauses.append(tail)
    return clauses or [norm]


def _extract_fund_name(clause: str) -> str | None:
    if _GENERIC_LIMIT_RE.search(clause):
        return None
    prep_match = _FUND_NAME_AFTER_PREP_RE.search(clause)
    if prep_match:
        candidate = _PCT_RE.sub(' ', prep_match.group(1))
        candidate = re.sub(r'\s+', ' ', candidate).strip(' -:,')
        if candidate and not _FUND_FILLER_RE.fullmatch(candidate):
            return candidate
    fund_match = _FUND_WORD_RE.search(clause)
    if not fund_match:
        return None
    before = clause[:fund_match.start()]
    before = _PCT_RE.sub(' ', before)
    before = _FUND_FILLER_RE.sub(' ', before)
    cleaned = re.sub(r'\s+', ' ', before).strip(' -:,')
    return cleaned or None


def own_limits(texts: Iterable[tuple[str, str] | str]) -> list[Limit]:
    """Parse confirmed limit texts into structured Limit rules; unparseable lines are skipped."""
    limits: list[Limit] = []
    for entry in texts:
        if isinstance(entry, tuple):
            kind, raw = entry
            if kind != 'limit':
                continue
        else:
            raw = entry
        norm = raw.translate(_HINDI_DIGITS).strip()
        if not norm:
            continue
        whole_has_max = bool(_MAX_LIMIT_RE.search(norm))
        for clause in _split_limit_clauses(norm):
            if _MIN_LIMIT_RE.search(clause) or _NON_LIMIT_RE.search(clause):
                continue
            if not (_MAX_LIMIT_RE.search(clause) or whole_has_max):
                continue
            pct_match = _PCT_RE.search(clause)
            if pct_match is None:
                continue
            try:
                pct = Decimal(pct_match.group(1))
            except (InvalidOperation, ValueError):
                continue
            if not pct.is_finite() or pct <= _ZERO or pct > Decimal('100'):
                continue

            matched_sector = _match_sector(clause)
            if matched_sector is not None:
                limits.append(Limit(kind='sector', name=matched_sector, pct=pct))
            elif _SECTOR_WORD_RE.search(clause):
                limits.append(Limit(kind='sector', name=None, pct=pct))
            elif _FUND_WORD_RE.search(clause):
                limits.append(Limit(kind='fund', name=_extract_fund_name(clause), pct=pct))
            elif _MONEY_SHARE_RE.search(clause):
                limits.append(Limit(kind='fund', name=None, pct=pct))
    return limits


def _nav_return_ann(rows: list[tuple[date, Decimal]], start: date, end: date) -> Decimal | None:
    if len(rows) < 2:
        return None
    dates = [d for d, _ in rows]
    idx_start = bisect.bisect_right(dates, start) - 1
    idx_end = bisect.bisect_right(dates, end) - 1
    if idx_start < 0 or idx_end <= idx_start:
        return None
    d0, v0 = rows[idx_start]
    d1, v1 = rows[idx_end]
    days = (d1 - d0).days
    if days < 365 or v0 <= _ZERO or v1 <= _ZERO:
        return None
    return ((v1 / v0) ** (Decimal('365') / Decimal(days)) - Decimal('1')) * Decimal('100')


def _latest_navs_on_or_before(
    db: Session,
    scheme_ids: list[UUID],
    on: date,
) -> dict[UUID, tuple[date, Decimal]]:
    if not scheme_ids:
        return {}
    latest_dates = (
        select(
            NavHistory.scheme_id.label('scheme_id'),
            func.max(NavHistory.date).label('max_date'),
        )
        .where(NavHistory.scheme_id.in_(scheme_ids), NavHistory.date <= on)
        .group_by(NavHistory.scheme_id)
        .subquery()
    )
    rows = db.execute(
        select(NavHistory.scheme_id, NavHistory.date, NavHistory.nav)
        .join(
            latest_dates,
            (NavHistory.scheme_id == latest_dates.c.scheme_id)
            & (NavHistory.date == latest_dates.c.max_date),
        )
    ).all()
    return {sid: (d, nav) for sid, d, nav in rows}


def category_middle_return(
    db: Session,
    scheme: Scheme,
    start: date,
    end: date,
    *,
    years_held: Decimal,
) -> Decimal | None:
    """Return the annualised category median return over [start, end] from stored prices."""
    category = canonical_category(scheme.sebi_category)
    classification = classify_fund(scheme.sebi_category, scheme.name)
    if classification.asset_class == AssetClass.DEBT and scheme.plan_type is not None:
        levels, _ = peer_median_levels(db, category, scheme.plan_type, start, end, on=end)
        if len(levels) >= 2:
            days = (levels[-1][0] - levels[0][0]).days
            if days >= 365 and levels[0][1] > _ZERO:
                return ((levels[-1][1] / levels[0][1]) ** (Decimal('365') / Decimal(days)) - Decimal('1')) * Decimal('100')

    plan_str = scheme.plan_type.value if scheme.plan_type else None
    peer_ids = [
        s.id for s in db.scalars(
            select(Scheme).where(Scheme.is_active.is_(True), Scheme.option_kind == 'growth')
        ).all()
        if canonical_category(s.sebi_category) == category
        and (plan_str is None or (s.plan_type and s.plan_type.value == plan_str))
    ]
    if not peer_ids:
        return None

    start_navs = _latest_navs_on_or_before(db, peer_ids, start)
    end_navs = _latest_navs_on_or_before(db, peer_ids, end)
    cutoff_end = end - timedelta(days=10)

    peer_returns: list[Decimal] = []
    for sid in peer_ids:
        start_row = start_navs.get(sid)
        end_row = end_navs.get(sid)
        if start_row is None or end_row is None:
            continue
        d0, v0 = start_row
        d1, v1 = end_row
        if d1 < cutoff_end:
            continue
        days = (d1 - d0).days
        if days < 365 or v0 <= _ZERO or v1 <= _ZERO:
            continue
        peer_returns.append(((v1 / v0) ** (Decimal('365') / Decimal(days)) - Decimal('1')) * Decimal('100'))

    if len(peer_returns) >= 2:
        return Decimal(str(median(peer_returns)))
    return None


def _first_held_purchase_dates(
    db: Session,
    member_ids: tuple[UUID, ...],
    today: date,
) -> dict[UUID, date]:
    folios = db.scalars(
        select(Folio).where(Folio.household_member_id.in_(list(member_ids)))
    ).all()
    if not folios:
        return {}
    folio_ids = [f.id for f in folios]
    txns = db.scalars(
        select(Transaction)
        .where(Transaction.folio_id.in_(folio_ids), Transaction.date <= today)
        .order_by(Transaction.date, Transaction.id)
    ).all()
    by_folio: dict[UUID, list[Transaction]] = {}
    for txn in txns:
        by_folio.setdefault(txn.folio_id, []).append(txn)

    states = FifoState.replay(db, list(folios), by_folio, as_of=today)
    earliest_by_scheme: dict[UUID, date] = {}
    for folio in folios:
        state = states.get(folio.id)
        if state is None:
            continue
        open_dates = [slot[2] for slot in state.lots if slot[0] > _ZERO and slot[2] is not None]
        if not open_dates:
            continue
        oldest = min(open_dates)
        prev = earliest_by_scheme.get(folio.scheme_id)
        if prev is None or oldest < prev:
            earliest_by_scheme[folio.scheme_id] = oldest
    return earliest_by_scheme


def worth_a_look(ctx: SkillContext) -> list[Look]:
    """At most three items standing out this month, ordered by rupees touched."""
    if not flag_enabled(ctx.db, 'mira_suggestions', account_id=ctx.user.id):
        return [Look(key='guard.no_advice', slots={}, rupees=_ZERO, do=None)]

    scope = pack_scope(ctx, MemberIn())
    if not scope.member_ids:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    holdings = stored_holdings(ctx, scope)
    fund_values: dict[UUID, Decimal] = {}
    for row in holdings:
        if row.nav_unavailable or row.current_value is None:
            continue
        val = Decimal(row.current_value)
        if val <= _ZERO:
            continue
        sid = UUID(row.scheme_id)
        fund_values[sid] = fund_values.get(sid, _ZERO) + val

    if not fund_values:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    items: list[Look] = []
    money = scope_money(ctx, scope)
    limits = own_limits(confirmed_memory_texts(ctx.db, ctx.user))

    # 1. Sector or fund within 2 percentage points of an own limit (or over it).
    for limit in limits:
        threshold = limit.pct - Decimal('2')
        if limit.kind == 'sector':
            for s_key, holding in money.sectors.items():
                if limit.name is not None and s_key != limit.name:
                    continue
                if holding.share_pct is not None and holding.share_pct >= threshold:
                    items.append(Look(
                        key='look.own_limit',
                        slots={'sector': holding.name, 'limit': percent(limit.pct), 'share': percent(holding.share_pct)},
                        rupees=holding.amount,
                        do=Open(kind='open', href='/home', card='home-allocation'),
                    ))
        elif limit.kind == 'fund':
            for holding in money.funds.values():
                if not limit_names_fund(limit, holding.name):
                    continue
                if holding.share_pct is not None and holding.share_pct >= threshold:
                    items.append(Look(
                        key='look.own_limit',
                        slots={'sector': holding.name, 'limit': percent(limit.pct), 'share': percent(holding.share_pct)},
                        rupees=holding.amount,
                        do=Open(kind='open', href='/mutual-funds', card='mf-overview-glance'),
                    ))

    # 2. Two funds with overlap >= 50%.
    overlap_page = asyncio.run(compute_overlap(ctx.db, list(scope.member_ids)))
    if not overlap_page.hide_headlines and overlap_page.pairs_above_low:
        for pair in overlap_page.pairs_above_low:
            if pair.overlap_pct >= Decimal('50'):
                touched = fund_values.get(pair.fund_a.scheme_id, _ZERO) + fund_values.get(pair.fund_b.scheme_id, _ZERO)
                items.append(Look(
                    key='look.overlap',
                    slots={
                        'fund': pair.fund_a.scheme_name,
                        'fund_b': pair.fund_b.scheme_name,
                        'share': percent(pair.overlap_pct),
                    },
                    rupees=touched,
                    do=Open(kind='open', href='/explore/compare', card='explore-compare-overlap'),
                ))

    # 3. A fund at least 1 percentage point a year behind similar funds over the time held (>= 1 year).
    start_dates = _first_held_purchase_dates(ctx.db, scope.member_ids, ctx.today)
    for sid, val in fund_values.items():
        scheme = ctx.db.get(Scheme, sid)
        if scheme is None:
            continue
        first_date = start_dates.get(sid)
        if first_date is None:
            continue
        days_held = (ctx.today - first_date).days
        if days_held < 365:
            continue
        nav_rows = list(ctx.db.execute(
            select(NavHistory.date, NavHistory.nav)
            .where(NavHistory.scheme_id == sid, NavHistory.date <= ctx.today)
            .order_by(NavHistory.date)
        ).all())
        fund_ret = _nav_return_ann(nav_rows, first_date, ctx.today)
        if fund_ret is None:
            continue
        cat_ret = category_middle_return(
            ctx.db, scheme, first_date, ctx.today, years_held=Decimal(days_held) / Decimal('365')
        )
        if cat_ret is not None and (cat_ret - fund_ret) >= Decimal('1'):
            items.append(Look(
                key='look.behind',
                slots={'fund': scheme.name, 'value': percent(fund_ret), 'category_value': percent(cat_ret)},
                rupees=val,
                do=Open(kind='open', href=f'/funds/{sid}', card='fund-returns'),
            ))

    if not items:
        return [Look(key='look.none', slots={}, rupees=_ZERO, do=None)]

    items.sort(key=lambda item: (-item.rupees, item.key))
    return items[:3]


def sort_list(
    ctx: SkillContext,
    category: str,
    by: Literal['return_5y', 'cost', 'smaller_falls'],
) -> SortListResult:
    """Explore's own ordered list for a category, available even with suggestions flag off."""
    sort_map: dict[str, tuple[str, str, str, str, str]] = {
        'return_5y': ('ret_5y', 'desc', 'ret_5y', 'pct', 'look.order.return_5y'),
        'cost': ('cost', 'asc', 'ter', 'pct', 'look.order.cost'),
        'smaller_falls': ('volatility', 'asc', 'volatility_3y', 'pct', 'look.order.smaller_falls'),
    }
    if by not in sort_map:
        raise MiraError('not_found', ctx.language)

    scope = pack_scope(ctx, MemberIn())
    page_scope = str(scope.member_id) if scope.member_id else 'family'
    now_dt = datetime.combine(ctx.today, time.min, _IST)
    sort_col, sort_dir, attr_name, unit, note_key = sort_map[by]

    try:
        page = category_funds(
            ctx.db, ctx.user.id, category, plan='direct',
            sort=sort_col, dir=sort_dir, page=1, size=25,
            scope=page_scope, now=now_dt,
        )
    except HTTPException:
        raise MiraError('not_found', ctx.language) from None

    all_member_ids = set(
        ctx.db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == ctx.user.id)).all()
    )
    child_excluded = scope.member_id is None and bool(all_member_ids - set(scope.member_ids))
    read_overlap = bool(scope.member_ids) and not child_excluded and bool(held_scheme_ids(ctx.db, ctx.user.id))

    sorted_funds: list[SortedFund] = []
    figures: list[Figure] = []

    for row in page.rows:
        metric_val = getattr(row, attr_name, None)
        if metric_val is None and attr_name == 'volatility_3y':
            stored = ctx.db.get(ExploreFundMetrics, row.scheme_id)
            metric_val = stored.volatility_3y if stored else None
        overlap_pct: Decimal | None = None
        if read_overlap:
            try:
                fit = portfolio_fit(ctx.db, ctx.user.id, row.scheme_id, page_scope, now=now_dt)
                if isinstance(fit, FitResult):
                    overlap_pct = Decimal(str(fit.overlap_pct))
            except HTTPException:
                overlap_pct = None
        sorted_funds.append(SortedFund(
            scheme_id=row.scheme_id,
            name=row.name,
            value=Decimal(str(metric_val)) if metric_val is not None else None,
            unit=unit,
            as_of=page.as_of,
            overlap_pct=overlap_pct,
            held=row.held,
            held_by_other_members=tuple(row.held_by_other_members),
        ))
        if metric_val is not None:
            figures.append(Figure(attr_name, Decimal(str(metric_val)), unit, scope.member_name, None, page.as_of))

    return SortListResult(
        category=category,
        by=by,
        as_of=page.as_of,
        total=page.total,
        funds=tuple(sorted_funds),
        note_key=note_key,
        figures=tuple(figures),
    )
