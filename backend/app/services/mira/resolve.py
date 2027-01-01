"""Typed facts from a redacted question; reference searches use only stored data."""
import re
import unicodedata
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
from app.services.mira.dates import MONTHS
from app.services.mira.ordinary_words import ORDINARY
from app.services.mira.numbers import counts_to_digits, words_to_digits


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
    whose: bool = False      # the person was named or picked while the whole family was on screen
    asked: str = ''          # the turn whose question was answered after "which family member?"


@dataclass(frozen=True)
class Facts:
    amounts: tuple[Amount, ...] = ()
    periods: tuple[Period, ...] = ()
    people: tuple[Person, ...] = ()
    fund: FundMatch | None = None


_MULTIPLIERS = {**dict.fromkeys(('l', 'lakh', 'lakhs', 'lac', 'lacs', 'लाख'), Decimal('100000')),
                **dict.fromkeys(('cr', 'crore', 'crores', 'करोड़'), Decimal('10000000')),
                **dict.fromkeys(('k', 'thousand', 'hazaar', 'hazar', 'हज़ार', 'हजार'), Decimal('1000')),
                **dict.fromkeys(('hundred', 'sau', 'सौ'), Decimal('100'))}
_AMOUNT = re.compile(r'(?<![\w.])(?P<sign>[-−])?\s*(?P<currency>₹|rs\.?|inr|रु\.?)?\s*'
                     r'(?P<number>\d+(?:,\d+)*(?:\.\d+)?)\s*'
                     r'(?P<unit>lakhs?|lacs?|crores?|cr|thousand|haza?ar|hundred|sau|सौ|k|l|लाख|करोड़|हज़ार|हजार)?'
                     r'(?P<suffix>\s*(?:rupees|rupaye|rupay|rupaya|रुपये|रुपए|रुपया))?(?![\w.])', re.I)


def read_amounts(text: str) -> list[Amount]:
    text = ' '.join(text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789')).split())
    text = words_to_digits(text)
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
            if (len(word) == 1 and word not in ('a', 'i')) or word != 'in' and any(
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
    text = words_to_digits(' '.join(text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789')).split()))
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


_MONTH_NUMBER = MONTHS
_MONTH_WORD = '|'.join(sorted(_MONTH_NUMBER, key=len, reverse=True))
_END = r'(?![\w\u0900-\u097f])'
_POINT = re.compile(r'(?<![\w\u0900-\u097f])(?:(?P<day>\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?)?(?P<month>' + _MONTH_WORD + r')' + _END
                    + r'(?:\s+(?P<after>\d{1,2})(?:st|nd|rd|th)?' + _END + r'(?!\s*(?:lakh|crore|thousand|लाख|करोड़|हजार|%)))?(?:,?\s+(?P<year>\d{4})' + _END + ')?')
_BEFORE_OPEN = re.compile(r'(?:since|from|after|starting)\s*$')
_AFTER_OPEN = re.compile(r'\s*(?:se|से|onwards?)' + _END)
_UNTIL = re.compile(r'(?:till|until|upto|up to|before|by)\s*$')
_AFTER_UNTIL = re.compile(r'\s*(?:tak|तक)' + _END)
_AFTER_IN = re.compile(r'\s*(?:mein|me|main|में|ka|ki|ke|का|की|के)' + _END)


def _financial_year(start: int, today: date) -> list[Period]:
    if not 1 <= start <= 9998:
        return []
    return [Period(date(start, 4, 1), date(start + 1, 3, 31), f'FY {start}-{str(start + 1)[2:]}')]


def _named_months(text: str, today: date) -> list[Period] | None:
    """None: no month was named. An empty list: one was named, but not clearly enough to use."""
    points = []
    # A two-digit year or a relative year beside a month needs clarification.
    if re.search(r'\b(?:last|this|next) year\b', text) and re.search(
            r'(?<![\w\u0900-\u097f])(?:(?!(?:may|mar|dec)\b)|(?<=in )|(?<=of )|(?<=since )|(?<=from ))(?:' + _MONTH_WORD + ')' + _END, text):       # "I may have"
        return []
    for match in _POINT.finditer(text):
        month = _MONTH_NUMBER[match['month']]
        day = match['day'] or match['after']
        if match['after'] and not match['year'] and not match['day'] and re.search(r'\bin\s*$', text[:match.start()]):
            return []
        before, after = text[:match.start()], text[match.end():]
        in_time = (re.search(r'(?:\bin|\bduring|since|from|to|till|until|-|between|and)\s*$', before)
                   or _AFTER_OPEN.match(after) or _AFTER_UNTIL.match(after) or _AFTER_IN.match(after))
        # "may", "mar" and "dec" are also ordinary words or parts of names.
        if not match['year'] and not (day and (in_time or month != 5)) and not (in_time and len(match['month']) > 3) and not (in_time and match['month'] in ('मई', 'जून')):
            continue
        points.append((match, month, int(day) if day else None, int(match['year']) if match['year'] else None))
    if not points:
        return None
    try:
        def span(month, day, year):
            if day:
                return date(year, month, day), date(year, month, day)
            return date(year, month, 1), date(year, month, monthrange(year, month)[1])

        def recent(month, day):
            year = today.year
            return year if span(month, day, year)[0] <= today else year - 1
        if len(points) == 2:
            (first, month, day, year), (second, month2, day2, year2) = points
            between = text[first.end():second.start()].strip()
            if not re.fullmatch(r'to|till|until|upto|up to|through|and|-|–|se|से', between):
                return []
            year2 = year2 or (year if year and (month2, day2 or 31) >= (month, day or 1) else year + 1 if year else recent(month2, day2))
            year = year or (year2 if (month, day or 1) <= (month2, day2 or 31) else year2 - 1)
            start, end = span(month, day, year)[0], span(month2, day2, year2)[1]
        elif len(points) == 1:
            match, month, day, year = points[0]
            before, after = text[:match.start()], text[match.end():]
            if _UNTIL.search(before) or _AFTER_UNTIL.match(after):
                return []
            year = year or recent(month, day)
            start, end = span(month, day, year)
            if _BEFORE_OPEN.search(before) or _AFTER_OPEN.match(after):
                end = today
            elif not day:
                return [Period(start, min(end, today), f'{year}-{month:02}')] if start <= today else []
        else:
            return []
    except ValueError:
        return []
    end = min(end, today)
    return [Period(start, end, start.isoformat() if start == end else f'{start.isoformat()} to {end.isoformat()}')] if start <= end else []


def _back(today: date, months: int) -> date | None:
    year, month = divmod(today.year * 12 + today.month - 1 - months, 12)
    return date(year, month + 1, min(today.day, monthrange(year, month + 1)[1])) if 1 <= year <= 9999 else None


def read_periods(text: str, today: date) -> list[Period]:
    text = ' '.join(text.casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789')).split())
    text = counts_to_digits(text)
    if re.search(r'\blast to last year\b', text):
        return []
    year_range = re.search(r'(?<!\d)(\d{4})\s+(?:se|से)\s+(\d{4})\s+(?:tak|तक)(?!\w)', text)
    if year_range:
        first, last = map(int, year_range.groups())
        return [Period(date(first, 1, 1), date(last, 12, 31), f'{first} to {last}')] if 1 <= first <= last <= 9999 else []
    if re.search(r'day before yesterday', text):
        day = today - timedelta(days=2)
        return [Period(day, day, day.isoformat())]
    if re.search(r'(?<!\w)(?:yesterday|बीता हुआ कल)(?!\w)|(?<!\w)kal(?!\w).{0,40}(?:gir[aei]|hua|tha|thi|badh[aei])'
                 r'|(?<![\w\u0900-\u097f])कल(?![\w\u0900-\u097f]).{0,40}(?:गिर[ाीे]|हुआ|हुई|था|थी|बढ़[ाीे])', text):
        yesterday = today - timedelta(days=1)
        return [Period(yesterday, yesterday, yesterday.isoformat())]
    if text.strip() in ('1d', '1w', '1m', '1y'):
        code = text.strip()
        start = today - timedelta(days=1 if code == '1d' else 7) if code in ('1d', '1w') else _back(today, 1 if code == '1m' else 12)
        return [Period(start, today, code.upper())]
    dates = re.findall(r'\b\d{4}-\d{2}-\d{2}\b', text)
    numeric = re.findall(r'(?<![\d/.-])(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})(?![\d/-])', text)
    if dates or numeric:
        try:
            parsed = [date.fromisoformat(value) for value in dates] or [date(int(y), int(m), int(d)) for d, m, y in numeric]
        except ValueError:
            return []
        if len(parsed) in (1, 2) and parsed[0] <= parsed[-1]:
            end = parsed[-1]
            if len(parsed) == 1 and re.search(r'\b(?:since|from)\b|(?<!\w)(?:se|से)(?!\w)', text) and end <= today:
                end = today
            return [Period(parsed[0], end, ' to '.join(dict.fromkeys((parsed[0].isoformat(), end.isoformat()))))]
        return []
    # An assessment year is the year after the financial year it is about.
    financial = re.search(r'(?<![\d-])(?P<kind>fy|ay|assessment year|financial year|वित्त वर्ष)?\s*(?P<a>\d{4}|\d{2})[-/–](?P<b>\d{4}|\d{2})(?![\d-])', text)
    if financial and (financial['kind'] or len(financial['a']) == 4):
        year = int(financial['a']) + (2000 if len(financial['a']) == 2 else 0)
        if int(financial['b']) not in (year + 1, (year + 1) % 100):
            return []
        return _financial_year(year - (financial['kind'] in ('ay', 'assessment year')), today)
    short_fy = re.search(r'\b(fy|ay)\s*(\d{4}|\d{2})\b', text)
    if short_fy:
        ending = int(short_fy[2]) + (2000 if len(short_fy[2]) == 2 else 0) - (short_fy[1] == 'ay')
        return _financial_year(ending - 1, today)
    named = _named_months(text, today)
    if named is not None:
        return named
    calendar = re.search(r'\bin (\d{4})\b|(?<!\w)(\d{4})\s+(?:mein|me|में)(?!\w)', text)
    if calendar and 1 <= int(calendar[1] or calendar[2]) <= 9999:
        year = int(calendar[1] or calendar[2])
        return [Period(date(year, 1, 1), date(year, 12, 31), str(year))]
    since = re.search(r'\bsince (\d{4})\b|(?<!\w)(\d{4})\s+(?:se|से)(?!\w)', text)
    if since and 1 <= int(since[1] or since[2]) <= today.year:
        start = date(int(since[1] or since[2]), 1, 1)
        return [Period(start, today, f'{start.isoformat()} to {today.isoformat()}')]
    if re.search(r'this month|is mahine|इस महीने', text):
        return [Period(today.replace(day=1), today, today.strftime('%Y-%m'))]
    # "over 3 years", "3 year return", "3Y", "3 साल का" say the same as "last 3 years". "In 3 years" may be the future.
    text = re.sub(r'\bover (?=\d{1,3} (?:years?|months?))', 'last ', text)
    text = re.sub(r'(?<!last )(?<!past )(?<![\w.,])(\d{1,2})(?:[ -]?(year|month)s?(?=(?:\'s)? returns?\b)|(y)\b)',
                  lambda m: f'last {m[1]} {m[2] or "year"}s', text)
    text = re.sub(r'(?<!last )(?<!pichle )(?<!pichhle )(?<!पिछले )(?<![\w.,])(\d{1,2}) (?:saal|साल) (?:ka|ke|का|के)(?!\w)', r'last \1 years', text)
    rolling = re.search(r'(?:last|past|pichh?l[ei]|पिछले|पिछली|बीते)\s+(\d{1,3})\s+(?:(?P<m>months?|mahin(?:a|e|on?|o)|महीन(?:ा|े|ों))|(?P<y>years?|saal|साल(?:ों)?)|(?P<w>weeks?|haft(?:a|e|on?|o)|हफ्त(?:ा|े|ों))|(?P<d>days?|din|दिन(?:ों)?))' + _END, text)
    if rolling:
        count = int(rolling[1])
        if not count:
            return []
        if rolling['m'] or rolling['y']:
            start = _back(today, count * (12 if rolling['y'] else 1))
        else:
            start = today - timedelta(days=count * (7 if rolling['w'] else 1))
        unit = 'months' if rolling['m'] else 'years' if rolling['y'] else 'weeks' if rolling['w'] else 'days'
        return [Period(start, today, f'{count} {unit}')] if start else []
    if re.search(r'last (?:financial )?year|पिछले वित्त वर्ष|pichh?le? saal|pichhle saal|पिछले साल|पिछला साल', text):
        return _financial_year(today.year - (today.month < 4) - 1, today)
    if re.search(r'this (?:financial )?year|is saal|इस साल', text):
        year = today.year - (today.month < 4)
        return [Period(date(year, 4, 1), today, f'FY {year}-{str(year + 1)[2:]}')]
    if re.search(r'last month|pichhl[ei] mahin|pichl[ei] mahin|पिछले महीने', text):
        end = today.replace(day=1) - timedelta(days=1)
        return [Period(end.replace(day=1), end, end.strftime('%Y-%m'))]
    if re.search(r'last week|pichh?l[ei] haft|पिछले हफ्ते', text):
        start = today - timedelta(days=today.weekday() + 7)
        return [Period(start, start + timedelta(days=6), f'{start.isoformat()} to {(start + timedelta(days=6)).isoformat()}')]
    if re.search(r'\btoday\b|\baaj\b|(?<![\w\u0900-\u097f])आज', text):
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
_NOT_NAMES.update(('sabhi wale sa do har saare se anusar between dono doosre journal सिप').split())
# A word like these before "ka", "funds" or "return" is about money or time, never a person.
_NOT_NAMES.update(('midcap smallcap largecap multicap flexicap microcap hybrid liquid overnight arbitrage elss nfo sgb etf fof '
                   'bharat nps ppf epf vpf fd rd insurance retirement emergency education marriage shaadi house car holiday savings '
                   'saving income salary bonus profit loss nuksan fayda faayda munafa kamai kamaayi paisa paiso wealth networth '
                   'goal goals target risk risky safe tech technology pharma banking auto infra energy consumption international '
                   'foreign us global gilt bond bonds corporate dynamic balanced focused value contra thematic sectoral passive active '
                   'market markets stock stocks unit nav amc fund-house lumpsum lump old older recent quarterly weekly daily yearly '
                   'january february march april may june july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec '
                   'i we you he she they me us how\'s ltcg stcg stt tds tcs gst kyc cas nav ter aum xirr cagr rsu epfo '
                   'pura poora puri poori sirf bas zyada jyada kam accha acha bura itna itni itne utna thoda bahut naya naye nayi baaki baki kaunse kaunsa konsa konse '
                   'har ghar family household joint combined client customer agent broker advisor bank').split())
_NOT_NAMES.update(('अप्रैल जनवरी फरवरी मार्च मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर कमाई नुकसान फायदा फायदे मुनाफा मुनाफे '
                   'शादी पढ़ाई पढ़ाई घर गाड़ी गाड़ी छुट्टी रिटायरमेंट इमरजेंसी इक्विटी डेट डेब्ट हाइब्रिड लिक्विड मिडकैप स्मॉलकैप लार्जकैप '
                   'बाजार बाज़ार बाज़ार शेयरों फंडों खर्च खर्चे ब्याज बचत आमदनी वेतन बोनस लक्ष्य जोखिम सोना चांदी मकान जमीन बीमा पेंशन '
                   'बच्चों बुढ़ापे बुढ़ापे हफ्ते तिमाही नए नई नया पुराने अच्छे बाकी सिर्फ बस देखकर जान मरने मन हाल काम बात वजह कारण '
                   'एसआईपी म्यूचुअल यूनिट यूनिटों एनएवी एएमसी बैंकों एजेंट ब्रोकर सलाहकार जॉइंट संयुक्त कर इतना इतनी इतने उतना थोड़ा थोड़ा ज्यादा ज़्यादा बहुत').split())
_NON_PEOPLE = re.compile(r'\b(?:hdfc(?: mutual fund)?|sbi(?: mutual fund)?|icici prudential|'
                         r'aditya birla sun life|nippon india|parag parikh|motilal oswal|tata motors|larsen\s*&\s*toubro|'
                         r'dawn|axis|kotak|uti|dsp|tata|reliance)\b', re.I)
_SKILL_WORDS = (r'portfolio|holdings|returns|sips?|gold|property|funds?|tax|vault|journal|allocation|'
                r'debt|costs|transactions|wealth|folio|पोर्टफोलियो|रिटर्न|सोना|हिसाब|टैक्स|वॉल्ट|डायरी|सिप')


# First names that are also money words need a capital letter or "ki/ka/ke" to mean the person.
_ALSO_WORDS = {'sona', 'sone', 'swarna', 'सोना', 'chandi', 'asha', 'आशा', 'nidhi', 'निधि', 'laabh', 'labh', 'लाभ', 'may', 'april', 'june'}


def _means_person(text: str, name: str) -> bool:
    if name.casefold() not in _ALSO_WORDS:
        return True
    for start, end in name_spans(text, name):
        spoken = text[start:end]
        word = re.escape(spoken)
        if (re.search(r'(?<![\w\u0900-\u097f])' + word + r"(?:['’]s\b|\s+(?:ka|ki|ke|ne|का|की|के|ने)(?![\w\u0900-\u097f]))", text, re.I)
                or spoken[0].isupper() and start > 0):
            return True
    return False


def _mentioned(text: str, name: str) -> bool:
    return bool(re.search(r'(?<!\w)' + re.escape(name.casefold()) + r'(?!\w)', text.casefold()))


_HINDI_SOUND = dict(zip(
    'क ख ग घ ङ च छ ज झ ञ ट ठ ड ढ ण त थ द ध न प फ ब भ म य र ल व श ष स ह'.split(),
    'k kh g gh n ch ch j j n t th d dh n th? th dh? dh n p f b bh m y r l v s s s h'.split()))
_HINDI_SOUND.update({'ज\u093c': 'z', 'फ\u093c': 'f', 'क\u093c': '[qk]', 'ख\u093c': 'kh', 'ग\u093c': 'gh?', 'ड\u093c': '[dr]h?', 'ढ\u093c': '[dr]h'})
_VOWEL_SIGNS = {'ा': 'a', 'ि': 'i', 'ी': 'i', 'ु': 'u', 'ू': 'u', 'े': 'e', 'ै': '(?:ai|e)', 'ो': 'o', 'ौ': '(?:au|o)', 'ृ': 'ri'}
_VOWELS = {'अ': 'a', 'आ': 'a', 'इ': 'i', 'ई': 'i', 'उ': 'u', 'ऊ': 'u', 'ए': 'e', 'ऐ': '(?:ai|e)', 'ओ': 'o', 'औ': '(?:au|o)', 'ऋ': 'ri'}
_NAME_WORD = re.compile(r'[a-zA-Z]+|[\u0900-\u0963\u0966-\u097f]+')


def _latin_sound(name: str) -> str:
    """Spellings of one sound become one: Pooja = Puja, Preeti = Priti, Rao = Rav. Vowels stay: Bela is not "bola"."""
    text = name.casefold().replace('ee', 'i').replace('oo', 'u').replace('sh', 's').replace('ph', 'f').replace('w', 'v')
    return re.sub(r'(.)\1+', r'\1', re.sub(r'ao\b', 'av', text))


def _hindi_sound(name: str) -> str:
    """A pattern for the Latin sounds. The unwritten "a" inside a word may be silent (कमला = Kamla) or an "e" (मोहम्मद)."""
    letters = re.findall(r'.\u093c?', unicodedata.normalize('NFD', name))
    parts: list[str] = []
    for place, letter in enumerate(letters):
        after = letters[place + 1] if place + 1 < len(letters) else ''
        if letter in _HINDI_SOUND:
            if after == '्' and letters[place + 2:place + 3] == [letter]:
                continue                                                    # म्म is one m
            parts.append(_HINDI_SOUND[letter])
            if after and after not in _VOWEL_SIGNS and after != '्':
                parts.append('[ae]?' if parts[1:] else 'a')
        elif letter in _VOWEL_SIGNS or letter in _VOWELS:
            parts.append((_VOWEL_SIGNS | _VOWELS)[letter])
        elif letter in ('ं', 'ँ'):
            parts.append('[nm]')
        elif letter.isspace():
            parts.append(' ')
    return ''.join(parts)


def _same_sound(one: str, other: str) -> bool:
    hindi, latin = (one, other) if re.search(r'[\u0900-\u097f]', one) else (other, one)
    pattern = _hindi_sound(hindi)
    return bool(pattern and re.fullmatch(pattern, _latin_sound(latin)))


def name_spans(text: str, name: str) -> list[tuple[int, int]]:
    """Exact Latin matches and cross-script sound matches share one recognition boundary."""
    spans = [(m.start(), m.end()) for m in re.finditer(
        r'(?<![\w\u0900-\u097f])' + re.escape(name) + r'(?![\w\u0900-\u097f])', text, re.I)]
    parts = list(_NAME_WORD.finditer(name))
    words = list(_NAME_WORD.finditer(text))
    if not parts:
        return spans
    for i in range(len(words) - len(parts) + 1):
        first, last = words[i], words[i + len(parts) - 1]
        sample = text[first.start():last.end()]
        if bool(re.search(r'[\u0900-\u097f]', sample)) == bool(re.search(r'[\u0900-\u097f]', name)):
            continue
        if _same_sound(sample, name):
            spans.append((first.start(), last.end()))
    return spans


def strip_person_names(text: str, names) -> str:
    spans = {span for name in names if name for part in (name, *name.split()) for span in name_spans(text, part)}
    for start, end in sorted(spans, reverse=True):
        text = text[:start] + ' ' * (end - start) + text[end:]
    return text


# What a person owns or does with money. "sector ka asar" and "Bluechip ka NAV" have no owner.
_OWNED = re.compile(r"(?<![\w\u0900-\u097f])(?:portfolio|holdings?|returns?|sips?|gold|sona|property|funds?|tax|vault|journal|allocation|debt|"
                    r"costs?|transactions?|wealth|worth|folios?|money|cash|savings?|investments?|investing|gains?|profits?|loss(?:es)?|units?|statements?|balance|"
                    r"total|amount|share|account|accounts|goals?|limits?|paisa|paise|paiso|nivesh|munafa|fayda|faayda|nuksan|nuksaan|"
                    r"kitn[aei]|kul|hisaab|hisab|khata|khaata|bachat|jama|kharch\w*|lagaya|nikala|"
                    r"पोर्टफोलियो|होल्डिंग्स?|रिटर्न|सिप|एसआईपी|सोना|सोने|प्रॉपर्टी|फंड|फंडों|टैक्स|वॉल्ट|डायरी|पैसा|पैसे|पैसों|निवेश|"
                    r"मुनाफा|मुनाफ़ा|फायदा|फ़ायदा|नुकसान|यूनिट|स्टेटमेंट|खाता|खाते|बचत|जमा|कितन[ाेी]|कुल|हिसाब|रकम|लक्ष्य|फोलियो)(?![\w\u0900-\u097f])", re.I)


def _not_a_person(name: str) -> bool:
    """Ordinary word, or a Hindi form no first name has: "निकालने के", "स्कीमों की", "nikalne ke"."""
    return (len(name) < 2 or name in _NOT_NAMES or name in ORDINARY or bool(re.fullmatch(r'fy\d{2,4}', name))
            or bool(re.search(r'(?:ने|ओं|ों|[a-z]{2}[^aeiou]ne)$', name)))


def read_people(text: str, members: Sequence[HouseholdMember], memories: Mapping[str, UUID]) -> list[Person]:
    original = _NON_PEOPLE.sub(' fund ', ' '.join(text.split()))
    text = original.casefold()
    found: dict[UUID, Person] = {}
    memories = {alias.casefold(): mid for alias, mid in memories.items()}
    full_names = [member for member in members if name_spans(text, member.name)]
    for member in members:
        if member in full_names and ' ' not in member.name.strip() and not _means_person(original, member.name):
            continue
        if member in full_names or (name_spans(text, member.name.split()[0]) and _means_person(original, member.name.split()[0]) and not any(
                other.name.split()[0].casefold() == member.name.split()[0].casefold() for other in full_names)):
            found[member.id] = Person(member.id, member.name)
    for relationship, aliases in _RELATIVES.items():
        if any(_mentioned(text, alias) and not (alias == 'beta' and re.search(r'\bfund\b|\brisk\s+beta\b|\bthe\s+beta\b|\bbeta\s+(?:of|kya|means?|value|ratio|ka\s+matlab)\b|\b(?:what\s+is|what\'s|meaning\s+of|explain)\s+(?:a\s+)?beta\b', text)) for alias in aliases):
            remembered = [m for m in members if any(memories.get(a) == m.id for a in aliases)]
            named = [m for m in members if m.name.casefold() in aliases]
            matches = remembered or named
            if not matches and relationship in ('spouse', 'child', 'sibling'):
                matches = [m for m in members if getattr(m.relationship, 'value', m.relationship) == relationship]
            if not matches:
                raise MiraError('not_found')
            found.update({m.id: Person(m.id, m.name) for m in matches})
    for alias, member_id in memories.items():
        if name_spans(text, alias):
            member = next((m for m in members if m.id == member_id), None)
            if member is None:
                raise MiraError('not_found')
            found[member.id] = Person(member.id, member.name)
    self_word = r'(?:my|mine|mera|meri|mere|मेरा|मेरी|मेरे)'
    conjunction = r'(?:and|aur|और|&|vs\.?|versus|or|ya|या|compared (?:to|with)|बनाम)'
    if found and re.search(r'(?<![\w\u0900-\u097f])(?:' + self_word + r'\s+' + conjunction +
                           r'|' + conjunction + r'\s+' + self_word + r')(?![\w\u0900-\u097f])', text):
        own = next((m for m in members if getattr(m.relationship, 'value', m.relationship) == 'self'), None)
        if own:
            found[own.id] = Person(own.id, own.name)
    def owners(pattern):
        """The unknown word, when something a person can own follows within a few words."""
        return [m[1] for m in re.finditer(pattern, original, re.I) if _OWNED.search(original[m.end():m.end() + 40])]
    candidates = owners(r"(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)['’]s\b")
    possible = re.findall(r'(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)\s+(?:' + _SKILL_WORDS + r')(?![\w\u0900-\u097f])', original, re.I)
    candidates += [word for word in possible if word[0].isupper() or re.search(r'[\u0900-\u097f]', word)]
    word = r'([^\W\d_][\w\u0900-\u097f]*)'
    candidates += owners(r'(?<![\w\u0900-\u097f])' + word + r'\s+(?:ka|ke|ki|का|के|की)(?![\w\u0900-\u097f])')
    candidates += re.findall(r'(?<![\w\u0900-\u097f])' + word + r'\s+(?:ne|ने)(?![\w\u0900-\u097f])', original, re.I)
    did = (r'(?:invest\w*|put|own|have|hold|sell|sold|buy|bought|earn\w*|made|make|gain\w*|lose|lost|paid|pay|saved?|'
           r'lagaya|nikala|kamaya|becha|kharida|jama|लगाया|निकाला|कमाया|बेचा|खरीदा|ख़रीदा|जमा|निवेश)')
    candidates += re.findall(r'\b(?:has|did|does)\s+' + word + r'\s+' + did, original, re.I)
    candidates += re.findall(r'(?<![\w\u0900-\u097f])' + word + r'\s+(?:kitn[aei]|कितन[ाेी])\s+(?:\S+\s+)?' + did, original, re.I)
    for match in re.finditer(r'\bof\s+' + word, original, re.I):
        # A named fund has identifying words after the name. An unknown person at the end does not.
        tail = original[match.end():].strip(' ?.।')
        if not _OWNED.search(original[:match.start()][-40:]):
            continue
        fund_question = re.search(r'\b(?:fund|scheme|nav|risk|expense|ter|aum|manager|beta)\b', original, re.I)
        if re.search(r'\b(?:portfolio|total|balance|wealth|sips?)\b', original, re.I):
            fund_question = False
        fund_tail = re.search(r'\bfunds?\b|\b(?:cap|direct|growth|scheme)\b', tail, re.I) and not re.match(
            r'(?:in|for|at|with|on|during|over|since)\b', tail, re.I)
        if not fund_question and not fund_tail:
            candidates.append(match[1])
    if found:
        # "Rahul and Nalin": leaving Nalin out in silence would answer another question.
        names = '|'.join(re.escape(m.name.split()[0]) for m in found.values())
        pair = r'(?:and|aur|और|&)'
        for left, right in re.findall(r'(?<!\w)(?:(?:' + names + r')\s+' + pair + r'\s+([A-Z]\w+)|([A-Z]\w+)\s+' + pair + r'\s+(?:' + names + r'))(?!\w)', original):
            candidates.append(left or right)
    known = {part.casefold() for m in members for part in m.name.split()} | {alias.casefold() for alias in memories}
    relations = {a for aliases in _RELATIVES.values() for a in aliases}
    for name in candidates:
        name = name.casefold()
        recognized = any(name_spans(name, part) for m in members for part in m.name.split()) or any(
            name_spans(name, alias) for alias in memories)
        if not recognized and name not in known | relations and not _not_a_person(name):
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
_QUERY_WORDS.update(('i if sell selling sold buy bought redeem redeemed withdraw withdrew invest invested own much many too did do does was '
                     'were have has had been am an any all left tax taxes ltcg stcg exemption load exit rate paying pay paid hate '
                     'worth agar bechu bechun beche nikalu nikala par pe se tak hoga hua lagega lagta '
                     'अगर मैं मैंने बेचूं बेचूँ बेचे निकालूं निकालूँ निकाला पर से तक होगा हुआ लगेगा लगता टैक्स').split())
_QUERY_WORDS.update(('managers managed runs is this that can you help hi namaste zara bataiye janna ye '
                     'monthly active yearly total investment investments sips sip gold '
                     'यह कौन चलाता प्रबंधक मैनेजर नमस्ते कृपया जानना बताइए').split())
_NOT_NAMES.update(('हमारा हमारी हमारे कोई सोना मासिक रकम होल्डिंग्स एसेट एलोकेशन खरीद '
                   'yearly ordinary suggested xirr fifo kal abhi hisaab hisab check explain जमा निकाला एलोकेशन '
                   'मेरे हमारी मेरा').split())
_NOT_NAMES.update(_QUERY_WORDS)
_NOT_NAMES.update(MONTHS)
_NOT_NAMES.update(('everything', 'its', 'decisions', 'महीनों', 'हफ्तों', 'सालों', 'दिनों', 'करने', 'लिए', 'बोला', 'mahino', 'hafton'))
_NOT_NAMES.update(('deviation', 'rating', 'duration', 'drawdown', 'volatility', 'benchmark', 'allowance', 'gains'))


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


def _named_in_full(text: str, held: list[FundOption]) -> list[FundOption]:
    """Held funds whose whole name, without plan and option, stands in the sentence, whatever other words it has."""
    raw = ' '.join(re.findall(r'[a-z0-9]+', text.casefold()))
    plan = next((p for p in ('regular', 'direct') if _mentioned(raw, p)), None)
    found: dict[str, list[FundOption]] = {}
    for option in held:
        name = ' '.join(word for word in re.findall(r'[a-z0-9]+', option.label.casefold())
                        if word not in ('direct', 'regular', 'growth', 'plan', 'option', 'idcw', 'fund'))
        if len(name.split()) >= 2 and set(name.split()) - _GENERIC_FUND and _mentioned(raw.replace(' fund', ''), name):
            if not plan or _mentioned(option.label.casefold(), plan):
                found.setdefault(name, []).append(option)
    # "Nova Flexi Cap" is not also "Nova Flexi".
    names = [name for name in found if not any(name != other and name in other for other in found)]
    return found[names[0]] if len(names) == 1 else []


def find_funds(db: Session, user: User, text: str) -> FundMatch:
    held = [FundOption(str(s.id), s.name) for s in _held_funds(db, user)]
    options = _named_in_full(text, held) or _ranked(text, held)
    if not options:
        query = ' '.join(_query_tokens(text))
        result = search_funds(db, user.id, query, 8)
        rows = [*result.your_funds, *result.all_funds]
        # Search groups plan variants for Explore; expand siblings without collapsing their names.
        # First the siblings, then the ranking: the search shows the plan a person holds, and they may have named the other one.
        found = [FundOption(str(s.scheme_id), s.name) for s in rows]
        if found and db is not None:
            selected = list(db.scalars(select(Scheme).where(Scheme.id.in_([UUID(o.key) for o in found]))))
            families = [s.family_key for s in selected if s.family_key]
            siblings = list(db.scalars(select(Scheme).where(Scheme.family_key.in_(families)))) if families else []
            found = list({o.key: o for o in [*found, *(FundOption(str(s.id), s.name) for s in siblings)]}.values())
        options = _ranked(text, found)
    return FundMatch('none' if not options else 'one' if len(options) == 1 else 'choose', tuple(options))
