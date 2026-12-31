"""Reads a person's own limits ("no fund above 20%") out of the sentences they confirmed.

Every word is either part of saying a limit, or part of what the limit is about. What is left after the first kind
is taken out is the name. A name we cannot place is left out: a wrong limit is worse than a missing one."""
import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from app.services.mira.text import fold
from app.services.news.config import SECTOR_LABELS
from app.services.news.normalise import sector_key

_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_PCT = re.compile(r'(\d+(?:\.\d+)?)\s*(?:%|percent\b|per\s+cent\b|pct\b|प्रतिशत|फीसदी)', re.I)
_WORD = re.compile(r"[\w\u0900-\u097f&']+")


def _any(alternatives: str) -> re.Pattern:
    return re.compile(r'(?<![\w\u0900-\u097f])(?:' + alternatives + r')(?![\w\u0900-\u097f])', re.I)


_AT_LEAST = _any(r'at least|min|minimum|not (?:less|below)|no less|kam se kam|kam nahin?|कम से कम|कम नहीं|न्यूनतम')
_CEILING = _any(r"max|maximum|at most|limit|limits|cap at|capped|under|below|within|less than|up ?to|ceiling|(?:se )?kam|tak|अधिकतम|तक|सीमा|(?:से )?कम")
_ABOVE = _any(r'above|over|more|cross|crosses|exceed|exceeds|beyond|past|zyada|jyada|zyaada|jyaada|adhik|upar|oopar|ज्यादा|अधिक|ऊपर|पार')
_NOT = _any(r"no|not|never|don't|dont|do not|won't|without|avoid|nahin?|na|mat|नहीं|न|मत|ना")
# A sentence about what happened, what a thing costs or earns, or a date: no limit.
_STORY = _any(
    r'salary|income|emi|fell|fall|falls|fallen|drop|dropped|crash\w*|down|loss|declin\w+|dip|correction|returns?|xirr|cagr|gains?|profit|yield|nav|prices?|costs?|expense|ter|exit load|'
    r'in may|may \d+|jan(?:uary)?|feb(?:ruary)?|march|apr(?:il)?|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|'
    r'(?:19|20)\d{2}|(?:last|next|this) year|today|yesterday|gir[aei]|girawat|munafa|daam|kimat|keemat|kharch\w*|saal|mahin[ae]|'
    r'गिर[ाीे]|गिरावट|नुकसान|रिटर्न|मुनाफा|फायदा|दाम|कीमत|खर्च|साल|महीने|महीना|तारीख')
_FRAME = frozenset('''
i we you my our mine me want wants would like should shall must may might can could will to do does be go goes going put keep hold have has having stay let
no not never dont don't won't without avoid nahi nahin na mat more than less above over under below within up upto at most max maximum limit limits capped cross crosses
exceed exceeds beyond past of the a an in into for on from as is it that this any each every one single all total whole overall money portfolio holdings investment investments
invested invest share allocation percent only alone just and or please ever
se zyada jyada zyaada jyaada adhik upar oopar kam tak ka ki ke ko me mein main mai par hai ho hona hone jaana jana jaaye jaye chahiye chahte chahta chahti rakhna rakhni rakho rakhe rakhein
rakhunga rakhungi lagana lagani dalna daalna nahi kisi bhi ek har koi mera mere meri hamare hamara apna apne paisa paise pura poora kul bas aur ya
से ज्यादा अधिक ऊपर कम तक का की के को में पर है हो होना होनी जाना जाए चाहिए चाहता चाहती चाहते रखना रखनी रखो रखें रखूंगा रखूंगी लगाना लगानी डालना नहीं न मत ना
किसी भी एक हर कोई मेरा मेरे मेरी हमारे हमारा अपना अपने पैसा पैसे पैसों पूरा पूरे कुल बस और या मैं हम मुझे अधिकतम सीमा पार पोर्टफोलियो
'''.split())
_FUND = _any(r'funds?|schemes?|फंड|फंड्स|फंडों|स्कीम')
_SECTOR = _any(r'sectors?|industry|industries|सेक्टर|सेक्टर्स|क्षेत्र')
_SECTOR_TAIL = _any(r'sectors?|stocks?|shares?|companies|company|funds?|सेक्टर|शेयर|शेयरों|कंपनियों|फंड')
# Everyday names of the eight sectors; `sector_key` knows the official ones.
_SECTOR_WORDS = {name: key for key, names in {
    'banks_financials': 'bank|banks|banking|financial|financials|finance|banking and financial services|bfsi|nbfc|बैंक|बैंकिंग|बैंकों|फाइनेंस',
    'it_tech': 'it|tech|technology|software|information technology|आईटी|टेक्नोलॉजी',
    'pharma_health': 'pharma|health|healthcare|pharmaceutical|pharma and healthcare|फार्मा|हेल्थकेयर',
    'auto_ev': 'auto|autos|automobile|automobiles|ऑटो',
    'consumer_fmcg': 'fmcg|consumer|consumer goods|एफएमसीजी',
    'energy': 'energy|oil|power|oil and gas|एनर्जी|तेल|बिजली',
    'metals_mining': 'metal|metals|mining|metals and mining|मेटल|धातु',
    'realty_infra': 'realty|real estate|infra|infrastructure|construction|रियल्टी|इंफ्रा',
}.items() for name in names.split('|')}
# Words that make a rest without the word "fund" a fund's name all the same.
_KIND_OF_FUND = frozenset('cap flexi small mid large multi bluechip index nifty sensex elss liquid gilt hybrid arbitrage overnight contra value focused balanced debt'.split())
_BEFORE_CAP = ('flexi', 'mid', 'small', 'large', 'multi', 'midcap', 'micro')
_SPLIT = re.compile(r'\s*(?:,|;|\band\b|\baur\b|और)\s*', re.I)


@dataclass(frozen=True)
class Limit:
    kind: Literal['sector', 'fund']
    name: str | None      # None: every sector, or every fund
    pct: Decimal


def _clauses(text: str) -> list[str]:
    """Cut at "and" or a comma only where both sides have a percentage of their own."""
    parts, start = [], 0
    for cut in _SPLIT.finditer(text):
        if _PCT.search(text[start:cut.start()]) and _PCT.search(text[cut.end():]):
            parts.append(text[start:cut.start()])
            start = cut.end()
    return [*parts, text[start:]]


def _is_limit(clause: str) -> bool:
    if _AT_LEAST.search(clause) or _STORY.search(clause):
        return False
    return bool(_CEILING.search(clause) or (_ABOVE.search(clause) and _NOT.search(clause)))


def _sector(words: list[str]) -> str | None:
    name = ' '.join(word.casefold() for word in words)
    if name in SECTOR_LABELS:
        return name
    if name == "it" and words != ["IT"]:
        return None                       # "it" is a word, "IT" is a sector
    return _SECTOR_WORDS.get(name) or sector_key(name)


def _subject(clause: str) -> tuple[Literal['sector', 'fund'], str | None] | None:
    bare = _PCT.sub(' ', clause)
    said_fund, said_sector = _FUND.search(bare), _SECTOR.search(bare)
    qualified = _SECTOR_TAIL.search(bare)
    words = [word for word in _WORD.findall(bare) if not _SECTOR_TAIL.fullmatch(word) and not _FUND.fullmatch(word)]
    # "Banking and PSU Fund" keeps its "and"; the "and" of the sentence around it falls away at the ends.
    # "IT" is a sector, "it" is a word; "cap" belongs to "mid cap", not to "cap it at 20%".
    keep = [word for i, word in enumerate(words) if word == 'IT' or word.casefold() in ('and', '&')
            or (word.casefold() not in _FRAME and (word.casefold() != 'cap' or (i and words[i - 1].casefold() in _BEFORE_CAP)))]
    while keep and keep[0].casefold() in ('and', '&'):
        keep.pop(0)
    while keep and keep[-1].casefold() in ('and', '&'):
        keep.pop()
    if not keep and qualified and re.search(r'(?<!\w)it\s+(?:sector|stocks?|shares?|funds?|companies)', bare, re.I):
        return 'sector', 'it_tech'
    if keep and (key := _sector(keep)):
        return 'sector', key
    if said_sector:
        return None if keep else ('sector', None)
    if not keep:
        whole = _any(r'(?:my|our|total|the) (?:money|portfolio)|in (?:one|any|a single)|mere paise|portfolio|मेरे पैसे|मेरा पैसा|पोर्टफोलियो')
        return ('fund', None) if said_fund or whole.search(bare) else None
    looks_named = any(word[:1].isupper() for word in keep) or any(word.casefold() in _KIND_OF_FUND for word in keep)
    return ('fund', ' '.join(keep)) if said_fund or looks_named else None


def own_limits(texts: Iterable[tuple[str, str] | str]) -> list[Limit]:
    limits: list[Limit] = []
    for entry in texts:
        kind, raw = entry if isinstance(entry, tuple) else ('limit', entry)
        text = fold(raw.translate(_DIGITS))
        if kind != 'limit' or not text:
            continue
        whole = _is_limit(text)
        for clause in _clauses(text):
            found = _PCT.search(clause)
            if found is None or _AT_LEAST.search(clause) or _STORY.search(clause) or not (whole or _is_limit(clause)):
                continue
            pct, about = Decimal(found.group(1)), _subject(clause)
            if about is not None and 0 < pct <= 100:
                limits.append(Limit(about[0], about[1], pct))
    return limits


def limit_names_fund(limit: Limit, fund_name: str) -> bool:
    """A limit without a name is for every fund; else every word of it is a whole word of the fund's name."""
    if limit.name is None:
        return True
    wanted = [word for word in re.findall(r'\w+', limit.name.casefold()) if word != 'and']
    return bool(wanted) and set(wanted) <= set(re.findall(r'\w+', fund_name.casefold()))
