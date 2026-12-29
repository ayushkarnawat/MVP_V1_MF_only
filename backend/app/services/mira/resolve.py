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


_MULTIPLIERS = {**dict.fromkeys(('lakh', 'lakhs', 'lac', 'lacs', 'लाख'), Decimal('100000')),
                **dict.fromkeys(('cr', 'crore', 'crores', 'करोड़'), Decimal('10000000')),
                **dict.fromkeys(('k', 'thousand', 'hazaar', 'hazar', 'हज़ार', 'हजार'), Decimal('1000'))}
_AMOUNT = re.compile(r'(?P<sign>[-−])?\s*(?P<currency>₹|rs\.?|inr|रु\.?|रुपये)?\s*'
                     r'(?P<number>\d+(?:,\d+)*(?:\.\d+)?)\s*'
                     r'(?P<unit>lakhs?|lacs?|crores?|cr|thousand|haza?ar|k|लाख|करोड़|हज़ार|हजार)?', re.I)


def read_amounts(text: str) -> list[Amount]:
    text = text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789'))
    for word, value in [('dedh', '1.5'), ('डेढ़', '1.5'), ('pachas', '50'), ('पचास', '50')]:
        text = re.sub(r'(?<!\w)' + word + r'(?!\w)', value, text)
    amounts = []
    for match in _AMOUNT.finditer(text):
        if match['currency'] or match['unit']:
            whole = match['number'].split('.')[0]
            if ',' in whole and not re.fullmatch(r'(?:\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)', whole):
                continue
            multiplier = _MULTIPLIERS.get(match['unit'], Decimal('1'))
            sign = Decimal('-1') if match['sign'] else Decimal('1')
            amounts.append(Amount(Decimal(match['number'].replace(',', '')) * multiplier * sign))
    return amounts


def read_periods(text: str, today: date) -> list[Period]:
    text = text.casefold()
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
    financial = re.search(r'\bfy\s*(\d{4})[-/](\d{2}|\d{4})\b', text)
    if financial:
        year = int(financial[1])
        following = int(financial[2])
        if not 1 <= year <= 9998 or following not in (year + 1, (year + 1) % 100):
            return []
        return [Period(date(year, 4, 1), date(year + 1, 3, 31), f'FY {year}-{str(year + 1)[2:]}')]
    if re.search(r'last year|pichh?le? saal|pichle saal|पिछले साल|पिछला साल', text):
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
    'son': ('son', 'beta', 'बेटा'), 'daughter': ('daughter', 'beti', 'बेटी'),
}


def _mentioned(text: str, name: str) -> bool:
    return bool(re.search(r'(?<!\w)' + re.escape(name.casefold()) + r'(?!\w)', text))


def read_people(text: str, members: Sequence[HouseholdMember], memories: Mapping[str, UUID]) -> list[Person]:
    text = text.casefold()
    found: dict[UUID, Person] = {}
    for member in members:
        if _mentioned(text, member.name):
            found[member.id] = Person(member.id, member.name)
    for relationship, aliases in _RELATIVES.items():
        if any(_mentioned(text, alias) for alias in aliases):
            remembered = [m for m in members if any(memories.get(a) == m.id for a in aliases)]
            named = [m for m in members if m.name.casefold() in aliases]
            matches = remembered or named
            if relationship == 'spouse' and not matches:
                matches = [m for m in members if getattr(m.relationship, 'value', m.relationship) == 'spouse']
            if not matches:
                raise MiraError('not_found')
            found.update({m.id: Person(m.id, m.name) for m in matches})
    for alias, member_id in memories.items():
        if _mentioned(text, alias):
            member = next((m for m in members if m.id == member_id), None)
            if member is None:
                raise MiraError('not_found')
            found[member.id] = Person(member.id, member.name)
    # Unknown possessive names receive exactly the same answer as unavailable relatives.
    for name in re.findall(r"\b([\w]+)['’]s\b", text):
        if name not in ('fund', 'portfolio', 'family') and not any(_mentioned(text, m.name) for m in members) and not found:
            raise MiraError('not_found')
    for name in re.findall(r'\b(\w+)\s+(?:ka|ki|ke)\s+portfolio\b', text):
        if name not in ('family', 'parivar') and not found:
            raise MiraError('not_found')
    return list(found.values())


def _held_funds(db: Session, user: User) -> list[Scheme]:
    return list(db.scalars(select(Scheme).where(Scheme.id.in_(held_scheme_ids(db, user.id)))))


def _ranked(text: str, candidates: list[FundOption]) -> list[FundOption]:
    raw = text.casefold()
    plan = next((p for p in ('regular', 'direct') if _mentioned(raw, p)), None)
    candidates = [c for c in candidates if not plan or _mentioned(c.label.casefold(), plan)]
    exact = [c for c in candidates if c.label.casefold() in raw]
    if exact:
        return exact
    scores = sorted(((WRatio(raw, c.label.casefold()), c) for c in candidates), key=lambda row: (-row[0], row[1].key))
    if not scores or scores[0][0] < 75:
        return []
    return [c for score, c in scores if score >= scores[0][0] - 8]


def find_funds(db: Session, user: User, text: str) -> FundMatch:
    options = _ranked(text, [FundOption(str(s.id), s.name) for s in _held_funds(db, user)])
    if not options:
        result = search_funds(db, user.id, text, 8)
        rows = [*result.your_funds, *result.all_funds]
        # Search groups plan variants for Explore; expand siblings without collapsing their names.
        options = _ranked(text, [FundOption(str(s.scheme_id), s.name) for s in rows])
        if options and db is not None:
            selected = list(db.scalars(select(Scheme).where(Scheme.id.in_([UUID(o.key) for o in options]))))
            families = [s.family_key for s in selected if s.family_key]
            siblings = list(db.scalars(select(Scheme).where(Scheme.family_key.in_(families)))) if families else []
            options = _ranked(text, list({o.key: o for o in [*options, *(FundOption(str(s.id), s.name) for s in siblings)]}.values()))
    return FundMatch('none' if not options else 'one' if len(options) == 1 else 'choose', tuple(options))
