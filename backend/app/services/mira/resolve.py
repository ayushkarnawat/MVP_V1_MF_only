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
                        ('pachas', '50'), ('पचास', '50'), ('two', '2'), ('do', '2'), ('दो', '2')]:
        text = re.sub(r'(?<!\w)' + word + r'(?=\s+(?:lakh|लाख|crore|करोड़|hazaar|हजार|thousand))' if word in ('two', 'do', 'दो')
                      else r'(?<!\w)' + word + r'(?!\w)', value, text)
    amounts: list[Amount] = []
    last_end = -1
    last_unit = Decimal('0')
    for match in _AMOUNT.finditer(text):
        if not (match['currency'] or match['unit'] or match['suffix']):
            continue
        # Reject a cut-off scale, while allowing ordinary words after a rupee amount.
        tail = text[match.end():].lstrip()
        next_word = re.match(r'[a-z\u0900-\u097f]+', tail)
        if match['currency'] and not match['unit'] and not match['suffix'] and next_word:
            word = next_word[0]
            scales = ('lakh', 'lac', 'crore', 'thousand', 'hazaar', 'hazar', 'million', 'billion', 'inr',
                      'लाख', 'करोड़', 'हजार', 'हज़ार')
            if (len(word) == 1 and word not in ('a', 'i')) or any(
                    word.startswith(scale) or (len(word) >= 2 and scale.startswith(word)) for scale in scales):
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


def unread_amount_number(text: str) -> str | None:
    """Every number in an amount request must have an understood unit."""
    text = text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789'))
    text = re.sub(r'\b(?:fy\s*\d{2,4}|\d{4}-\d{2,4}|80c)\b', '', text)
    text = re.sub(r'\b(?:in|during|year)\s+\d{4}\b', '', text)
    spans = []
    for match in _AMOUNT.finditer(text):
        tail = re.match(r'\s*(?:[^\W\d_]|[\u0900-\u097f])+', text[match.end():])
        sample = match[0] + (tail[0] if tail else '')
        if read_amounts(sample):
            spans.append(match.span())
    for number in re.finditer(r'\d+(?:,\d+)*(?:\.\d+)?', text):
        if not any(start <= number.start() and number.end() <= end for start, end in spans):
            return number[0]
    return None


def read_periods(text: str, today: date) -> list[Period]:
    text = ' '.join(text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789')).split())
    if re.search(r'(?<!\w)(?:yesterday|बीता हुआ कल)(?!\w)|(?<!\w)kal(?!\w).{0,40}(?:gira|hua|tha)', text):
        yesterday = today - timedelta(days=1)
        return [Period(yesterday, yesterday, yesterday.isoformat())]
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
    for hindi, english in zip(('जनवरी', 'फरवरी', 'मार्च', 'अप्रैल', 'मई', 'जून', 'जुलाई', 'अगस्त',
                              'सितंबर', 'अक्टूबर', 'नवंबर', 'दिसंबर'), months):
        text = re.sub(r'(?<!\w)' + hindi + r'(?!\w)', english, text)
    for number, month in enumerate(months, 1):
        named = re.search(r'\b' + month + r'\s+(\d{4})\b', text)
        if named and 1 <= int(named[1]) <= 9999:
            year = int(named[1])
            end = today if re.search(r'(?<!\w)(?:since|से)(?!\w)', text) else date(year, number, monthrange(year, number)[1])
            return [Period(date(year, number, 1), end, f'{year}-{number:02}')]
    calendar = re.search(r'\bin (\d{4})\b|(?<!\w)(\d{4})\s+(?:mein|में)(?!\w)', text)
    if calendar and 1 <= int(calendar[1] or calendar[2]) <= 9999:
        year = int(calendar[1] or calendar[2])
        return [Period(date(year, 1, 1), date(year, 12, 31), str(year))]
    if re.search(r'this month|is mahine|इस महीने', text):
        return [Period(today.replace(day=1), today, today.strftime('%Y-%m'))]
    rolling = re.search(r'last (\d+) months|पिछले (\d+) महीने|pichh?le (\d+) mahine', text)
    if rolling:
        count = int(rolling[1] or rolling[2] or rolling[3])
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
_NOT_NAMES.update(('कल', 'महीने', 'साल', 'वर्ष'))
_NOT_NAMES.update(('active running missed monthly combined overall latest previous new these those each every '
                   'some any in on for from by of at to held listed estimate estimated hypothetical calculate '
                   'capital term long short investment investments recurring cancelled stopped unpaid '
                   'funds details find read open retrieve get annualised total net unit units cash flow').split())
_NOT_NAMES.update(('सभी', 'हर', 'मासिक', 'सालाना', 'पुराना', 'पुरानी', 'चालू', 'बंद', 'पूरे', 'सारे', 'कितना', 'यह', 'कौन'))
# Grammar, time words and financial nouns are not evidence of a person's name.
_NOT_NAMES.update(('aaj aankde aayat are asafal avadhi bahar batch bazaar bechne bhari bhugtan cagr '
                   'compare day din dividend dragged entire faislon folio ghar girne haal household hui '
                   'imported jama jodi kar keemat khaton kis kiston kitne labh lot makanon many much naam '
                   'nifty nikasi nivesh out paas paise past plot poonji poore prabandhan rahi rakam '
                   'redemption rupaye saal samooh sankhya screen shabd share shreni si skipped sone '
                   'statement tarah through toh two udyog varsh whole year yesterday yojana').split())
_NOT_NAMES.update(('अपलोड अवधि आंकड़े आयात उद्योग और कम कितनी कितने किस्तों कीमत कैप कैसे खातों '
                   'गिरने घर जमा जर्नल जोड़ी टैक्स डाउनलोड डिविडेंड तरह तलाश तो दिन नाम निकासी निफ्टी '
                   'निवेश पर पास पूंजी पैसे पोर्टफोलियो प्रबंधन प्लान प्लॉट फैसलों फोलियो बाजार बाहर '
                   'बीते बेचने बैच भरी भुगतान मकानों मिलाजुला योजना योजनाओं रकम रिडेम्पशन रुपये रेगुलर '
                   'लाभ लॉट शब्द शेयर श्रेणी संख्या समूह सी सीएजीआर स्कीम स्क्रीन स्टेटमेंट हाल हुई').split())
_NOT_NAMES.update(('sabhi wale sa do har saare se anusar between dono doosre journal सिप कर').split())
_NON_PEOPLE = re.compile(r'\b(?:hdfc(?: mutual fund)?|sbi(?: mutual fund)?|icici prudential|'
                         r'aditya birla sun life|nippon india|parag parikh|motilal oswal|tata motors|larsen\s*&\s*toubro|'
                         r'dawn|axis|kotak|uti|dsp|tata|reliance)\b', re.I)
_SKILL_WORDS = (r'portfolio|holdings|returns|sips?|gold|property|funds?|tax|vault|journal|allocation|'
                r'debt|costs|transactions|wealth|folio|पोर्टफोलियो|रिटर्न|सोना|हिसाब|टैक्स|कर|वॉल्ट|डायरी|सिप')


def _mentioned(text: str, name: str) -> bool:
    return bool(re.search(r'(?<!\w)' + re.escape(name.casefold()) + r'(?!\w)', text.casefold()))


def read_people(text: str, members: Sequence[HouseholdMember], memories: Mapping[str, UUID]) -> list[Person]:
    original = _NON_PEOPLE.sub(' fund ', ' '.join(text.split()))
    text = original.casefold()
    found: dict[UUID, Person] = {}
    full_names = [member for member in members if _mentioned(text, member.name)]
    for member in members:
        if member in full_names or (_mentioned(text, member.name.split()[0]) and not any(
                other.name.split()[0].casefold() == member.name.split()[0].casefold() for other in full_names)):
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
    self_word = r'(?:my|mine|mera|meri|mere|मेरा|मेरी|मेरे)'
    conjunction = r'(?:and|aur|और|&)'
    if found and re.search(r'(?<![\w\u0900-\u097f])(?:' + self_word + r'\s+' + conjunction +
                           r'|' + conjunction + r'\s+' + self_word + r')(?![\w\u0900-\u097f])', text):
        own = next((m for m in members if getattr(m.relationship, 'value', m.relationship) == 'self'), None)
        if own:
            found[own.id] = Person(own.id, own.name)
    candidates = re.findall(r"(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)['’]s\b", original)
    possible = re.findall(r'(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)\s+(?:ka|ke|ki|का|के|की|' + _SKILL_WORDS + r')(?![\w\u0900-\u097f])', original, re.I)
    candidates += [word for word in possible if word[0].isupper() or re.search(r'[\u0900-\u097f]', word)]
    known = {part.casefold() for m in members for part in m.name.split()} | {alias.casefold() for alias in memories}
    relations = {a for aliases in _RELATIVES.values() for a in aliases}
    for name in candidates:
        name = name.casefold()
        if name not in _NOT_NAMES | known | relations and not re.fullmatch(r'fy\d{2,4}', name):
            raise MiraError('not_found')
    return list(found.values())


def _held_funds(db: Session, user: User) -> list[Scheme]:
    return list(db.scalars(select(Scheme).where(Scheme.id.in_(held_scheme_ids(db, user.id)))))


_GENERIC_FUND = set('fund funds direct regular growth plan cap large mid small flexi index scheme equity'.split())
_QUERY_WORDS = set(('show tell about for of the this my me and aur ka ki ke mein return returns historical are '
                    'facts basic annual costs manager risk holds how who what which is does expense ratio '
                    'january february march april may june july august september october november december '
                    'इस महीने पिछले वित्त वर्ष साल महिने आज '
                    'jankari kharcha in on at last this year month months financial fy kitna kitni hai hain kaun kya keemat samjhao batao dikhao saal mahine pichle pichhle is fund फंड की का के जानकारी रिटर्न खर्च योजना').split())
_QUERY_WORDS.update(('please did perform worth give details manages purani kamai bare mujhe jokhim '
                     'portfolio family everyone mine own mera meri mere parivar sabka '
                     'list holdings entire all household '
                     'दिखाओ कितना कितनी है हैं पुराना कौन चलाता बारे में बताओ मुझे जोखिम परिवार मेरा मेरी मेरे').split())
_QUERY_WORDS.update(('managers managed runs is this that can you help hi namaste zara bataiye janna ye '
                     'monthly active yearly total investment investments sips sip gold '
                     'यह कौन चलाता प्रबंधक मैनेजर नमस्ते कृपया जानना बताइए').split())
_NOT_NAMES.update(('हमारा हमारी हमारे कोई सोना मासिक रकम होल्डिंग्स एसेट एलोकेशन खरीद '
                   'yearly ordinary suggested xirr fifo kal abhi hisaab hisab check explain जमा निकाला एलोकेशन '
                   'मेरे हमारी मेरा').split())
_NOT_NAMES.update(_QUERY_WORDS)


def _query_tokens(text: str) -> list[str]:
    text = re.sub(r"['’]s\b", '', text)
    return [w for w in re.findall(r'[a-zA-Z0-9]+|[\u0900-\u097f]+', text)
            if w.casefold() not in _QUERY_WORDS and not w.isdigit() and not re.fullmatch(r'fy\d{2,4}', w, re.I)]


def _ranked(text: str, candidates: list[FundOption]) -> list[FundOption]:
    raw = ' '.join(text.casefold().split())
    tokens = {w.casefold() for w in _query_tokens(raw)}
    meaningful = tokens - _GENERIC_FUND
    if not meaningful:
        return []
    plan = next((p for p in ('regular', 'direct') if _mentioned(raw, p)), None)
    candidates = [c for c in candidates if (not plan or _mentioned(c.label.casefold(), plan))
                  and all(_mentioned(c.label, word) for word in tokens - {'fund', 'funds', 'scheme', 'plan'})]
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
