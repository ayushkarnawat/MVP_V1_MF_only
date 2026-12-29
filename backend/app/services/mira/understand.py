"""Question routing. Only redacted text may cross a classifier boundary."""
import re
from dataclasses import dataclass, replace
from typing import Literal, Protocol

from fastapi import HTTPException
from sqlalchemy import select

from app.models.user import HouseholdMember
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.mira.advice_rules import is_advice
from app.services.mira.errors import MiraError
from app.services.mira.followups import carry_over
from app.services.mira.patterns import KEYS, match_pattern
from app.services.mira.redact import redact
from app.services.mira.resolve import Facts, Slots, find_funds, read_amounts, read_people, read_periods
from app.services.mira.schemas import Ask, Lang, TurnIn
from app.services.mira.templates.common import TEXTS


class Classifier(Protocol):
    def top3(self, text: str) -> list[tuple[str, float]]: ...
    def pick(self, text: str, keys: list[str]) -> str | None: ...


@dataclass(frozen=True)
class Understood:
    route: Literal['advice_rule', 'pattern', 'checker', 'model', 'asked', 'quick', 'button']
    skill_key: str | None
    slots: Slots
    ask: Ask | None = None
    wants_advice: bool = False
    distress: bool = False
    out_of_domain: bool = False
    language: Lang = 'en'
    question: str = ''


def _language(text: str, fallback: Lang) -> Lang:
    if re.search(r'[\u0900-\u097f]', text):
        return 'hi'
    words = set(re.findall(r'\w+', text.casefold()))
    hindi = words & {'mera', 'mere', 'meri', 'kitna', 'kitni', 'hai', 'kya', 'kaise', 'kyun', 'batao',
                     'paisa', 'saal', 'pichhle', 'pichle', 'dikhao', 'karu', 'doon', 'toh', 'ka', 'ki', 'ke'}
    if len(hindi) >= 2:
        return 'hi'
    if words & {'what', 'how', 'why', 'show', 'my', 'which', 'is', 'please', 'should'}:
        return 'en'
    return fallback


def understand(ctx, turn_in: TurnIn, slots: Slots, *, classifier: Classifier | None = None) -> Understood:
    text = redact(turn_in.text)
    language = _language(text, turn_in.language)
    def result(route, key=None, **kwargs):
        return Understood(route, key, replace(slots, skill_key=key or slots.skill_key),
                          language=language, question=text, **kwargs)
    if re.search(r'kill myself|suicid|end my life|जीना नहीं|आत्महत्या|mar jana|jeena nahi', text, re.I):
        return result('advice_rule', distress=True)
    advice = is_advice(text)
    if advice:
        return result('advice_rule', wants_advice=True)
    members = getattr(ctx, 'members', None)
    if members is None:
        members = list(ctx.db.scalars(select(HouseholdMember).where(HouseholdMember.id.in_(ctx.member_ids),
                                                                   HouseholdMember.user_id == ctx.user.id)))
    try:
        people = read_people(text, members, getattr(ctx, 'memories', {}))
        for person in people:
            if hasattr(ctx, 'db'):
                require_member(ctx.db, ctx.user.id, person.member_id)
    except (HTTPException, MiraError):
        raise MiraError('not_found', language) from None
    facts = Facts(tuple(read_amounts(text)), tuple(read_periods(text, ctx.today)), tuple(people))
    fund_chips = [c for c in turn_in.chips or [] if c.kind == 'fund']
    if fund_chips:
        slots = replace(slots, fund_id=fund_chips[0].key)
    person_chips = [c for c in turn_in.chips or [] if c.kind == 'person']
    requested = person_chips[0].key if person_chips else turn_in.page.member_id
    if not requested and slots.member_id:
        requested = str(slots.member_id)
    if requested:
        from uuid import UUID
        try:
            member_id = UUID(requested)
            if member_id not in {m.id for m in members}:
                raise MiraError('not_found', language)
            require_member(ctx.db, ctx.user.id, member_id)
        except (ValueError, HTTPException):
            raise MiraError('not_found', language) from None
        slots = replace(slots, member_id=member_id)
    if turn_in.page.period and slots.period is None:
        slots = carry_over(slots, Facts(periods=tuple(read_periods(turn_in.page.period, ctx.today))))
    for chip in turn_in.chips or []:
        if chip.kind == 'period':
            slots = carry_over(slots, Facts(periods=tuple(read_periods(chip.key, ctx.today))))
    slots = carry_over(slots, facts)
    if not facts.amounts and re.search(r'\d', text) and re.search(r'tax|nikaal|sell|निकाल|टैक्स', text, re.I) and not facts.periods:
        number = re.search(r'\d+(?:\.\d+)?', text)[0]
        return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.amount_unit'][language][0].format(number=number)))
    if len(people) > 1:
        return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.which_person'][language][0]))
    key = match_pattern(text)
    followup_fund = False
    if (slots.skill_key and slots.fund_id and not key and not people and not facts.periods
            and not facts.amounts and hasattr(ctx, 'user') and re.match(r'\s*(?:and|aur)\b', text, re.I)):
        query = re.sub(r'^\s*(?:and|aur)\s+', '', text, flags=re.I).rstrip(' ?')
        fund = find_funds(ctx.db, ctx.user, query)
        if fund.kind != 'one':
            return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.which_fund'][language][0]))
        slots = carry_over(slots, Facts(fund=fund))
        followup_fund = True
    if turn_in.page.scheme_id and not slots.fund_id:
        slots = replace(slots, fund_id=turn_in.page.scheme_id)
    if key and key.startswith('fund.') and not slots.fund_id and hasattr(ctx, 'user'):
        query = re.search(r'\b(?:for|about|of)\s+(.+?)[?.]*$', text, re.I)
        fund = find_funds(ctx.db, ctx.user, query[1] if query else text)
        if fund.kind != 'one':
            return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.which_fund'][language][0]))
        slots = carry_over(slots, Facts(fund=fund))
    if key:
        return result('pattern', key)
    if (people or facts.periods or followup_fund) and slots.skill_key:
        return result('pattern', slots.skill_key)
    if re.search(r'weather|football|recipe|मौसम|खाना बनाने', text, re.I):
        return result('advice_rule', out_of_domain=True)
    if classifier is not None:
        if getattr(ctx, 'db', None) is not None:
            ctx.db.close()
        try:
            choices = [(k, p) for k, p in classifier.top3(text)[:3] if k in KEYS and 0 <= p <= 1]
            choices.sort(key=lambda row: -row[1])
            if choices and choices[0][1] >= .9 and (len(choices) == 1 or choices[0][1] - choices[1][1] >= .2):
                return result('checker', choices[0][0])
            keys = [k for k, _ in choices]
            picked = classifier.pick(text, keys)
            if picked in keys:
                return result('model', picked)
            if picked is not None:
                record_degraded('mira', 'classifier_invalid', 'understand', 'Classifier returned an unsupported choice')
        except Exception:
            record_degraded('mira', 'classifier_failed', 'understand', 'Classifier unavailable')
    return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.which'][language][0]))
