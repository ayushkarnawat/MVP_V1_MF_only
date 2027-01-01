"""1,000 lives simulator: setup, batch simulation, and single-life drilldown (B6)."""
from datetime import date
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import Relationship, TransactionType
from app.models.folio import Folio
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.dashboard.member_details import require_member
from app.services.dashboard.sip import compute_active_sips
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.goals import MAX_AMOUNT, MAX_MONTHS, cost_by_then, list_goals, months_until, years_until
from app.services.mira.lives.returns import Months, adult_member_ids, monthly_returns
from app.services.mira.lives.save import one_save, run_save
from app.services.mira.lives.shape import make_slider, missing_block, seed_for, short_rupees, text_or_key
from app.services.mira.lives.spend import one_spend, run_spend
from app.services.mira.lives.together import one_together, run_together
from app.services.mira.schemas import Goal, GoalAsk, Lang, LivesAll, LivesGoal, LivesIn, LivesOut, LivesSetup, OneLife
from app.services.mira.status import load_status
from app.services.mira.templates import say
from app.services.lot_rules import paid_amount


def _resolve_member_ids(db: Session, user: User, member_id: str | None, language: Lang) -> list[UUID]:
    if member_id is not None:
        try:
            mid = UUID(str(member_id))
            if require_member(db, user.id, mid).relationship == Relationship.CHILD:
                error = MiraError('not_found', language)
                error.reason = 'guard.child'
                raise error
            return [mid]
        except (ValueError, HTTPException):
            raise MiraError('not_found', language) from None
    return list(db.scalars(
        select(HouseholdMember.id)
        .where(HouseholdMember.user_id == user.id, HouseholdMember.relationship.is_distinct_from(Relationship.CHILD))
        .order_by(HouseholdMember.created_at, HouseholdMember.id)
    ).all())


def _active_sip_monthly(db: Session, adult_ids: list[UUID], today: date) -> Decimal:
    if not adult_ids:
        return Decimal('0')
    sips = compute_active_sips(db, adult_ids, today=today)
    active = [s for s in sips if s.status == 'active']
    rows = db.execute(select(Transaction, Folio.scheme_id, Folio.household_member_id)
        .join(Folio, Folio.id == Transaction.folio_id).where(Folio.household_member_id.in_(adult_ids),
            Transaction.type == TransactionType.PURCHASE_SIP,
            Transaction.date.in_({s.sip_date for s in active}))).all() if active else []
    amounts = {}
    for tx, sid, mid in rows:
        amounts.setdefault((str(sid), str(mid), tx.date, tx.amount), paid_amount(tx))
    return sum((amounts.get((s.scheme_id, s.household_member_id, s.sip_date, Decimal(s.sip_amount)),
        Decimal(s.sip_amount)) * s.series_count for s in active), Decimal('0'))


def _goal_ask(goal: Goal, language: Lang, today: date) -> GoalAsk | None:
    if goal.amount_today is None:
        opts = ['5 लाख', '10 लाख', '25 लाख'] if language == 'hi' else ['5 lakh', '10 lakh', '25 lakh']
        return GoalAsk(text=say('goal.ask.how_much', language), options=opts)
    if goal.target_date is None or date.fromisoformat(goal.target_date) <= today:
        opts = ['2 साल में', '4 साल में', '7 साल में'] if language == 'hi' else ['in 2 years', 'in 4 years', 'in 7 years']
        return GoalAsk(text=say('goal.ask.by_when', language), options=opts)
    return None


def setup_lives(db: Session, user: User, member_id: str | None = None, today: date | None = None) -> LivesSetup:
    today = today or today_ist()
    language = load_status(db, user).language
    member_ids = _resolve_member_ids(db, user, member_id, language)
    adults = adult_member_ids(db, member_ids)
    months = monthly_returns(db, member_ids, today)
    pot = months.pot
    monthly = _active_sip_monthly(db, adults, today)
    goals = list_goals(db, user)

    miss = missing_block(months.months_of_history, language) if months.months_of_history < 36 else None
    note = text_or_key('lives.gold_property_excluded', language) if months.has_gold_or_property else None
    pot_str = str(pot.quantize(Decimal('1')))
    pot_word = short_rupees(pot, language)
    looking_at = text_or_key('lives.looking_at', language)

    lives_goals: list[LivesGoal] = []
    ready_save_count = 0
    for g in goals:
        ask = _goal_ask(g, language, today)
        mode = 'spend' if g.kind == 'retirement' else 'save'
        if mode == 'save' and ask is None:
            ready_save_count += 1
        if mode == 'spend':
            years = 25
            spend_val = Decimal('60000')
            sliders = [
                make_slider('spend_monthly', text_or_key('lives.slider.spend_monthly', language), 20000, 200000, 5000, spend_val, 'inr', language),
                make_slider('years', text_or_key('lives.slider.years_last', language), 10, max(30, years), 1, years, 'years', language),
                make_slider('pot', text_or_key('lives.slider.pot_spend', language), 0, max(int(pot * 2), 1000000), 100000, pot, 'inr', language),
            ]
        else:
            years = max(1, round((date.fromisoformat(g.target_date) - today).days / 365.25)) if g.target_date else 3
            amt_dec = cost_by_then(Decimal(g.amount_today), years_until(date.fromisoformat(g.target_date), today) if g.target_date else years) if g.amount_today else Decimal('1000000')
            min_tgt = max(50000, int(amt_dec * Decimal('0.4')))
            max_tgt = max(int(amt_dec * 2), 1000000)
            sliders = [
                make_slider('monthly', text_or_key('lives.slider.monthly', language), 0, max(50000, int(monthly) * 2), 1000, monthly, 'inr', language),
                make_slider('years', text_or_key('lives.slider.years', language), 1, max(10, years), 1, years, 'years', language),
                make_slider('amount', text_or_key('lives.slider.amount', language), min_tgt, max_tgt, 50000, amt_dec, 'inr', language),
                make_slider('pot', text_or_key('lives.slider.pot', language), 0, max(int(pot * 2), 1000000), 50000, pot, 'inr', language),
            ]

        subtitle = text_or_key('lives.setup.pot_line', language, pot=pot_word) if pot > 0 else text_or_key('lives.setup.no_pot', language)
        title = say('lives.title.spend', language) if mode == 'spend' else say('lives.title.save', language, goal=g.name)
        question = say('lives.setup.question_spend', language) if mode == 'spend' else say('lives.setup.question', language, goal=g.name)
        lives_goals.append(LivesGoal(
            goal_id=g.id,
            label=g.name,
            mode=mode,
            movable=g.movable,
            on=g.on,
            looking_at=looking_at,
            title=title,
            question=question,
            subtitle=subtitle,
            note=note,
            pot=pot_str,
            sliders=sliders,
            ask=ask,
        ))

    all_view: LivesAll | None = None
    if ready_save_count >= 2:
        all_sliders = [
            make_slider('monthly', text_or_key('lives.slider.monthly_all', language), 0, max(100000, int(monthly) * 2), 1000, monthly, 'inr', language),
            make_slider('pot', text_or_key('lives.slider.pot', language), 0, max(int(pot * 2), 1000000), 50000, pot, 'inr', language),
        ]
        all_subtitle = text_or_key('lives.setup.pot_line_all', language, pot=pot_word) if pot > 0 else text_or_key('lives.setup.no_pot', language)
        all_view = LivesAll(
            label=text_or_key('lives.all.label', language),
            movable=True,
            on=True,
            looking_at=looking_at,
            title=text_or_key('lives.all.title', language),
            question=text_or_key('lives.all.question', language),
            subtitle=all_subtitle,
            note=note,
            pot=pot_str,
            sliders=all_sliders,
        )

    if language == 'hi':
        examples = [
            '2029 में माता-पिता को यूरोप ले जाना है, लगभग 8 लाख',
            'बहन की शादी 3 साल में, 15 लाख',
            'बेकरी शुरू करनी है, 12 लाख',
        ]
    else:
        examples = [
            'Take my parents to Europe in 2029, around 8 lakh',
            "My sister's wedding in 3 years, 15 lakh",
            'Start a bakery, 12 lakh',
        ]
    return LivesSetup(goals=lives_goals, all=all_view, examples=examples, missing=miss)


def _check_non_neg_decimal(raw: str | None, language: Lang, *, required: bool = False) -> None:
    if raw is None:
        if required:
            raise MiraError('failed', language)
        return
    try:
        val = Decimal(raw)
    except (InvalidOperation, ValueError, TypeError):
        raise MiraError('failed', language) from None
    if not val.is_finite() or not 0 <= val <= MAX_AMOUNT:
        raise MiraError('failed', language)


def validate_lives_input(body: LivesIn, language: Lang) -> None:
    _check_non_neg_decimal(body.pot, language, required=True)
    _check_non_neg_decimal(body.monthly, language, required=True)
    _check_non_neg_decimal(body.amount, language)
    _check_non_neg_decimal(body.spend_monthly, language)
    if body.target_date is not None:
        try:
            target = date.fromisoformat(body.target_date)
        except ValueError:
            raise MiraError('failed', language) from None
        if months_until(target, today_ist()) > MAX_MONTHS:
            raise MiraError('failed', language)
    if body.years is not None and not (1 <= body.years <= 50):
        raise MiraError('failed', language)
    if body.moves is not None:
        for delta in body.moves.values():
            if isinstance(delta, bool) or not (-50 <= delta <= 50):
                raise MiraError('failed', language)


def run_lives(body: LivesIn, months: Months, seed: int, *, goals: list[Goal] | None = None,
              today: date | None = None, language: Lang = 'en') -> LivesOut:
    validate_lives_input(body, language)
    today = today or today_ist()
    if body.mode == 'spend':
        return run_spend(body, months, seed, today=today, language=language)
    if body.mode == 'all':
        return run_together(body, months, goals or [], seed, today=today, language=language)
    goal = next((g for g in (goals or []) if g.id in body.goal_ids), None)
    goal_label = goal.name if goal else 'your goal'
    goal_target_date = goal.target_date if goal else None
    return run_save(body, months, seed, goal_label=goal_label, goal_target_date=goal_target_date,
                    today=today, language=language)


def one_life(body: LivesIn, months: Months, seed: int, life: int, *, goals: list[Goal] | None = None,
             today: date | None = None, language: Lang = 'en') -> OneLife:
    validate_lives_input(body, language)
    if months.months_of_history < 36:
        raise MiraError('not_found', language)
    today = today or today_ist()
    if body.mode == 'spend':
        return one_spend(body, months, seed, life, today=today, language=language)
    if body.mode == 'all':
        return one_together(body, months, goals or [], seed, life, today=today, language=language)
    goal = next((g for g in (goals or []) if g.id in body.goal_ids), None)
    goal_target_date = goal.target_date if goal else None
    return one_save(body, months, seed, life, goal_target_date=goal_target_date, today=today, language=language)


__all__ = ['Months', 'monthly_returns', 'one_life', 'run_lives', 'seed_for', 'setup_lives']
