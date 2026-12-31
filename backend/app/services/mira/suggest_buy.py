"""Buy suggestions (screen k7): fixed rules s1, never a model."""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability
from app.models.reference import ExploreFundMetrics, Scheme
from app.services.analytics.risk_metrics import years_ago
from app.services.analytics.ter import _latest_ter_for_scheme
from app.services.explore.category_groups import group_for
from app.services.explore.fit import FitResult, portfolio_fit
from app.services.explore.score_card import ScoreCard, score_card
from app.services.fund_classification import classify_fund, legacy_bucket
from app.services.home.movers import load_sector_weights
from app.services.mira.about_me import about
from app.services.mira.goals import list_goals, months_until
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_map import build_map
from app.services.mira.money_text import percent, rupees
from app.services.mira.schemas import Block, QuoteBlock, SentenceBlock
from app.services.mira.skills.base import MemberIn, SkillContext
from app.services.mira.skills.portfolio import pack_scope
from app.services.mira.skills.shared import stored_holdings
from app.services.mira.suggest_record import (
    RULE_VERSION,
    Pick,
    Reason,
    Suggestion,
    journal_note_for_scheme,
    record_suggestion,
)
from app.services.mira.templates import say, sentences
from app.services.mira.worth_a_look import own_limits
from app.services.news.normalise import sector_key
from app.services.real_estate.loans import current_balance
from app.services.real_estate.ownership import LoanOwnership, load as load_ownership, selected_loan_share
from app.services.settings import flag_enabled

_ZERO = Decimal('0')
_MIN_AUM_LAKH = Decimal('50000')  # ₹500 crore in lakh
_IST = ZoneInfo('Asia/Kolkata')


def _text(key: str, language: str, **slots) -> str:
    if key in sentences():
        return say(key, language, **slots)
    return key


def _previous_month(today: date) -> tuple[int, int]:
    if today.month == 1:
        return (today.year - 1, 12)
    return (today.year, today.month - 1)


def _fresh_cost(db: Session, row: ExploreFundMetrics, today: date) -> tuple[Decimal | None, date | None, bool]:
    latest = _latest_ter_for_scheme(db, row.scheme_id)
    ter_val = latest[0] if latest else row.ter
    ter_date = latest[1] if latest else row.ter_period
    if ter_val is None or ter_date is None:
        return ter_val, ter_date, False
    valid_months = {(today.year, today.month), _previous_month(today)}
    return ter_val, ter_date, (ter_date.year, ter_date.month) in valid_months


def _is_equity_fund(row: ExploreFundMetrics) -> bool:
    bucket = legacy_bucket(classify_fund(row.category_raw, row.name))
    if bucket == 'Equity':
        return True
    return group_for(row.category_raw, row.name, row.benchmark_key) in ('equity', 'international')


def _breaks_own_limit(
    db: Session,
    row: ExploreFundMetrics,
    amount: Decimal,
    total_value: Decimal,
    held_values: dict[UUID, Decimal],
    sector_shares: dict[str, Decimal],
    limits,
    today: date,
) -> bool:
    if not limits:
        return False
    new_total = total_value + amount
    for limit in limits:
        if limit.kind == 'fund':
            if limit.name is not None and limit.name.casefold() not in row.name.casefold():
                continue
            current_val = held_values.get(row.scheme_id, _ZERO)
            if new_total > _ZERO and ((current_val + amount) / new_total * Decimal('100')) > limit.pct:
                return True
        elif limit.kind == 'sector':
            weights = load_sector_weights(db, {row.scheme_id}, today).get(row.scheme_id, {})
            for raw_sec, weight in weights.items():
                s_key = sector_key(raw_sec)
                if s_key is None:
                    continue
                if limit.name is not None and s_key != limit.name:
                    continue
                existing_amt = sector_shares.get(s_key, _ZERO)
                added_amt = amount * weight / Decimal('100')
                if new_total > _ZERO and ((existing_amt + added_amt) / new_total * Decimal('100')) > limit.pct:
                    return True
    return False


def _loan_picks(db: Session, ctx: SkillContext, member_ids: tuple[UUID, ...]) -> list[Pick]:
    picks: list[Pick] = []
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
            if share <= _ZERO:
                continue
            picks.append(Pick(
                kind='repay_loan',
                scheme_id=None,
                name=asset.name,
                reasons=(Reason('suggest.reason.loan_rate', {'rate': percent(loan.rate_pct)}),),
                risks=(),
                tax=None,
                exit_load=None,
                score=None,
                score_as_of=None,
            ))
    return picks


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
    goals = list_goals(ctx.db, ctx.user, member_id=str(scope.member_id) if scope.member_id else None)
    nearest_months = min(
        (months_until(date.fromisoformat(g.target_date), ctx.today) for g in goals if g.on and g.target_date),
        default=None,
    )
    no_equity = (nearest_months is not None and nearest_months < 36) or (
        info.emergency_months is not None and info.emergency_months < 3
    )

    holdings = stored_holdings(ctx, scope)
    held_values: dict[UUID, Decimal] = {}
    total_value = _ZERO
    for h in holdings:
        if not h.nav_unavailable and h.current_value is not None and Decimal(h.current_value) > _ZERO:
            val = Decimal(h.current_value)
            sid = UUID(h.scheme_id)
            held_values[sid] = held_values.get(sid, _ZERO) + val
            total_value += val

    limits = own_limits(confirmed_memory_texts(ctx.db, ctx.user))
    sector_amounts: dict[str, Decimal] = {}
    if limits and any(lim.kind == 'sector' for lim in limits) and total_value > _ZERO:
        money_map = build_map(ctx.db, ctx.user, scope.member_id, ctx.today)
        for sec in money_map.sectors:
            if sec.amount is not None:
                sector_amounts[sec.key] = sec.amount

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
    for row, scheme in sized_rows:
        if no_equity and _is_equity_fund(row):
            counts['goal_date_or_emergency'] += 1
            continue
        fit_date_rows.append((row, scheme))

    # 6. Check month's cost data.
    costed_rows: list[tuple[ExploreFundMetrics, Scheme, Decimal]] = []
    for row, scheme in fit_date_rows:
        ter_val, _, fresh = _fresh_cost(ctx.db, row, ctx.today)
        if not fresh or ter_val is None:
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

    # 7. Own limits.
    limit_ok_rows: list[tuple[ExploreFundMetrics, Scheme, Decimal]] = []
    for row, scheme, ter_val in costed_rows:
        if _breaks_own_limit(ctx.db, row, amount, total_value, held_values, sector_amounts, limits, ctx.today):
            counts['own_limit'] += 1
            continue
        limit_ok_rows.append((row, scheme, ter_val))

    now_dt = datetime.combine(ctx.today, time.min, _IST)
    page_scope = str(scope.member_id) if scope.member_id else 'family'

    scored_candidates: list[tuple[Decimal, Decimal, ExploreFundMetrics, Pick]] = []
    unscored_candidates: list[tuple[Decimal, Decimal, Decimal, ExploreFundMetrics, Pick]] = []

    for row, scheme, ter_val in limit_ok_rows:
        overlap_pct: Decimal | None = None
        try:
            fit = portfolio_fit(ctx.db, ctx.user.id, row.scheme_id, page_scope, now=now_dt)
            if isinstance(fit, FitResult):
                overlap_pct = Decimal(str(fit.overlap_pct))
        except HTTPException:
            overlap_pct = None

        card = None
        try:
            card = score_card(ctx.db, row.scheme_id, now=now_dt)
        except HTTPException:
            card = None

        risks: list[Reason] = []
        if overlap_pct is not None and overlap_pct > Decimal('30'):
            risks.append(Reason('suggest.risk.overlap', {'share': percent(overlap_pct)}))

        if isinstance(card, ScoreCard) and card.score is not None and card.state in (
            'ready', 'provisional', 'data_incomplete', 'small_peer_group'
        ):
            base_score = Decimal(card.score)
            penalty = int((overlap_pct - Decimal('30')) // Decimal('10')) if overlap_pct is not None and overlap_pct > Decimal('30') else 0
            adj_score = base_score - Decimal(penalty)
            reasons = [Reason('suggest.reason.score', {'score': str(adj_score)})]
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
                score=adj_score,
                score_as_of=card.score_as_of,
            )
            scored_candidates.append((adj_score, ter_val, row, pick))
        else:
            vol = row.volatility_3y if row.volatility_3y is not None else Decimal('999')
            aum = row.aum if row.aum is not None else _ZERO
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
            unscored_candidates.append((ter_val, -aum, vol, row, pick))

    scored_candidates.sort(key=lambda item: (-item[0], item[1], str(item[2].scheme_id)))
    unscored_candidates.sort(key=lambda item: (item[0], item[1], item[2], str(item[3].scheme_id)))

    fund_picks = [item[3] for item in scored_candidates] + [item[4] for item in unscored_candidates]
    loan_picks = _loan_picks(ctx.db, ctx, scope.member_ids)

    combined: list[Pick] = []
    if loan_picks and fund_picks:
        combined = fund_picks[:2] + loan_picks[:1]
    elif loan_picks:
        combined = loan_picks[:3]
    else:
        combined = fund_picks[:3]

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
    if any(r.key == 'suggest.simple_rules' for p in combined for r in p.reasons):
        simple_msg = _text('suggest.simple_rules', ctx.language)
        blocks.append(SentenceBlock(type='sentence', text=simple_msg, plain=simple_msg))

    note_quote: QuoteBlock | None = None
    chosen_pick = combined[0]
    if chosen_pick.scheme_id is not None:
        note_quote = journal_note_for_scheme(ctx.db, ctx.user, chosen_pick.scheme_id, ctx.language)
        if note_quote is not None:
            blocks.append(note_quote)

    for p in combined:
        if p.kind in ('fund', 'repay_loan'):
            record_suggestion(
                ctx.db,
                ctx.user.id,
                kind='buy',
                scheme_id=p.scheme_id,
                amount=amount,
                reasons=p.reasons,
                risks=p.risks,
                rule_version=RULE_VERSION,
                score_as_of=p.score_as_of,
            )

    return (
        Suggestion(
            kind='buy',
            picks=tuple(combined),
            chosen=0,
            amount=amount,
            rule_version=RULE_VERSION,
            note=note_quote,
            blocks=tuple(blocks),
        ),
        counts,
    )


def pick_three(ctx: SkillContext, amount: Decimal) -> Suggestion:
    """Return up to 3 buy/repay picks using fixed rules s1."""
    suggestion, _ = pick_three_with_counts(ctx, amount)
    return suggestion
