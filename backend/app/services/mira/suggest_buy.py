"""Buy suggestions (screen k7): fixed rules s1, never a model."""
from __future__ import annotations

from collections.abc import Collection
from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability
from app.models.enums import DisclosureBatchStatus
from app.models.reference import (
    DisclosureBatch,
    ExploreFundMetrics,
    FundScoreV2,
    Scheme,
    SchemeHolding,
    SchemeTer,
    StockMaster,
)
from app.services.analytics.risk_metrics import years_ago
from app.services.analytics.scheme_universe import canonical_category
from app.services.analytics.scorer_v2.visibility import score_visible
from app.services.explore.benchmarks import CATEGORY_BENCHMARK
from app.services.explore.fit import FitResult, Unavailable as FitUnavailable, portfolio_fit
from app.services.explore.peer_rule import peer_flag, peer_minimum
from app.services.fund_classification import look_through_mixes
from app.services.fund_page.schemas import plain
from app.services.mira.about_me import about
from app.services.mira.goals import add_months, months_until
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_text import percent, rupees
from app.services.mira.schemas import Block, QuoteBlock, SentenceBlock
from app.services.mira.scope_money import scope_money
from app.services.mira.skills.base import MemberIn, SkillContext
from app.services.mira.skills.portfolio import pack_scope
from app.services.mira.skills.shared import stored_holdings
from app.services.mira.suggest_record import (
    RULE_VERSION,
    Pick,
    Reason,
    Suggestion,
    can_use_portfolio_fit,
    goals_for_scope,
    holds_shares,
    is_fresh_ter_date,
    journal_note_for_scheme,
    record_suggestion,
)
from app.services.mira.templates import say, sentences
from app.services.mira.own_limits import limit_names_fund, own_limits
from app.services.news.normalise import sector_key
from app.services.real_estate.loans import current_balance
from app.services.real_estate.ownership import LoanOwnership, load as load_ownership, selected_loan_share
from app.services.settings import flag_enabled

_ZERO = Decimal('0')
_MAX_EXTRA_CHECKS = 20
_MIN_AUM_LAKH = Decimal('50000')  # ₹500 crore in lakh
_IST = ZoneInfo('Asia/Kolkata')


def _text(key: str, language: str, **slots) -> str:
    if key in sentences():
        return say(key, language, **slots)
    return key


def _latest_ters_for_schemes(db: Session, scheme_ids: Collection[UUID]) -> dict[UUID, tuple[Decimal, date]]:
    if not scheme_ids:
        return {}
    rows = db.execute(
        select(SchemeTer.scheme_id, SchemeTer.ter_value, SchemeTer.reference_period)
        .where(SchemeTer.scheme_id.in_(scheme_ids), SchemeTer.ter_value.is_not(None))
        .order_by(SchemeTer.scheme_id, SchemeTer.reference_period.desc())
    ).all()
    latest: dict[UUID, tuple[Decimal, date]] = {}
    for sid, val, period in rows:
        if sid not in latest:
            latest[sid] = (val, period)
    return latest


def _load_sector_weights_with_dates(
    db: Session,
    scheme_ids: Collection[UUID],
    as_of: date,
) -> dict[UUID, tuple[date, dict[str, Decimal]]]:
    if not scheme_ids:
        return {}
    latest = (
        db.query(
            DisclosureBatch.scheme_id.label('scheme_id'),
            func.max(DisclosureBatch.as_of_date).label('as_of_date'),
        )
        .filter(
            DisclosureBatch.scheme_id.in_(scheme_ids),
            DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
            DisclosureBatch.as_of_date <= as_of,
        )
        .group_by(DisclosureBatch.scheme_id)
        .subquery()
    )
    rows = (
        db.query(DisclosureBatch.scheme_id, DisclosureBatch.as_of_date, SchemeHolding.pct_to_nav, StockMaster.sector)
        .join(latest, and_(
            latest.c.scheme_id == DisclosureBatch.scheme_id,
            latest.c.as_of_date == DisclosureBatch.as_of_date,
        ))
        .join(SchemeHolding, SchemeHolding.batch_id == DisclosureBatch.id)
        .outerjoin(StockMaster, StockMaster.isin == SchemeHolding.isin)
        .filter(DisclosureBatch.status == DisclosureBatchStatus.WRITTEN)
        .all()
    )
    result: dict[UUID, tuple[date, dict[str, Decimal]]] = {}
    for scheme_id, batch_date, weight, sector in rows:
        label = sector.strip() if sector and sector.strip() else 'Other'
        if scheme_id not in result:
            result[scheme_id] = (batch_date, {})
        weights = result[scheme_id][1]
        weights[label] = weights.get(label, _ZERO) + weight
    return result


def _batch_scores(
    db: Session,
    candidates: list[tuple[ExploreFundMetrics, Scheme]],
    today: date,
) -> tuple[dict[UUID, tuple[Decimal, date]], set[UUID]]:
    """Return ({scheme_id: (score, score_as_of)}, held_scheme_ids) with one query for the sizes of the groups and one for the scores."""
    if not candidates:
        return {}, set()
    by_id: dict[UUID, tuple[ExploreFundMetrics, Scheme]] = {}
    for row, scheme in candidates:
        cat = canonical_category(scheme.sebi_category)
        if cat in CATEGORY_BENCHMARK and not row.is_index_fund and scheme.plan_type is not None:
            by_id[row.scheme_id] = (row, scheme)
    if by_id:
        # The fund page hides the score of a fund whose group is too small to compare (score_card.py), so no pick may use it.
        minimum = peer_minimum(db, today)
        size = {(category, plan): count for category, plan, count in db.execute(
            select(ExploreFundMetrics.category_key, ExploreFundMetrics.plan_type, func.count())
            .where(ExploreFundMetrics.is_live.is_(True), ExploreFundMetrics.eligibility == 'ok')
            .group_by(ExploreFundMetrics.category_key, ExploreFundMetrics.plan_type)).all()}
        by_id = {sid: (row, scheme) for sid, (row, scheme) in by_id.items() if peer_flag(
            size.get((canonical_category(scheme.sebi_category), scheme.plan_type.value), 0), minimum=minimum) != 'not_ranked'}
    if not by_id:
        return {}, set()

    score_rows = db.scalars(
        select(FundScoreV2)
        .where(
            FundScoreV2.scheme_id.in_(by_id.keys()),
            FundScoreV2.status.in_(('PUBLISHED', 'HELD')),
            FundScoreV2.as_of <= today,
        )
        .order_by(FundScoreV2.scheme_id, FundScoreV2.as_of.desc())
    ).all()

    published_by_id: dict[UUID, FundScoreV2] = {}
    held_rows_by_id: dict[UUID, list[FundScoreV2]] = {}
    for sr in score_rows:
        _, scheme = by_id[sr.scheme_id]
        cat = canonical_category(scheme.sebi_category)
        plan_upper = scheme.plan_type.value.upper()
        if sr.plan_type.upper() != plan_upper or sr.sebi_category not in {cat, cat.rsplit(' - ', 1)[-1]}:
            continue
        if sr.status == 'PUBLISHED' and sr.scheme_id not in published_by_id:
            published_by_id[sr.scheme_id] = sr
        elif sr.status == 'HELD':
            held_rows_by_id.setdefault(sr.scheme_id, []).append(sr)

    scores: dict[UUID, tuple[Decimal, date]] = {}
    on_hold: set[UUID] = set()
    for sid, pub in published_by_id.items():
        held = any(
            h.as_of > pub.as_of and (h.held_reason is None or h.held_reason != 'owner_kept')
            for h in held_rows_by_id.get(sid, ())
        )
        if held:
            on_hold.add(sid)
        elif pub.score is not None:
            scores[sid] = (Decimal(plain(pub.score, 1)), pub.as_of)
    return scores, on_hold


def _breaks_own_limit(
    row: ExploreFundMetrics,
    amount: Decimal,
    total_value: Decimal,
    held_values: dict[str | UUID, Decimal],
    sector_shares: dict[str, Decimal],
    limits,
    sector_weights: dict[str, Decimal] | None,
    fund_key: str | UUID | None = None,
) -> bool:
    if not limits:
        return False
    new_total = total_value + amount
    for limit in limits:
        if limit.kind == 'fund':
            if not limit_names_fund(limit, row.name):
                continue
            current_val = held_values.get(fund_key or row.scheme_id, _ZERO)
            if new_total > _ZERO and ((current_val + amount) / new_total * Decimal('100')) > limit.pct:
                return True
        elif limit.kind == 'sector' and sector_weights:
            grouped: dict[str, Decimal] = {}
            for raw_sec, weight in sector_weights.items():
                s_key = sector_key(raw_sec)
                if s_key is not None:
                    grouped[s_key] = grouped.get(s_key, _ZERO) + weight
            for s_key, weight in grouped.items():
                if limit.name is not None and s_key != limit.name:
                    continue
                existing_amt = sector_shares.get(s_key, _ZERO)
                added_amt = amount * weight / Decimal('100')
                if new_total > _ZERO and ((existing_amt + added_amt) / new_total * Decimal('100')) > limit.pct:
                    return True
    return False


def _penalty(overlap_pct: Decimal | None) -> Decimal:
    if overlap_pct is None or overlap_pct <= Decimal('30'):
        return _ZERO
    return Decimal(int((overlap_pct - Decimal('30')) // Decimal('10')))


def _loan_picks(db: Session, ctx: SkillContext, member_ids: tuple[UUID, ...], amount: Decimal) -> list[tuple[Pick, UUID]]:
    picks: list[tuple[Pick, UUID]] = []
    assets = db.scalars(
        select(Asset).where(
            Asset.user_id == ctx.user.id,
            Asset.asset_class == 'real_estate',
            Asset.status == 'active',
        )
    ).all()
    for asset in assets:
        ownership = load_ownership(db, asset)
        loans = db.scalars(
            select(AssetLiability).where(
                AssetLiability.asset_id == asset.id,
                AssetLiability.closed_on.is_(None),
            )
        ).all()
        for loan in loans:
            if loan.rate_pct is None or loan.rate_pct <= Decimal('9'):
                continue
            bal, _, _ = current_balance(db, loan, ctx.today)
            if bal is None or bal <= _ZERO:
                continue
            share = selected_loan_share(ownership, LoanOwnership(loan.borrower_share_pct), list(member_ids))
            if share <= _ZERO or amount > bal * share:
                continue
            picks.append((
                Pick(
                    kind='repay_loan',
                    scheme_id=None,
                    name=asset.name,
                    reasons=(Reason('suggest.reason.loan_rate', {'rate': percent(loan.rate_pct)}),),
                    risks=(Reason('suggest.risk.loan_money', {}),),
                    tax=None,
                    exit_load=None,
                    score=None,
                    score_as_of=None,
                ),
                loan.id,
            ))
    return picks


def _fall_risk(row: ExploreFundMetrics) -> Reason:
    """Every fund that is suggested says how far it has fallen before."""
    if row.max_drawdown_3y is None:
        return Reason('suggest.risk.fall_unknown', {})
    return Reason('suggest.risk.fall', {'fall': percent(abs(row.max_drawdown_3y))})


def pick_three_with_counts(
    ctx: SkillContext,
    amount: Decimal,
) -> tuple[Suggestion, dict[str, int]]:
    """Return up to 3 buy/repay picks using fixed rules s1, plus filter drop counts."""
    counts: dict[str, int] = {
        'closed': 0,
        'regular_plan': 0,
        'young': 0,
        'small_aum': 0,
        'goal_date_or_emergency': 0,
        'missing_cost': 0,
        'own_limit': 0,
        'limit_unknown': 0,
        'score_on_hold': 0,
        'no_score': 0,
    }
    if not flag_enabled(ctx.db, 'mira_suggestions', account_id=ctx.user.id):
        msg = _text('guard.no_advice', ctx.language)
        return (
            Suggestion(
                kind='buy',
                picks=(),
                chosen=None,
                amount=amount,
                rule_version=RULE_VERSION,
                note=None,
                blocks=(SentenceBlock(type='sentence', text=msg, plain=msg),),
            ),
            counts,
        )

    scope = pack_scope(ctx, MemberIn())
    info = about(ctx.db, ctx.user)
    goals = goals_for_scope(ctx.db, ctx.user, scope.member_ids)
    nearest_months = min(
        (
            m for g in goals
            if g.on and g.target_date
            for m in (months_until(date.fromisoformat(g.target_date), ctx.today),)
            if 0 <= m
        ),
        default=None,
    )
    no_equity = (nearest_months is not None and nearest_months < 36) or (
        info.emergency_months is not None and info.emergency_months < 3
    )

    holdings = stored_holdings(ctx, scope)
    held_schemes = {s.id: s for s in ctx.db.scalars(select(Scheme).where(
        Scheme.id.in_([UUID(h.scheme_id) for h in holdings])))}
    held_values: dict[str | UUID, Decimal] = {}
    total_value = _ZERO
    for h in holdings:
        if not h.nav_unavailable and h.current_value is not None and Decimal(h.current_value) > _ZERO:
            val = Decimal(h.current_value)
            sid = UUID(h.scheme_id)
            scheme = held_schemes.get(sid)
            key = (scheme.family_key if scheme else None) or sid
            held_values[key] = held_values.get(key, _ZERO) + val
            total_value += val

    limits = own_limits(confirmed_memory_texts(ctx.db, ctx.user))
    has_sector_limit = any(lim.kind == 'sector' for lim in limits)
    sector_amounts: dict[str, Decimal] = {}
    unknown_amount = _ZERO
    if has_sector_limit and total_value > _ZERO:
        sm = scope_money(ctx, scope)
        sector_amounts = {key: h.amount for key, h in sm.sectors.items()}
        unknown_amount = sm.total * sm.unknown_pct / Decimal('100')

    raw_rows = ctx.db.execute(
        select(ExploreFundMetrics, Scheme)
        .join(Scheme, Scheme.id == ExploreFundMetrics.scheme_id)
        .where(ExploreFundMetrics.is_live.is_(True), ExploreFundMetrics.option_kind == 'growth')
    ).all()

    # 1. Drop closed / segregated funds.
    open_rows: list[tuple[ExploreFundMetrics, Scheme]] = []
    for row, scheme in raw_rows:
        cat_l = (row.category_raw or '').lower()
        if (
            not scheme.is_active
            or 'close ended' in cat_l
            or row.eligibility in ('closed', 'matured', 'side_pocket', 'segregated')
        ):
            counts['closed'] += 1
            continue
        open_rows.append((row, scheme))

    # 2. Drop regular plans (never picked, even when no direct one exists).
    direct_rows: list[tuple[ExploreFundMetrics, Scheme]] = []
    for row, scheme in open_rows:
        if row.plan_type != 'direct':
            counts['regular_plan'] += 1
            continue
        direct_rows.append((row, scheme))

    # 3. Drop funds younger than 3 years.
    mature_rows: list[tuple[ExploreFundMetrics, Scheme]] = []
    cutoff_3y = years_ago(ctx.today, 3)
    for row, scheme in direct_rows:
        young = (
            (row.history_days is None or row.history_days < 3 * 365)
            and (row.first_nav_date is None or row.first_nav_date > cutoff_3y)
        )
        if young:
            counts['young'] += 1
            continue
        mature_rows.append((row, scheme))

    # 4. Drop funds under ₹500 crore (50,000 lakh).
    sized_rows: list[tuple[ExploreFundMetrics, Scheme]] = []
    for row, scheme in mature_rows:
        if row.aum is None or row.aum < _MIN_AUM_LAKH:
            counts['small_aum'] += 1
            continue
        sized_rows.append((row, scheme))

    # 5. Goal date (< 3 years) or emergency money (< 3 months): no share/equity funds.
    fit_date_rows: list[tuple[ExploreFundMetrics, Scheme]] = []
    mixes = look_through_mixes(ctx.db, [r.scheme_id for r, _ in sized_rows], on=ctx.today) if (no_equity and sized_rows) else {}
    for row, scheme in sized_rows:
        if no_equity and holds_shares(ctx.db, scheme, row, mix=mixes.get(row.scheme_id), mix_loaded=True):
            counts['goal_date_or_emergency'] += 1
            continue
        fit_date_rows.append((row, scheme))

    # 6. Check month's cost data (in one query).
    latest_ters = _latest_ters_for_schemes(ctx.db, [r.scheme_id for r, _ in fit_date_rows])
    costed_rows: list[tuple[ExploreFundMetrics, Scheme, Decimal]] = []
    for row, scheme in fit_date_rows:
        latest = latest_ters.get(row.scheme_id)
        ter_val = latest[0] if latest else row.ter
        ter_date = latest[1] if latest else row.ter_period
        if ter_val is None or not is_fresh_ter_date(ter_date, ctx.today):
            counts['missing_cost'] += 1
            continue
        costed_rows.append((row, scheme, ter_val))

    if fit_date_rows and not costed_rows:
        msg = _text('suggest.no_cost_data', ctx.language)
        return (
            Suggestion(
                kind='buy',
                picks=(),
                chosen=None,
                amount=amount,
                rule_version=RULE_VERSION,
                note=None,
                blocks=(SentenceBlock(type='sentence', text=msg, plain=msg),),
            ),
            counts,
        )

    # 7. Own limits (sector weights loaded in one query).
    sector_data = (
        _load_sector_weights_with_dates(ctx.db, [r.scheme_id for r, _, _ in costed_rows], ctx.today)
        if has_sector_limit and costed_rows else {}
    )
    cutoff_4m = add_months(ctx.today, -4)
    limit_ok_rows: list[tuple[ExploreFundMetrics, Scheme, Decimal]] = []
    fund_only_limits = [lim for lim in limits if lim.kind == 'fund']
    for row, scheme, ter_val in costed_rows:
        fund_key = scheme.family_key or scheme.id
        if _breaks_own_limit(row, amount, total_value, held_values, sector_amounts, fund_only_limits, None, fund_key):
            counts['own_limit'] += 1
            continue
        sec_weights: dict[str, Decimal] | None = None
        if has_sector_limit:
            entry = sector_data.get(row.scheme_id)
            if entry is None or entry[0] < cutoff_4m or not entry[1]:
                counts['limit_unknown'] += 1
                continue
            sec_weights = entry[1]
            if _breaks_own_limit(row, amount, total_value, held_values, sector_amounts, limits, sec_weights, fund_key):
                counts['own_limit'] += 1
                continue
            if unknown_amount > _ZERO:
                added = {}
                for raw, weight in sec_weights.items():
                    key = sector_key(raw)
                    if key:
                        added[key] = added.get(key, _ZERO) + amount * weight / 100
                unknown_breaks = any(
                    (sector_amounts.get(key, _ZERO) + unknown_amount + added.get(key, _ZERO))
                    / (total_value + amount) * 100 > lim.pct
                    for lim in limits if lim.kind == 'sector'
                    for key in ({lim.name} if lim.name else set(sector_amounts) | set(added) | {None}))
                if unknown_breaks:
                    counts['limit_unknown'] += 1
                    continue
        limit_ok_rows.append((row, scheme, ter_val))

    # 8. Scores in one query, then first ordering, then portfolio_fit for top 10 only, then order again.
    scores_on = score_visible(ctx.db, ctx.today)
    scores_by_id, on_hold_ids = _batch_scores(
        ctx.db, [(row, scheme) for row, scheme, _ in limit_ok_rows] if scores_on else [], ctx.today
    )

    first_scored: list[tuple[Decimal, Decimal, ExploreFundMetrics, Scheme, date]] = []
    first_unscored: list[tuple[Decimal, Decimal, Decimal, ExploreFundMetrics, Scheme]] = []

    for row, scheme, ter_val in limit_ok_rows:
        if row.scheme_id in on_hold_ids:
            counts['score_on_hold'] += 1
            continue
        cat = canonical_category(scheme.sebi_category)
        # With scores switched off no kind of fund has one, so the simple rules hold for all.
        if scores_on and cat in CATEGORY_BENCHMARK and not row.is_index_fund:
            score_info = scores_by_id.get(row.scheme_id)
            if score_info is None:
                counts['no_score'] += 1
                continue
            base_score, score_as_of = score_info
            first_scored.append((base_score, ter_val, row, scheme, score_as_of))
        else:
            vol = row.volatility_3y if row.volatility_3y is not None else Decimal('999')
            aum = row.aum if row.aum is not None else _ZERO
            first_unscored.append((ter_val, -aum, vol, row, scheme))

    first_scored.sort(key=lambda item: (-item[0], item[1], str(item[2].scheme_id)))
    first_unscored.sort(key=lambda item: (item[0], item[1], item[2], str(item[3].scheme_id)))

    top_ids = [item[2].scheme_id for item in first_scored[:10]]
    if len(top_ids) < 10:
        top_ids.extend(item[3].scheme_id for item in first_unscored[: 10 - len(top_ids)])

    now_dt = datetime.combine(ctx.today, time.min, _IST)
    can_fit, page_scope = can_use_portfolio_fit(ctx.db, ctx.user.id, scope.member_ids)
    overlap_by_id: dict[UUID, Decimal] = {}
    def check(ids: list[UUID]) -> bool:
        for sid in ids:
            checked.add(sid)
            try:
                fit = portfolio_fit(ctx.db, ctx.user.id, sid, page_scope, now=now_dt)
            except HTTPException:
                continue
            if isinstance(fit, FitResult):
                overlap_by_id[sid] = Decimal(str(fit.overlap_pct))
            elif isinstance(fit, FitUnavailable) and fit.reason in ('consent_required', 'no_portfolio', 'no_lookthrough'):
                return False
        return True

    checked: set[UUID] = set()
    if can_fit and holdings and top_ids and check(top_ids):
        # A fund that moves up only because the ones above it were marked down has to be checked too.
        for _ in range(_MAX_EXTRA_CHECKS):
            best = sorted(first_scored, key=lambda item: (-(item[0] - _penalty(overlap_by_id.get(item[2].scheme_id))), item[1]))[:3]
            unseen = [item[2].scheme_id for item in best if item[2].scheme_id not in checked]
            if not unseen or not check(unseen[:1]):
                break

    scored_candidates: list[tuple[Decimal, bool, Decimal, ExploreFundMetrics, Pick]] = []
    for base_score, ter_val, row, _scheme, score_as_of in first_scored:
        overlap_pct = overlap_by_id.get(row.scheme_id)
        risks: list[Reason] = [_fall_risk(row)]
        if overlap_pct is not None and overlap_pct > Decimal('30'):
            risks.append(Reason('suggest.risk.overlap', {'share': percent(overlap_pct)}))
        adj_score = base_score - _penalty(overlap_pct)       # only for the order: the person sees the fund's real score
        reasons = [Reason('suggest.reason.score', {'score': str(base_score)})]
        if overlap_pct is not None:
            reasons.append(Reason('suggest.reason.overlap', {'share': percent(overlap_pct)}))
        pick = Pick(
            kind='fund',
            scheme_id=row.scheme_id,
            name=row.name,
            reasons=tuple(reasons),
            risks=tuple(risks),
            tax=None,
            exit_load=None,
            score=base_score,
            score_as_of=score_as_of,
        )
        scored_candidates.append((adj_score, overlap_pct is None, ter_val, row, pick))

    unscored_candidates: list[tuple[Decimal, Decimal, Decimal, ExploreFundMetrics, Pick]] = []
    for ter_val, neg_aum, vol, row, _scheme in first_unscored:
        overlap_pct = overlap_by_id.get(row.scheme_id)
        risks = [_fall_risk(row)]
        if overlap_pct is not None and overlap_pct > Decimal('30'):
            risks.append(Reason('suggest.risk.overlap', {'share': percent(overlap_pct)}))
        aum = -neg_aum
        reasons = [
            Reason('suggest.simple_rules', {}),
            Reason('suggest.reason.cost_size', {'cost': percent(ter_val), 'size': rupees(aum * Decimal('100000'))}),
        ]
        pick = Pick(
            kind='fund',
            scheme_id=row.scheme_id,
            name=row.name,
            reasons=tuple(reasons),
            risks=tuple(risks),
            tax=None,
            exit_load=None,
            score=None,
            score_as_of=None,
        )
        unscored_candidates.append((ter_val, neg_aum, vol, row, pick))

    scored_candidates.sort(key=lambda item: (-item[0], item[1], item[2], str(item[3].scheme_id)))
    unscored_candidates.sort(key=lambda item: (item[0], item[1], item[2], str(item[3].scheme_id)))

    fund_picks: list[tuple[Pick, UUID | None]] = (
        [(item[4], None) for item in scored_candidates] + [(item[4], None) for item in unscored_candidates]
    )
    loan_picks: list[tuple[Pick, UUID | None]] = [(p, lid) for p, lid in _loan_picks(ctx.db, ctx, scope.member_ids, amount)]

    combined_pairs: list[tuple[Pick, UUID | None]] = []
    if loan_picks and fund_picks:
        combined_pairs = fund_picks[:2] + loan_picks[:1]
    elif loan_picks:
        combined_pairs = loan_picks[:3]
    else:
        combined_pairs = fund_picks[:3]

    combined = [p for p, _ in combined_pairs]

    if not combined:
        msg = _text('suggest.none_fit', ctx.language)
        none_pick = Pick(
            kind='none',
            scheme_id=None,
            name='',
            reasons=(Reason('suggest.none_fit', {}),),
            risks=(),
            tax=None,
            exit_load=None,
            score=None,
            score_as_of=None,
        )
        return (
            Suggestion(
                kind='buy',
                picks=(none_pick,),
                chosen=None,
                amount=amount,
                rule_version=RULE_VERSION,
                note=None,
                blocks=(SentenceBlock(type='sentence', text=msg, plain=msg),),
            ),
            counts,
        )

    blocks: list[Block] = []
    has_scored = any(p.score is not None for p in combined)
    has_unscored = any(any(r.key == 'suggest.simple_rules' for r in p.reasons) for p in combined)
    if has_unscored and not has_scored:
        simple_msg = _text('suggest.simple_rules', ctx.language)
        blocks.append(SentenceBlock(type='sentence', text=simple_msg, plain=simple_msg))

    note_quote: QuoteBlock | None = None
    chosen_pick = combined[0]
    if chosen_pick.scheme_id is not None:
        note_quote = journal_note_for_scheme(ctx.db, ctx.user, chosen_pick.scheme_id, ctx.language)
        if note_quote is not None:
            blocks.append(note_quote)

    row_id = None
    for p, loan_id in combined_pairs:
        if p.kind in ('fund', 'repay_loan'):
            db_risks: list[Reason | dict] = list(p.risks)
            if p.kind == 'repay_loan' and loan_id is not None:
                db_risks.append({'key': 'loan', 'slots': {'liability_id': str(loan_id)}})
            saved = record_suggestion(
                ctx.db,
                ctx.user.id,
                kind='buy',
                scheme_id=p.scheme_id,
                amount=amount,
                reasons=p.reasons,
                risks=db_risks,
                rule_version=RULE_VERSION,
                score_as_of=p.score_as_of,
            )
            if p is chosen_pick:
                row_id = saved.id

    return (
        Suggestion(
            kind='buy',
            picks=tuple(combined),
            chosen=0,
            amount=amount,
            rule_version=RULE_VERSION,
            note=note_quote,
            blocks=tuple(blocks),
            row_id=row_id,
        ),
        counts,
    )


def pick_three(ctx: SkillContext, amount: Decimal) -> Suggestion:
    """Return up to 3 buy/repay picks using fixed rules s1."""
    suggestion, _ = pick_three_with_counts(ctx, amount)
    return suggestion
