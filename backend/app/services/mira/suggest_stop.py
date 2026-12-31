"""Stop / review suggestions (screen k7): fixed rules s1, never for one day or one headline."""
from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from statistics import median
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.services.analytics.scheme_universe import canonical_category
from app.services.analytics.ter import _latest_ter_for_scheme
from app.services.explore.category_groups import group_for
from app.services.explore.score_card import ScoreCard, score_card
from app.services.fund_classification import classify_fund, legacy_bucket
from app.services.fund_page.returns import inception_returns
from app.services.fund_page.schemas import Unavailable
from app.services.fund_page.sections import scheme_flows
from app.services.home.movers import load_sector_weights
from app.services.mira.errors import MiraError
from app.services.mira.goals import list_goals, months_until
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_map import build_map
from app.services.mira.money_text import percent, rupees
from app.services.mira.schemas import Block, Row, RowsBlock, SentenceBlock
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
from app.services.mira.worth_a_look import category_middle_return, own_limits
from app.services.news.normalise import sector_key
from app.services.settings import flag_enabled
from app.services.tax.rules import NoTaxRule
from app.services.tax.whatif import run_whatif
from app.services.tax.whatif_exit_load import exit_load_for
from app.services.tax.whatif_lots import WhatIfInputError
from app.services.tax.whatif_schemas import SellIn, WhatIfRequest

_ZERO = Decimal('0')
_IST = ZoneInfo('Asia/Kolkata')
_GENTLE_STEPS = (
    'suggest.step.next_sip_elsewhere',
    'suggest.step.pause_sip',
    'suggest.step.switch',
    'suggest.step.withdraw',
)


def _text(key: str, language: str, **slots) -> str:
    if key in sentences():
        return say(key, language, **slots)
    return key


def _is_equity_scheme(db: Session, scheme: Scheme) -> bool:
    metrics = db.get(ExploreFundMetrics, scheme.id)
    cat_raw = metrics.category_raw if metrics and metrics.category_raw else scheme.sebi_category
    bmark = metrics.benchmark_key if metrics else None
    if legacy_bucket(classify_fund(cat_raw, scheme.name)) == 'Equity':
        return True
    return group_for(cat_raw, scheme.name, bmark) in ('equity', 'international')


def _category_middle_ter(db: Session, scheme: Scheme) -> Decimal | None:
    category = canonical_category(scheme.sebi_category)
    plan_str = scheme.plan_type.value if scheme.plan_type else None
    rows = [
        val for val, raw_cat in db.execute(
            select(ExploreFundMetrics.ter, ExploreFundMetrics.category_raw).where(
                ExploreFundMetrics.is_live.is_(True),
                ExploreFundMetrics.option_kind == 'growth',
                ExploreFundMetrics.ter.is_not(None),
                *([ExploreFundMetrics.plan_type == plan_str] if plan_str is not None else []),
            )
        )
        if raw_cat and canonical_category(raw_cat) == category
    ]
    if rows:
        return Decimal(str(median(rows)))
    return None


def _fund_3y_return(db: Session, scheme: Scheme, today: date) -> Decimal | None:
    metrics = db.get(ExploreFundMetrics, scheme.id)
    if metrics is not None and metrics.ret_3y is not None:
        return Decimal(metrics.ret_3y)
    page = inception_returns(db, scheme, today)
    if not isinstance(page, Unavailable):
        val = (page.rows.get('fund') or {}).get('3Y')
        if val is not None:
            return Decimal(val)
    return None


def _tax_and_exit_load(
    db: Session,
    member_amounts: dict[UUID, Decimal],
    scheme_id: UUID,
    today: date,
) -> tuple[Decimal | None, Decimal | None]:
    rule = exit_load_for(db, scheme_id, today)
    exit_known = rule is not None
    total_tax = _ZERO
    total_load = _ZERO
    for mid, amt in member_amounts.items():
        if amt <= _ZERO:
            continue
        try:
            page = run_whatif(
                db,
                WhatIfRequest(
                    member_id=mid,
                    sale_date=today,
                    sells=[SellIn(scheme_id=scheme_id, by='amount', value=amt)],
                ),
            )
        except (NoTaxRule, WhatIfInputError, HTTPException):
            return None, None
        if page.withheld or page.costs is None or page.costs.tax_total is None:
            return None, (total_load if exit_known and page.costs and page.costs.exit_load is not None else None)
        total_tax += Decimal(page.costs.tax_total)
        if page.costs.exit_load is None or not exit_known:
            return total_tax, None
        total_load += Decimal(page.costs.exit_load)
    return total_tax, (total_load if exit_known else None)


def should_stop(ctx: SkillContext, fund: UUID) -> Suggestion:
    """Evaluate whether to suggest stopping/exiting a held fund; requires >= 2 reasons."""
    if not flag_enabled(ctx.db, 'mira_suggestions', account_id=ctx.user.id):
        msg = _text('guard.no_advice', ctx.language)
        return Suggestion(
            kind='stop',
            picks=(),
            chosen=None,
            amount=None,
            rule_version=RULE_VERSION,
            note=None,
            blocks=(SentenceBlock(type='sentence', text=msg, plain=msg),),
        )

    scope = pack_scope(ctx, MemberIn())
    scheme = ctx.db.get(Scheme, fund)
    if scheme is None:
        raise MiraError('not_found', ctx.language)

    holdings = [
        h for h in stored_holdings(ctx, scope)
        if h.scheme_id == str(scheme.id) and not h.nav_unavailable and h.current_value is not None
    ]
    member_amounts: dict[UUID, Decimal] = {}
    holding_value = _ZERO
    for h in holdings:
        val = Decimal(h.current_value)
        if val > _ZERO:
            holding_value += val
            member_amounts[h.household_member_id] = member_amounts.get(h.household_member_id, _ZERO) + val

    if holding_value <= _ZERO:
        raise MiraError('not_found', ctx.language)

    reasons: list[Reason] = []
    risks: list[Reason] = []

    # 1. Behind similar funds over 3 years (only over full years).
    flows = scheme_flows(ctx.db, list(scope.member_ids), scheme.id)
    if flows:
        first_date = min(t.date for t in flows)
        if (ctx.today - first_date).days >= 3 * 365:
            fund_3y = _fund_3y_return(ctx.db, scheme, ctx.today)
            start_3y = date(ctx.today.year - 3, ctx.today.month, min(ctx.today.day, 28))
            cat_3y = category_middle_return(
                ctx.db, scheme, start_3y, ctx.today, years_held=Decimal('3')
            )
            if fund_3y is not None and cat_3y is not None and (cat_3y - fund_3y) >= Decimal('1'):
                reasons.append(Reason(
                    'suggest.reason.behind_3y',
                    {'fund': scheme.name, 'value': percent(fund_3y), 'category_value': percent(cat_3y)},
                ))

    # 2. Costs 0.5 points above category middle.
    latest_ter = _latest_ter_for_scheme(ctx.db, scheme.id)
    metrics = ctx.db.get(ExploreFundMetrics, scheme.id)
    fund_ter = latest_ter[0] if latest_ter else (metrics.ter if metrics else None)
    cat_ter = _category_middle_ter(ctx.db, scheme)
    if fund_ter is not None and cat_ter is not None and (fund_ter - cat_ter) >= Decimal('0.5'):
        reasons.append(Reason(
            'suggest.reason.high_cost',
            {'cost': percent(fund_ter), 'category_cost': percent(cat_ter)},
        ))

    # 3. Own limit crossed or within 2 points.
    limits = own_limits(confirmed_memory_texts(ctx.db, ctx.user))
    if limits:
        money_map = build_map(ctx.db, ctx.user, scope.member_id, ctx.today)
        limit_hit = False
        for limit in limits:
            threshold = limit.pct - Decimal('2')
            if limit.kind == 'fund':
                for f_exp in money_map.funds:
                    if f_exp.kind == 'fund' and f_exp.key == str(scheme.id):
                        if f_exp.share_pct is not None and f_exp.share_pct >= threshold:
                            reasons.append(Reason(
                                'suggest.reason.own_limit',
                                {'name': scheme.name, 'limit': percent(limit.pct), 'share': percent(f_exp.share_pct)},
                            ))
                            limit_hit = True
                            break
            elif limit.kind == 'sector' and not limit_hit:
                weights = load_sector_weights(ctx.db, {scheme.id}, ctx.today).get(scheme.id, {})
                touched_keys = {k for raw in weights if (k := sector_key(raw)) is not None}
                for sec in money_map.sectors:
                    if sec.key in touched_keys and (limit.name is None or sec.key == limit.name):
                        if sec.share_pct is not None and sec.share_pct >= threshold:
                            reasons.append(Reason(
                                'suggest.reason.own_limit',
                                {'name': sec.name, 'limit': percent(limit.pct), 'share': percent(sec.share_pct)},
                            ))
                            limit_hit = True
                            break
            if limit_hit:
                break

    # 4. Goal within 2 years (for equity/share funds).
    if _is_equity_scheme(ctx.db, scheme):
        goals = list_goals(ctx.db, ctx.user, member_id=str(scope.member_id) if scope.member_id else None)
        soon_goals = [
            g for g in goals
            if g.on and g.target_date and months_until(date.fromisoformat(g.target_date), ctx.today) <= 24
        ]
        if soon_goals:
            nearest = min(soon_goals, key=lambda g: g.target_date)
            reasons.append(Reason(
                'suggest.reason.goal_soon',
                {'goal': nearest.name, 'date': nearest.target_date},
            ))

    tax, exit_load = _tax_and_exit_load(ctx.db, member_amounts, scheme.id, ctx.today)
    if tax is None:
        risks.append(Reason('suggest.risk.tax_unknown', {}))
    if exit_load is None:
        risks.append(Reason('suggest.risk.exit_load_unknown', {}))

    blocks: list[Block] = []
    if tax is not None and exit_load is not None:
        price_msg = _text('suggest.price', ctx.language, tax=rupees(tax), load=rupees(exit_load))
        blocks.append(SentenceBlock(type='sentence', text=price_msg, plain=price_msg))
    else:
        for r in risks:
            msg = _text(r.key, ctx.language, **r.slots)
            blocks.append(SentenceBlock(type='sentence', text=msg, plain=msg))

    note_quote = journal_note_for_scheme(ctx.db, ctx.user, scheme.id, ctx.language)
    if note_quote is not None:
        blocks.append(note_quote)

    # Fewer than two reasons -> no suggestion, facts only.
    if len(reasons) < 2:
        facts_msg = _text('guard.facts_follow', ctx.language)
        blocks.insert(0, SentenceBlock(type='sentence', text=facts_msg, plain=facts_msg))
        return Suggestion(
            kind='stop',
            picks=(),
            chosen=None,
            amount=holding_value,
            rule_version=RULE_VERSION,
            note=note_quote,
            blocks=tuple(blocks),
        )

    step_rows = [Row(label=_text(step_key, ctx.language)) for step_key in _GENTLE_STEPS]
    blocks.append(RowsBlock(
        type='rows',
        style='steps',
        plain=', '.join(r.label for r in step_rows),
        rows=step_rows,
    ))

    now_dt = datetime.combine(ctx.today, time.min, _IST)
    score_val: Decimal | None = None
    score_date: date | None = None
    try:
        card = score_card(ctx.db, scheme.id, now=now_dt)
        if isinstance(card, ScoreCard) and card.score is not None:
            score_val = Decimal(card.score)
            score_date = card.score_as_of
    except HTTPException:
        pass

    pick = Pick(
        kind='fund',
        scheme_id=scheme.id,
        name=scheme.name,
        reasons=tuple(reasons),
        risks=tuple(risks),
        tax=tax,
        exit_load=exit_load,
        score=score_val,
        score_as_of=score_date,
    )

    record_suggestion(
        ctx.db,
        ctx.user.id,
        kind='stop',
        scheme_id=scheme.id,
        amount=holding_value,
        reasons=pick.reasons,
        risks=pick.risks,
        rule_version=RULE_VERSION,
        score_as_of=score_date,
    )

    return Suggestion(
        kind='stop',
        picks=(pick,),
        chosen=0,
        amount=holding_value,
        rule_version=RULE_VERSION,
        note=note_quote,
        blocks=tuple(blocks),
    )
