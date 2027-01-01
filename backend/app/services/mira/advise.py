"""Suggestions in the conversation (screens k4, k5, k7 and k8): reads the question, lets the fixed rules decide, lays out the answer.

Only for people with `mira_suggestions`; everybody else gets the standard line. The sorted list is for everyone: it is
Explore's own order, and it says that it is no recommendation. The language model has no part in any of this."""
import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select

from app.models.enums import Relationship
from app.models.reference import ExploreFundMetrics
from app.services.mira.advice_rules import is_advice
from app.services.mira.asked_inputs import _SPOKEN, _any, _category, _one_fund
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day, show
from app.services.mira.numbers import words_to_digits
from app.services.mira.resolve import Person, Slots, read_amounts, read_people, unread_amount_number
from app.services.mira.schemas import Ask, Block, Next, NextBlock, React, Row, RowsBlock, SentenceBlock
from app.services.mira.status import flag_enabled
from app.services.mira.suggest_buy import pick_three
from app.services.mira.suggest_stop import should_stop
from app.services.mira.templates import say
from app.services.mira.text import fold
from app.services.mira.worth_a_look import sort_list, worth_a_look

BUY, STOP, SAID, SORT = 'suggest.buy', 'suggest.stop', 'suggest.said', 'look.sort'
KEYS = (BUY, STOP, SAID)      # kept in the thread while Mira waits for an amount or a fund; no skills

_LOOK = _any(r'what (?:should|do|can|must|else should) (?:i|we) (?:look (?:at|into)|pay attention to|keep an eye on)|what (?:needs?|deserves?) (?:my |our )?attention|'
             r'(?:anything|something|what is|what\'s) worth (?:a |another )?look(?:ing at)?|(?:anything|does anything|what) (?:needs? (?:my |our )?attention|stands? out)|'
             r'(?:kis|kahan|kidhar)(?: \w+)? (?:par |pe )?dhyan (?:du|doon|dun|dena|de)|(?:किस|कहाँ|कहां)(?: चीज़| चीज)?(?: पर)? ध्यान (?:दूँ|दूं|देना|दें)')
_MONEY = _any(r'invest\w*|put|buy|purchase|funds?|sips?|money|top up|increase|lagau?\w*|daal\w*|kharid\w*|nivesh|paisa|paise|'
              r'निवेश|खरीद\w*|ख़रीद\w*|लगा\w*|डाल\w*|फंड|पैसा|पैसे|बढ़ा\w*')
_OWN = _any(r'my|mine|our|i|we|mera|meri|mere|hamar[aei]|मेरा|मेरी|मेरे|हमारा|हमारे|हमारी')
_FUNDS = _any(r'funds?|schemes?|फंड|स्कीम')
_TOP = _any(r'top|best|highest|leading|sabse (?:achh?[aei]|badhiya)|सबसे (?:अच्छ[ाेी]|बढ़िया)|टॉप')
_BY = (
    ('cost', _any(r'cheap(?:est)?|low(?:est|er)? (?:costs?|expenses?|expense ratio|ter|charges?|fees?)|least expensive|sabse sast[aei]|kam kharch|'
                  r'सबसे सस्त[ाेी]|(?:सबसे )?कम (?:ख़र्च|खर्च)')),
    ('smaller_falls', _any(r'safest|(?:small|low|least)(?:est|er)? (?:falls?|risk|risky|volatility|ups and downs)|least volatile|most stable|'
                           r'sabse (?:safe|surakshit)|kam (?:risk|giravat)|सबसे सुरक्षित|कम (?:गिरावट|जोखिम|उतार-चढ़ाव)')),
    ('return_5y', _any(r'(?:5|five)[- ]years? returns?|(?:highest|best|top) (?:5[- ]year )?returns?|best performing|top performing|'
                       r'sabse zyada returns?|(?:5|पाँच|पांच) साल (?:के|का) रिटर्न|सबसे (?:ज़्यादा|ज्यादा) रिटर्न')),
)

# What is left of "should I stop my Nova SIP now" is the fund.
_NOISE = frozenset('''should shall can could would i we my our me to do stop pause sell redeem exit withdraw switch shift hold keep continue
wait buy invest purchase put increase reduce cancel from out of in into it this that now today sip sips fund funds scheme money is a an good
idea time or and the which what more than next where go want some all still get rid better best suggest recommend please for
kya main mai mein apni apna apne meri mera mere band kar karu karun karoon du doon dun rok bech nikal nikaal rakhu rakhun lu lun loon chahiye abhi ko
क्या मैं मुझे अपनी अपना अपने मेरी मेरा मेरे बंद कर करूँ करूं कर दूँ दूं रोक बेच निकाल रखूँ रखूं लूँ लूं लगाऊँ लगाऊं कहाँ चाहिए अभी को में से फंड एसआईपी'''.split())
_BARE_AMOUNT = re.compile(r'(?<![\w.,₹%-])(\d{1,3}(?:,\d{2,3})+|\d{3,})(?![\w%.,-]*\d|\s*(?:%|years?|months?|days?|units?|साल|महीने))')


_NOT_MONEY = re.compile(r'(?<![\w.,])(?:\d+(?:\.\d+)?\s*(?:%|percent\b|years?\b|months?\b|weeks?\b|days?\b|units?\b|saal\b|mahin[ae]\b|sips?\b|funds?\b'
                        r'|प्रतिशत|साल|मही\w*|यूनिट|फंड)|(?:fy\s*)?(?:19|20)\d\d(?:-\d{2,4})?(?![\w,.]*\d)(?!\s*(?:rs|rupees|रुपये|lakh|crore|thousand|k\b)))', re.I)
_RANGE = re.compile(r'\d\s*(?:[a-z\u0900-\u097f]+\s*)?(?:-|–|—|\bto\b|\bor\b|\bya\b|\bse\b|(?<!\S)(?:से|या)(?!\S))\s*(?:₹|rs\.?|inr)?\s*\d', re.I)
_SCALE_AFTER = re.compile(r'(?:thousand|haza?ar|hundred|sau|lakhs?|lacs?|k|हज़ार|हजार|सौ|लाख)\s+(?:crores?|cr|lakhs?|lacs?|करोड़|लाख)\b', re.I)


def _amount(text: str):
    """One amount that was read whole, or None, and then Mira asks. In a question about investing,
    "10000" is money although no ₹ stands before it; 2027 is a year."""
    text = ' '.join(text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789')).split())
    text = _NOT_MONEY.sub(' ', words_to_digits(text))
    if _RANGE.search(text) or _SCALE_AFTER.search(text):
        return None
    amounts = read_amounts(text)
    if not amounts:
        bare = _BARE_AMOUNT.findall(text)
        if len(bare) != 1 or len(re.findall(r'\d+(?:,\d+)*(?:\.\d+)?', text)) != 1:
            return None
        amounts = read_amounts('₹' + bare[0])
    elif unread_amount_number(text) is not None:
        return None
    values = {amount.value for amount in amounts}
    return next(iter(values)) if len(values) == 1 and min(values) > 0 else None


def _fund(ctx, text, page):
    return _one_fund(ctx, 'fund', text, page, Slots(), extra=_NOISE)


@dataclass(frozen=True)
class Advice:
    blocks: list[Block]
    ask: str | None = None                                  # key of what Mira asks first
    options: tuple[dict, ...] = ()                          # the thread's own record of the buttons
    keep: str | None = None                                 # BUY or STOP while an answer is awaited
    test_version: bool = False
    fund: str | None = None


def _sentence(text: str) -> SentenceBlock:
    return SentenceBlock(type='sentence', text=text, plain=text.replace('**', ''))


def _rows(style, rows) -> RowsBlock:
    return RowsBlock(type='rows', style=style, rows=rows,
                     plain='; '.join(' '.join(filter(None, (r.label + (':' if r.value else ''), r.value, r.sub))) for r in rows))


def _pills(items) -> NextBlock:
    return NextBlock(type='next', style='pills', plain=', '.join(i.label for i in items), items=items)


def _foot(text: str) -> NextBlock:
    return NextBlock(type='next', style='foot', check=text, plain=text, items=[])


# Words that may stand in "show me the top 3 large cap funds with the lowest cost, please". Anything else, such as a fund's
# own name, a person, "holdings" or "buy", makes it another question.
_LIST_WORDS = frozenset('''top best highest leading good which what whats are is the a an of in by on with for to has have having show list give tell me find name
some few all any fund funds scheme schemes plan plans direct category kind type right now today currently please india indian market explore year years yearly
annual return returns performing performance lowest low least less cheapest cheap cost costs expense expenses ratio ter charge charges fee fees expensive
safest safe smallest small lower falls fall risk risky volatile volatility stable most ups downs and or their first sorted sort order ordered three five ten
sabse achha accha achhe acche achhi badhiya sasta saste sasti zyada kam kharch surakshit wale wala wali kaun kaunse kaunsa se sa konse ka ke ki hai hain dikhao batao do mein
सबसे अच्छा अच्छे अच्छी बढ़िया सस्ता सस्ते सस्ती ज़्यादा ज्यादा कम ख़र्च खर्च सुरक्षित वाला वाले वाली कौन कौनसे से सा का के की है हैं दिखाओ दिखाइए बताओ बताइए में टॉप फंड
स्कीम साल पाँच पांच रिटर्न गिरावट जोखिम उतार चढ़ाव और'''.split())
_LIST_FOLDED = frozenset(fold(word).casefold() for word in _LIST_WORDS)


def sort_request(ctx, text: str) -> tuple[str, str | None] | None:
    """(category, what to sort by) for "top 3 large cap funds" or "cheapest index funds"; None for anything else."""
    by = next((key for key, words in _BY if words.search(text)), None)
    if not (by or _TOP.search(text)) or not _FUNDS.search(text) or _OWN.search(text) or read_amounts(text):
        return None
    # "Best" and "safest" ask for a judgement: without the switch they get the standard line, not a list.
    if is_advice(text) and not flag_enabled(ctx.db, 'mira_suggestions', account_id=ctx.user.id):
        return None
    category = _category(ctx, text)
    if not category:
        return None
    said = text.casefold()
    for pattern, words in _SPOKEN:
        said = _any(pattern).sub(words, said)
    raw = ctx.db.scalars(select(ExploreFundMetrics.category_raw).where(ExploreFundMetrics.category_key == category).distinct())
    of_category = {word for name in [*filter(None, raw), category.replace('_', ' ')] for word in re.findall(r'\w+', name.casefold())}
    left = {fold(word).casefold() for word in re.findall(r'[\u0900-\u0963\u0966-\u097f]+|[a-z]+', said)} - _LIST_FOLDED - of_category
    return None if left else (category, by)


def asked_person(ctx, text: str) -> UUID | str | None:
    """Whom a question for advice is about: a member, None for everybody, or the key of the sentence that says why not."""
    try:
        people = read_people(text, ctx.members, ctx.memories)
    except MiraError:
        return 'guard.other_person'
    known = {part.casefold() for member in ctx.members for part in member.name.split()}
    named = re.search(r"\b(?:should|can|could|shall)\s+([A-Z][a-z]+)\b", text)
    if named and named[1].casefold() not in known | {alias.casefold() for alias in ctx.memories} | _NOBODY:
        return 'guard.other_person'
    if named and not people:          # a family name or a second name, if it is only one person's
        people = [member for member in ctx.members if named[1].casefold() in member.name.casefold().split()]
        people = [Person(member.id, member.name) for member in people] if len(people) == 1 else []
    if any(member.relationship == Relationship.CHILD for member in ctx.members for person in people if member.id == person.member_id):
        return 'guard.child'
    return people[0].member_id if len(people) == 1 else None


_NOBODY = {'we', 'my', 'our', 'the', 'this', 'that', 'it', 'you', 'mira', 'unifolio', 'everyone', 'papa', 'mummy', 'mom', 'dad'}


def looks_around(text: str) -> bool:
    """"What should I look at?": about everything held, not about one fund."""
    return bool(_LOOK.search(text)) and not _FUNDS.search(text) and not read_amounts(text)


def _category_label(ctx, key: str) -> str:
    raw = ctx.db.scalar(select(ExploreFundMetrics.category_raw).where(
        ExploreFundMetrics.category_key == key, ExploreFundMetrics.category_raw.is_not(None)).limit(1)) or key.replace('_', ' ')
    return re.split(r'\s+-\s+', raw)[-1]


def sorted_answer(ctx, category: str, by: str | None) -> Advice:
    language, label = ctx.language, _category_label(ctx, category)
    found = sort_list(ctx, category, by or 'return_5y')
    funds = [fund for fund in found.funds if fund.value is not None][:3]
    if not funds:
        return Advice([_sentence(say('look.sort.none', language, category=label))])
    blocks: list[Block] = []
    if by is None:
        blocks.append(_sentence(say('look.sort.which', language, count=str(found.total))))
    rows = []
    for number, fund in enumerate(funds, 1):
        value = show(fund.value, 'pct', language)
        sub = (say('look.sort.held', language) if fund.held else
               say('suggest.reason.overlap', language, share=show(fund.overlap_pct, 'pct', language)) if fund.overlap_pct else None)
        rows.append(Row(label=f'{number}. {fund.name}', value=say(f'look.sort.value.{found.by}', language, value=value), sub=sub))
    blocks += [_sentence(say(found.note_key, language)), _rows('lines', rows)]
    others = [key for key in ('return_5y', 'cost', 'smaller_falls') if key != found.by]
    asks = {key: say(f'look.sort.ask.{key}', language, category=label) for key in others}
    blocks.append(_pills([Next(label=say(f'look.sort.{key}', language), do=Ask(kind='ask', text=text)) for key, text in asks.items()]))
    blocks.append(_foot(say('look.sort.foot', language, date=day(found.as_of, language)) if found.as_of else say('look.sort.foot_no_date', language)))
    # The buttons carry the category itself: its name in words may fit another one too.
    return Advice(blocks, options=tuple({'label': text, 'kind': 'sort', 'key': [category, key]} for key, text in asks.items()))


def look_answer(ctx) -> Advice:
    language, looks = ctx.language, worth_a_look(ctx)
    if len(looks) == 1 and looks[0].key in ('guard.no_advice', 'look.none'):
        return Advice([_sentence(say(looks[0].key, language))])
    unchecked = [_sentence(say(look.key, language)) for look in looks if look.key == 'error.figure_check']
    looks = [look for look in looks if look.key != 'error.figure_check']          # a remark, not a finding to count
    if not looks:
        return Advice(unchecked)
    rows = []
    for number, look in enumerate(looks, 1):
        head, _, rest = say(look.key, language, **look.slots).partition('। ' if language == 'hi' else '. ')
        rows.append(Row(label=f'{number}. {head}', sub=rest or None,
                        actions=[Next(label=say('button.see_it', language), do=look.do)] if look.do else None))
    title = say('look.title', language, count=str(len(looks))) if len(looks) > 1 else say('look.title_one', language)
    return Advice([_sentence(title), _rows('cards', rows), *unchecked, _foot(say('look.foot', language))], test_version=True)


def _reasons(language, reasons) -> list[str]:
    return [say(reason.key, language, **reason.slots) for reason in reasons]


def _reactions(language, suggestion) -> list[Next]:
    if suggestion.row_id is None:
        return []
    return [Next(label=say(f'button.{value}', language), do=React(kind='react', target='suggestion', id=str(suggestion.row_id), value=value))
            for value in ('makes_sense', 'does_not')]


def _buy(ctx, amount) -> Advice:
    language, suggestion = ctx.language, pick_three(ctx, amount)
    picks = [pick for pick in suggestion.picks if pick.kind != 'none']
    if not picks:
        return Advice(list(suggestion.blocks), test_version=True)
    names = [say('suggest.repay', language, amount=show(amount, 'inr', language), name=pick.name) if pick.kind == 'repay_loan' else pick.name
             for pick in picks]
    why = [' '.join(_reasons(language, pick.reasons)) for pick in picks]
    risk = [' '.join(_reasons(language, pick.risks)) for pick in picks]
    blocks: list[Block] = [_rows('cards', [Row(label=f'{i}. {name}', sub=text or None) for i, (name, text) in enumerate(zip(names, why), 1)])]
    blocks += [_sentence(say('suggest.first' if len(picks) > 1 else 'suggest.only', language)), *suggestion.blocks]
    risks = say('button.what_wrong', language)
    option = {'label': risks, 'kind': 'said', 'key': [[name, text] for name, text in zip(names, risk) if text]}
    pills = [Next(label=risks, primary=True, do=Ask(kind='ask', text=risks))] if option['key'] else []
    pills += _reactions(language, suggestion)
    if pills:
        blocks.append(_pills(pills))
    blocks.append(_foot(say('suggest.foot.buy', language, date=day(ctx.today, language))))
    return Advice(blocks, options=(option,) if option['key'] else (), test_version=True)


def _stop(ctx, fund: UUID) -> Advice:
    language, suggestion = ctx.language, should_stop(ctx, fund)
    if not suggestion.picks:           # fewer than two reasons: the facts, and no opinion
        return Advice([_sentence(say('guard.no_advice', language)), *suggestion.blocks], test_version=True, fund=str(fund))
    pick = suggestion.picks[0]
    rows = [Row(label=text, mark='ok') for text in _reasons(language, pick.reasons)]
    blocks: list[Block] = [_sentence(say('suggest.elsewhere', language)), _rows('timeline', rows), *suggestion.blocks]
    if pills := _reactions(language, suggestion):
        blocks.append(_pills(pills))
    blocks.append(_foot(say('suggest.foot.stop', language)))
    return Advice(blocks, test_version=True, fund=str(fund))


def said_rows(rows) -> list[Block]:
    """What the button "What could go wrong?" shows: the words written with the suggestion."""
    return [_rows('cards', [Row(label=name, sub=text) for name, text in rows])]


def advise(ctx, text: str, page, slots, *, keep: str | None = None, inputs: dict | None = None) -> Advice | None:
    """The answer to a question for advice, or None: then the standard line stands."""
    if not flag_enabled(ctx.db, 'mira_suggestions', account_id=ctx.user.id):
        return None
    language, kind = ctx.language, is_advice(text)
    if keep is None and looks_around(text):
        return look_answer(ctx)
    if keep == STOP or (keep is None and kind in ('stop', 'sell', 'switch', 'wait')):
        found = _fund(ctx, text, page)
        fund = (inputs or {}).get('fund') or found.values.get('fund')
        if not fund and (keep or _MONEY.search(text) or kind != 'wait'):
            options = tuple({'label': label, 'kind': 'input', 'key': values} for values, label in found.options)
            return Advice([_sentence(say('ask.which_fund', language))], ask='ask.which_fund', options=options, keep=STOP)
        if not fund:
            return None
        try:
            return _stop(ctx, UUID(str(fund)))
        except MiraError as error:
            if error.code != 'not_found':      # a fund nobody here holds: nothing to stop
                raise
            return None
    amount = slots.amount if keep == BUY else _amount(text)
    if amount is None:
        if kind == 'what_should' and not _MONEY.search(text):
            return look_answer(ctx)
        if _fund(ctx, text, SimplePage).values:                       # "should I buy Nova?": the rules choose among all funds, they do not judge one
            return None
        return Advice([_sentence(say('ask.how_much', language))], ask='ask.how_much', keep=BUY)
    return _buy(ctx, amount)


class SimplePage:
    scheme_id = None
