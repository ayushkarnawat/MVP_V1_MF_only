"""Typed facts from a redacted question; reference searches use only stored data."""
import re
from calendar import monthrange
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

from rapidfuzz.fuzz import WRatio
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.explore.held import held_scheme_ids
from app.services.explore.search import search_funds
from app.services.mira.errors import MiraError


@dataclass(frozen=True)
class Amount:
    value: Decimal


@dataclass(frozen=True)
class Period:
    start: date
    end: date
    label: str


@dataclass(frozen=True)
class Person:
    member_id: UUID
    name: str


@dataclass(frozen=True)
class FundOption:
    key: str
    label: str


@dataclass(frozen=True)
class FundMatch:
    kind: Literal['one', 'choose', 'none']
    options: tuple[FundOption, ...] = ()


@dataclass(frozen=True)
class Slots:
    skill_key: str | None = None
    member_id: UUID | None = None
    fund_id: str | None = None
    period: Period | None = None
    amount: Decimal | None = None


@dataclass(frozen=True)
class Facts:
    amounts: tuple[Amount, ...] = ()
    periods: tuple[Period, ...] = ()
    people: tuple[Person, ...] = ()
    fund: FundMatch | None = None


_MULTIPLIERS = {**dict.fromkeys(('l', 'lakh', 'lakhs', 'lac', 'lacs', 'लाख'), Decimal('100000')),
                **dict.fromkeys(('cr', 'crore', 'crores', 'करोड़'), Decimal('10000000')),
                **dict.fromkeys(('k', 'thousand', 'hazaar', 'hazar', 'हज़ार', 'हजार'), Decimal('1000'))}
_AMOUNT = re.compile(r'(?<![\w.])(?P<sign>[-−])?\s*(?P<currency>₹|rs\.?|inr|रु\.?)?\s*'
                     r'(?P<number>\d+(?:,\d+)*(?:\.\d+)?)\s*'
                     r'(?P<unit>lakhs?|lacs?|crores?|cr|thousand|haza?ar|k|l|लाख|करोड़|हज़ार|हजार)?'
                     r'(?P<suffix>\s*(?:rupees|रुपये))?(?![\w.])', re.I)


def read_amounts(text: str) -> list[Amount]:
    text = ' '.join(text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789')).split())
    for word, value in [('sadhe teen', '3.5'), ('साढ़े तीन', '3.5'), ('dhai', '2.5'), ('ढाई', '2.5'),
                        ('sava', '1.25'), ('सवा', '1.25'), ('dedh', '1.5'), ('डेढ़', '1.5'),
                        ('pachas', '50'), ('पचास', '50')]:
        text = re.sub(r'(?<!\w)' + word + r'(?!\w)', value, text)
    amounts: list[Amount] = []
    last_end = -1
    last_unit = Decimal('0')
    for match in _AMOUNT.finditer(text):
        if not (match['currency'] or match['unit'] or match['suffix']):
            continue
        # A separated unknown suffix must not be accepted as a smaller rupee amount.
        tail = text[match.end():].lstrip()
        next_word = re.match(r'[a-z\u0900-\u097f]+', tail)
        if match['currency'] and not match['unit'] and not match['suffix'] and next_word:
            context = {'and', 'or', 'if', 'on', 'in', 'for', 'from', 'to', 'of', 'today', 'now', 'tax',
                       'profit', 'loss', 'invested', 'sold', 'withdrawn', 'redeemed', 'gain', 'gains',
                       'aur', 'ya', 'ka', 'ki', 'ke', 'par', 'toh', 'aaj', 'और', 'या', 'का', 'की', 'के', 'पर', 'तो'}
            if next_word[0] not in context:
                continue
        whole = match['number'].split('.')[0]
        if ',' in whole and not re.fullmatch(r'(?:\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)', whole):
            continue
        multiplier = _MULTIPLIERS.get(match['unit'], Decimal('1'))
        value = Decimal(match['number'].replace(',', '')) * multiplier * (-1 if match['sign'] else 1)
        # Adjacent descending units are a single Indian amount, not two sale amounts.
        if amounts and not text[last_end:match.start()].strip() and last_unit > multiplier and not match['sign']:
            amounts[-1] = Amount(amounts[-1].value + value)
        else:
            amounts.append(Amount(value))
        last_end, last_unit = match.end(), multiplier
    return amounts


def read_periods(text: str, today: date) -> list[Period]:
    text = ' '.join(text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789')).split())
    if text.strip() in ('1d', '1w', '1m', '1y'):
        code = text.strip()
        if code in ('1d', '1w'):
            start = today - timedelta(days=1 if code == '1d' else 7)
        else:
            year = today.year - (code == '1y' or today.month == 1)
            month = today.month if code == '1y' else today.month - 1 or 12
            start = date(year, month, min(today.day, monthrange(year, month)[1]))
        return [Period(start, today, code.upper())]
    dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', text)
    if dates:
        try:
            parsed = [date.fromisoformat(value) for value in dates]
        except ValueError:
            return []
        if len(parsed) in (1, 2) and parsed[0] <= parsed[-1]:
            return [Period(parsed[0], parsed[-1], ' to '.join(dates))]
        return []
    financial = re.search(r'(?<!\d)(?:fy\s*)?(\d{4})[-/](\d{2}|\d{4})(?!\d)', text)
    if financial:
        year = int(financial[1])
        following = int(financial[2])
        if not 1 <= year <= 9998 or following not in (year + 1, (year + 1) % 100):
            return []
        return [Period(date(year, 4, 1), date(year + 1, 3, 31), f'FY {year}-{str(year + 1)[2:]}')]
    short_fy = re.search(r'\bfy\s*(\d{2}|\d{4})\b', text)
    if short_fy:
        ending = int(short_fy[1]) + (2000 if len(short_fy[1]) == 2 else 0)
        if 2 <= ending <= 9999:
            return [Period(date(ending - 1, 4, 1), date(ending, 3, 31), f'FY {ending - 1}-{str(ending)[2:]}')]
    months = ('january', 'february', 'march', 'april', 'may', 'june', 'july', 'august',
              'september', 'october', 'november', 'december')
    for number, month in enumerate(months, 1):
        named = re.search(r'\b' + month + r'\s+(\d{4})\b', text)
        if named and 1 <= int(named[1]) <= 9999:
            year = int(named[1])
            return [Period(date(year, number, 1), date(year, number, monthrange(year, number)[1]), f'{year}-{number:02}')]
    calendar = re.search(r'\bin (\d{4})\b', text)
    if calendar and 1 <= int(calendar[1]) <= 9999:
        year = int(calendar[1])
        return [Period(date(year, 1, 1), date(year, 12, 31), str(year))]
    if re.search(r'this month|is mahine|इस महीने', text):
        return [Period(today.replace(day=1), today, today.strftime('%Y-%m'))]
    rolling = re.search(r'last (\d+) months|पिछले (\d+) महीने', text)
    if rolling:
        count = int(rolling[1] or rolling[2])
        absolute = today.year * 12 + today.month - 1 - count
        year, month = divmod(absolute, 12)
        if 1 <= year <= 9999 and count > 0:
            start = date(year, month + 1, min(today.day, monthrange(year, month + 1)[1]))
            return [Period(start, today, f'{count} months')]
        return []
    if re.search(r'last (?:financial )?year|पिछले वित्त वर्ष|pichh?le? saal|pichle saal|पिछले साल|पिछला साल', text):
        year = today.year - (today.month < 4) - 1
        return [Period(date(year, 4, 1), date(year + 1, 3, 31), f'FY {year}-{str(year + 1)[2:]}')]
    if re.search(r'this (?:financial )?year|is saal|इस साल', text):
        year = today.year - (today.month < 4)
        return [Period(date(year, 4, 1), today, f'FY {year}-{str(year + 1)[2:]}')]
    if re.search(r'last 12 months|पिछले 12 महीने', text):
        return [Period(today - timedelta(days=365), today, '12 months' if 'months' in text else '12 महीने')]
    if re.search(r'last month|pichhle mahine|pichle mahine|पिछले महीने', text):
        end = today.replace(day=1) - timedelta(days=1)
        return [Period(end.replace(day=1), end, end.strftime('%Y-%m'))]
    if re.search(r'\btoday\b|\baaj\b|आज', text):
        return [Period(today, today, today.isoformat())]
    return []


_RELATIVES = {
    'father': ('papa', 'father', 'dad', 'पापा', 'पिता'),
    'mother': ('mummy', 'mama', 'mother', 'mom', 'मम्मी', 'माँ'),
    'spouse': ('wife', 'husband', 'spouse', 'पत्नी', 'पति'),
    'child': ('son', 'beta', 'बेटा', 'daughter', 'beti', 'बेटी'),
    'sibling': ('brother', 'sister', 'bhai', 'behen', 'behan', 'भाई', 'बहन'),
}
_NOT_NAMES = set(('what today it that children fund portfolio family everyone my mine own your our the this '
                  'mera meri mere sabka parivar is us ka ke ki aur and how why when which whose '
                  'show list total historical annual current last first all best worst performing '
                  'direct regular growth plan cap large mid small flexi index scheme equity debt gold pension '
                  'returns return holdings allocation sip sips tax report value price expense bank '
                  'account mutual funds amount money a ek yeh ye kitna kitni kaise kya '
                  'january february march april may june july august september october november december '
                  'posted paid received deducted failed completed pin otp s bima jeevan hdfc sbi icici axis kotak nippon uti dsp tata motilal oswal birla sun life aditya '
                  'dawn reliance infosys tcs wipro hcl itc bajaj mahindra microsoft apple google amazon').split())
_NOT_NAMES.update(('ओटीपी', 'पिन', 'पासवर्ड', 'बैंक', 'का', 'के', 'की', 'मुझे', 'परिवार', 'मेरा', 'मेरी', 'मेरे', 'सबका', 'इस', 'उस', 'फंड', 'कुल', 'सोने', 'रिटर्न', 'आज'))
_SKILL_WORDS = r'portfolio|holdings|returns|sip|gold|property|funds|पोर्टफोलियो|रिटर्न|सोना|हिसाब'


def _mentioned(text: str, name: str) -> bool:
    return bool(re.search(r'(?<!\w)' + re.escape(name.casefold()) + r'(?!\w)', text.casefold()))


def read_people(text: str, members: Sequence[HouseholdMember], memories: Mapping[str, UUID]) -> list[Person]:
    text = ' '.join(text.casefold().split())
    found: dict[UUID, Person] = {}
    for member in members:
        if _mentioned(text, member.name) or _mentioned(text, member.name.split()[0]):
            found[member.id] = Person(member.id, member.name)
    for relationship, aliases in _RELATIVES.items():
        if any(_mentioned(text, alias) for alias in aliases):
            remembered = [m for m in members if any(memories.get(a) == m.id for a in aliases)]
            named = [m for m in members if m.name.casefold() in aliases]
            matches = remembered or named
            if not matches and relationship in ('spouse', 'child', 'sibling'):
                matches = [m for m in members if getattr(m.relationship, 'value', m.relationship) == relationship]
            if not matches:
                raise MiraError('not_found')
            found.update({m.id: Person(m.id, m.name) for m in matches})
    for alias, member_id in memories.items():
        if _mentioned(text, alias):
            member = next((m for m in members if m.id == member_id), None)
            if member is None:
                raise MiraError('not_found')
            found[member.id] = Person(member.id, member.name)
    candidates = re.findall(r"(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)['’]s\b", text)
    candidates += re.findall(r'(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)\s+(?:ka|ke|ki|का|के|की)(?!\w)', text)
    candidates += re.findall(r'(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)\s+(?:' + _SKILL_WORDS + r')(?!\w)', text)
    known = {part.casefold() for m in members for part in m.name.split()} | set(memories)
    relations = {a for aliases in _RELATIVES.values() for a in aliases}
    for name in candidates:
        if name not in _NOT_NAMES | known | relations:
            raise MiraError('not_found')
    return list(found.values())


def _held_funds(db: Session, user: User) -> list[Scheme]:
    return list(db.scalars(select(Scheme).where(Scheme.id.in_(held_scheme_ids(db, user.id)))))


_GENERIC_FUND = set('fund funds direct regular growth plan cap large mid small flexi index scheme equity'.split())
_QUERY_WORDS = set(('show tell about for of the this my me and aur ka ki ke mein return returns historical '
                    'facts basic annual costs manager risk holds how who what which is does expense ratio '
                    'january february march april may june july august september october november december '
                    'इस महीने पिछले वित्त वर्ष साल महिने आज '
                    'jankari kharcha in on at last this year month months financial fy kitna kitni hai hain kaun kya keemat samjhao batao dikhao saal mahine pichle pichhle is fund फंड की का के जानकारी रिटर्न खर्च योजना').split())


def _query_tokens(text: str) -> list[str]:
    return [w for w in re.findall(r'[a-zA-Z0-9]+|[\u0900-\u097f]+', text)
            if w.casefold() not in _QUERY_WORDS and not w.isdigit() and not re.fullmatch(r'fy\d{2,4}', w, re.I)]


def _ranked(text: str, candidates: list[FundOption]) -> list[FundOption]:
    raw = ' '.join(text.casefold().split())
    meaningful = {w.casefold() for w in _query_tokens(raw)} - _GENERIC_FUND
    if not meaningful:
        return []
    plan = next((p for p in ('regular', 'direct') if _mentioned(raw, p)), None)
    candidates = [c for c in candidates if (not plan or _mentioned(c.label.casefold(), plan))
                  and all(_mentioned(c.label, word) for word in meaningful)]
    exact = [c for c in candidates if c.label.casefold() in raw]
    if exact:
        return exact
    # Named house and identifying words are mandatory; fuzzy rank never overrides them.
    scores = sorted(((WRatio(raw, c.label.casefold()), c) for c in candidates), key=lambda row: (-row[0], row[1].key))
    return [c for _, c in scores]


def find_funds(db: Session, user: User, text: str) -> FundMatch:
    options = _ranked(text, [FundOption(str(s.id), s.name) for s in _held_funds(db, user)])
    if not options:
        query = ' '.join(_query_tokens(text))
        result = search_funds(db, user.id, query, 8)
        rows = [*result.your_funds, *result.all_funds]
        # Search groups plan variants for Explore; expand siblings without collapsing their names.
        options = _ranked(text, [FundOption(str(s.scheme_id), s.name) for s in rows])
        if options and db is not None:
            selected = list(db.scalars(select(Scheme).where(Scheme.id.in_([UUID(o.key) for o in options]))))
            families = [s.family_key for s in selected if s.family_key]
            siblings = list(db.scalars(select(Scheme).where(Scheme.family_key.in_(families)))) if families else []
            options = _ranked(text, list({o.key: o for o in [*options, *(FundOption(str(s.id), s.name) for s in siblings)]}.values()))
    return FundMatch('none' if not options else 'one' if len(options) == 1 else 'choose', tuple(options))
