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
from app.services.mira.dates import MONTHS
from app.services.mira.followups import carry_over
from app.services.mira.guards import distress, pressure
from app.services.mira.patterns import KEYS, matching_keys, match_pattern
from app.services.mira.redact import redact
from app.services.mira.resolve import _ALSO_WORDS, Facts, Slots, find_funds, read_amounts, read_people, read_periods, unread_amount_number
from app.services.mira.schemas import Ask, Lang, Option, TurnIn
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
    pressure: bool = False
    options: tuple[Option, ...] = ()
    guessed: bool = False            # a fund is named, but no pattern knows the question: the checker may know better
    inputs: dict | None = None       # what a pressed option stands for
    sentence: str | None = None      # the key of an approved line that is the whole answer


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
    return 'hi' if hindi else fallback


_WORD_BEFORE = r"^\s*(?:(?:show|tell me|what is|what's)\s+)?(?:(?:me|the|my|our|mera|meri)\s+)*"


def everyday_form(text: str) -> str:
    """Complete a bare "allocation" or "risk of ..." only when no pattern knows the question as it stands."""
    if matching_keys(text):
        return text
    text = re.sub('(' + _WORD_BEFORE + r')allocation\b', r'\1portfolio allocation', text, flags=re.I)
    return re.sub(r'^\s*(?:the\s+)?risk of\b', 'fund risk of', text, flags=re.I)


def understand(ctx, turn_in: TurnIn, slots: Slots, *, classifier: Classifier | None = None) -> Understood:
    text = redact(turn_in.text)
    language = _language(text, turn_in.language)
    pattern_text = everyday_form(text)
    current_key = match_pattern(pattern_text)
    joining = bool(re.match(r'\s*(?:and|aur|और)(?![\w\u0900-\u097f])', text, re.I))
    if not joining:
        slots = replace(slots, amount=None)
    if current_key:
        slots = replace(slots, skill_key=current_key,
                        amount=slots.amount if joining else None,
                        period=slots.period if joining else None)
    family_chip = any(c.kind == 'person' and c.key == 'family' for c in turn_in.chips or [])
    if family_chip:
        slots = replace(slots, member_id=None)
    def result(route, key=None, **kwargs):
        return Understood(route, key, replace(slots, skill_key=key or slots.skill_key),
                          language=language, question=text, **kwargs)
    if distress(text):
        return result('advice_rule', distress=True)
    if pressure(text):
        return result('advice_rule', pressure=True)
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
    if not current_key and not re.match(r'\s*(?:and|aur|और)\b', text, re.I) and not (
            len(text.split()) <= 4 and (facts.periods or facts.people)):
        slots = replace(slots, period=None, amount=None)
    fund_chips = [c for c in turn_in.chips or [] if c.kind == 'fund']
    if fund_chips:
        slots = replace(slots, fund_id=fund_chips[0].key)
    person_chips = [c for c in turn_in.chips or [] if c.kind == 'person' and c.key != 'family']
    reset = re.search(r'\b(?:my|mine|my own|mera|meri|mere|family|everyone|sabka|parivar)\b|परिवार|मेरा|मेरी|सबका', text, re.I)
    family = re.search(r'\b(?:family|everyone|sabka|parivar)\b|परिवार|सबका', text, re.I)
    if reset and not people and not family_chip:
        own = next((m for m in members if getattr(m.relationship, 'value', m.relationship) == 'self'), None)
        slots = replace(slots, member_id=None if family else own.id if own else None)
    requested = None if family_chip or reset or people else person_chips[0].key if person_chips else turn_in.page.member_id
    if not requested and slots.member_id and not people:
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
    if len(people) > 1:
        return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.which_person'][language][0]),
                      options=tuple(Option(key=str(p.member_id), label=p.name) for p in people))
    if not facts.periods and re.search(
            r'\b(?:last|this|next)\b(?! priced day).{0,30}\b(?:months?|years?|weeks?|days?|quarter)\b|'
            r'\bsince\b(?! the previous price)|\d{4}-\d{2}|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\b|'
            r'\bfy\w*|\bin \d|pichh?le?.{0,30}(?:saal|mahine)|पिछले.{0,30}(?:महीने|साल|वर्ष)|'
            r'\brecent\b.{0,30}\b(?:months?|years?|weeks?)\b|\bduring\b|'
            r'(?<![₹\d,.])\b(?:19|20)\d{2}\b(?!\s*(?:lakh|crore|rupees|लाख|करोड़|रुपये))|\b(?:till|until)\b|\bay\s*\d|'
            r'(?<!\w)(?:yesterday|kal|कल|parso\w*|परसों)(?!\w)|\d{4}\s*(?:mein|में)|'
            r'(?:जनवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्टूबर|नवंबर|दिसंबर)\s*\d|'
            r'\b(?:is|agli?|pichhli?)\s+(?:timahi|saal|mahine)\b|'
            r'(?:अगले|अगली|पिछली|इस)\s*(?:साल|वर्ष|महीने|तिमाही)|'
            r'(?:पिछले|पिछली|pichh?l[ei]).{0,30}(?:महीन|हफ्त|वर्ष|mahin|haft)|'
            r'\b\d+\s+years?\s+ago\b|(?:' + '|'.join(MONTHS) + r')\s*(?:में|mein)|'
            r'(?<![\w\u0900-\u097f])(?:' + '|'.join(word for word in MONTHS if re.search(r'[\u0900-\u097f]', word))
            + r')(?![\w\u0900-\u097f])', text, re.I):
        slots = replace(slots, period=None)
        return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.year'][language][0]))
    # A member called Sona is not a question about gold.
    match_text = pattern_text
    for person in people:
        if person.name.split()[0].casefold() in _ALSO_WORDS:
            match_text = re.sub(r'(?<!\w)' + re.escape(person.name.split()[0]) + r"(?:['’]s)?(?!\w)", ' ', match_text, flags=re.I)
    keys = matching_keys(' '.join(match_text.split()))
    if not keys:
        from app.services.mira.whose import as_my
        keys = matching_keys(as_my(' '.join(match_text.split()), [p.name for p in people]))
    if not people and not set(keys) - {'explore.compare', 'overlap.two_funds', 'fund.facts'}:
        from app.services.mira.asked_inputs import pair_skill
        pair = pair_skill(text)
        if pair:
            return result('pattern', pair)
    if len(keys) > 1:
        slots = replace(slots, skill_key=None)
        return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.which'][language][0]))
    key = keys[0] if keys else None
    amount_skill = (key or slots.skill_key) == 'tax.sale_what_if'
    if amount_skill:
        if len({amount.value for amount in facts.amounts}) > 1:
            slots = replace(slots, amount=None)
            return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.how_much'][language][0]))
        number = unread_amount_number(text)
        if number:
            slots = replace(slots, amount=None)
            return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.amount_unit'][language][0].format(number=number)))
    followup_fund = guessed = False
    fund_skill = (key or slots.skill_key or '').startswith('fund.')
    followup = bool(slots.fund_id and not key and not people and not facts.periods and not facts.amounts
                    and re.match(r'\s*(?:and|aur)\b', text, re.I))
    query = re.search(r'\b(?:for|about|of)\s+(.+?)[?.]*$', text, re.I)
    query_text = query[1] if query else re.sub(r'^\s*(?:and|aur)\s+', '', text, flags=re.I).rstrip(' ?')
    for person in people:
        for part in person.name.split():
            query_text = re.sub(r'(?<!\w)' + re.escape(part) + r'(?!\w)', '', query_text, flags=re.I)
    from app.services.mira.resolve import _GENERIC_FUND, _NON_PEOPLE, _NOT_NAMES, _query_tokens
    tokens = _query_tokens(query_text)
    named = bool({w.casefold() for w in tokens} - _GENERIC_FUND)
    explicit_name = named and (bool(_NON_PEOPLE.search(query_text)) or any(
        w[0].isupper() and w.casefold() not in _NOT_NAMES | _GENERIC_FUND for w in tokens))
    if hasattr(ctx, 'user') and ((fund_skill and (key or not people)) or followup or explicit_name):
        fund = find_funds(ctx.db, ctx.user, query_text) if named else None
        if fund and fund.kind == 'one':
            slots = carry_over(slots, Facts(fund=fund))
            followup_fund = True
            if not key and not followup:
                key = 'fund.returns' if re.search(r'(?<!\w)(?:returns?|रिटर्न)(?!\w)', text, re.I) else 'fund.facts'
                fund_skill = guessed = True
        elif (named and (fund_skill or followup or _NON_PEOPLE.search(query_text) or (fund and fund.kind == 'choose'))) or (fund_skill and not slots.fund_id and not turn_in.page.scheme_id):
            if not key and not fund_skill:
                slots, guessed = replace(slots, fund_id=None), True
            return result('asked', guessed=guessed, ask=Ask(kind='ask', text=TEXTS['ask.which_fund'][language][0]),
                          options=tuple(Option(key=o.key, label=o.label) for o in fund.options) if fund else ())
    if key and not fund_skill and not followup_fund and not fund_chips and not joining:
        slots = replace(slots, fund_id=None)
    if turn_in.page.scheme_id and not slots.fund_id and (fund_skill or not key):
        slots = replace(slots, fund_id=turn_in.page.scheme_id)
    if key:
        return result('pattern', key, guessed=guessed)
    if (people or facts.periods or facts.amounts and joining or followup_fund) and slots.skill_key:
        return result('pattern', slots.skill_key)
    if re.search(r'weather|football|recipe|मौसम|खाना बनाने', text, re.I):
        return result('advice_rule', out_of_domain=True)
    if classifier is not None:
        if getattr(ctx, 'db', None) is not None:
            ctx.db.close()
        try:
            choices = [(k, p) for k, p in classifier.top3(text)[:3] if k in KEYS and 0 <= p <= 1]
            choices.sort(key=lambda row: -row[1])
            if choices and choices[0][1] >= .95:
                return result('checker', choices[0][0])
            keys = [k for k, _ in choices]
            picked = classifier.pick(text, keys)
            if picked in keys:
                if choices[0][0] == picked and choices[0][1] >= .6:
                    return result('model', picked)
                from app.services.mira.skill_prompt import _option
                return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.did_you_mean'][language][0]),
                    options=(_option(picked, language), Option(key='ask.which', label=TEXTS['ask.which'][language][0])))
            if picked is not None:
                record_degraded('mira', 'classifier_invalid', 'understand', 'Classifier returned an unsupported choice')
        except Exception:
            record_degraded('mira', 'classifier_failed', 'understand', 'Classifier unavailable')
    return result('asked', ask=Ask(kind='ask', text=TEXTS['ask.which'][language][0]))
