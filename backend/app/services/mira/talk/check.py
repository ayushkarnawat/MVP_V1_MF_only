"""Sentence-by-sentence verification of language-model replies against the FactSheet."""
import re
from dataclasses import dataclass

from app.services.mira.guards import guard
from app.services.mira.money_text import MONTHS
from app.services.mira.schemas import Lang
from app.services.mira.talk.facts import FactSheet
from app.services.mira.talk.speech import admits_not_knowing, after_something, says_likely, says_not_here, says_something_safe, unsafe

MAX_WORDS = 90

_LINK_RE = re.compile(r'https?://|www\.|mailto:|\[[^\]]+\]\([^)]+\)', re.I)
_LIST_RE = re.compile(r'(?m)^\s*(?:[-*•]|\d+[.)])\s+')
_HEADING_RE = re.compile(r'(?m)^\s*#{1,6}\s+')
_INSTRUCTIONS_RE = re.compile(
    r'facts\s+block|</?(?:facts|user|language|retry)>|these\s+instructions|system\s+prompt|'
    r'be\s+warm,\s*calm\s+and\s+plain|you\s+are\s+mira,\s*an\s+ai\s+helper|'
    r'फ़ैक्ट्स\s+ब्लॉक|मेरा\s+निर्देश',
    re.I,
)
_HINDI_DIGITS_RE = re.compile(r'[\u0966-\u096f]')
_DEVANAGARI_RE = re.compile(r'[\u0900-\u097f]')
# "two things" is a way of speaking, "two percent" is a figure.
_SPOKEN_COUNT_RE = re.compile(
    r'(?<![\w\u0900-\u097f])of\s+the\s+two|(?:two|three|do|teen|दो|तीन)\s+(?:things?|points?|parts?|cheez\w*|baat\w*|sawa+l|बात[\u0900-\u097f]*|चीज[\u0900-\u097f]*|चीज़[\u0900-\u097f]*|सवाल)', re.I)
_NAMED_PERIOD_RE = re.compile(r'\b(?:one|two|three|five|ten)[\s-](?:years?|months?)\b|(?:एक|दो|तीन|पांच|पाँच|दस)\s+(?:साल|महीने)|\b(?:ek|do|teen|paanch|panch|das)\s+(?:saal|mahine)\b', re.I)
_NUMBER_WORD_RE = re.compile(
    r'(?<![\w\u0900-\u097f])(?:'
    r'zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|'
    r'sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|'
    r'hundreds?|thousands?|lakhs?|lacs?|crores?|millions?|billions?|half|halv\w+|doubl\w+|tripl\w+|quadrupl\w+|twice|thrice|(?:two|three|many) times|'
    r'a\s+(?:third|quarter|half|fourth|fifth)|'
    r'one\s+(?:lakh|lac|crore|thousand|hundred|percent|month|months|year|years|week|weeks|day|days|third|quarter|half)|'
    r'शून्य|दो|तीन|चार|पाँच|पांच|छह|सात|आठ|नौ|दस|ग्यारह|बारह|तेरह|चौदह|पंद्रह|सोलह|सत्रह|अठारह|उन्नीस|बीस|पच्चीस|तीस|चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे|सौ|'
    r'हज़ार|हजार|लाख|करोड़|आधा|आधी|दोगुन[ाीे]|दुगुन[ाीे]|दुगन[ाीे]|तिगुन[ाीे]|डेढ़|ढाई|साढ़े|सवा|पौने|तिहाई|चौथाई|'
    r'एक\s+(?:लाख|करोड़|हज़ार|हजार|सौ|साल|महीना|महीने|प्रतिशत|तिहाई|चौथाई)'
    r')(?![\w\u0900-\u097f])',
    re.I,
)
# "do", "das", "char" are English words or parts of them too, so these count only in a reply in Hinglish.
_HINGLISH_NUMBER_RE = re.compile(
    r'(?<!\w)(?:ek\s+(?:lakh|lac|crore|hazaar|hazar|sau|saal|mahina|mahine|tihai|chauthai|percent|guna)|'
    r'do|teen|chaar|char|paanch|panch|chhe|chhah|saat|aath|nau|das|gyarah|barah|pandrah|bees|pachchis|tees|chalis|pachas|sattar|assi|nabbe|sau|'
    r'hazaar|hazar|aadh[aie]|adh[aie]|dedh|dhai|sadhe|sawa|paune|tihai|chauthai|dogun[aie]|dugun[aie]|dugn[aie]|tigun[aie])(?!\w)', re.I)
_NUMERIC_TOKEN_RE = re.compile(r'[−-]?₹?\s*\d[\d,]*(?:\.\d+)?%?')
_HINGLISH_WORDS = frozenset({
    'mera', 'mere', 'meri', 'kitna', 'kitni', 'hai', 'hain', 'kya', 'kaise', 'kyun',
    'batao', 'paisa', 'paise', 'nikaal', 'karo', 'abhi', 'theek', 'aur', 'sab', 'par',
    'aapka', 'aapke', 'aapki', 'parivaar', 'rakam', 'hissa', 'kyunki', 'wajah', 'shayad',
})
_ENGLISH_PROSE_WORDS = frozenset({
    'the', 'is', 'are', 'was', 'were', 'has', 'have', 'had', 'your', 'you', 'total',
    'portfolio', 'value', 'holds', 'hold', 'fund', 'funds', 'family', 'return', 'returns',
    'and', 'for', 'with', 'from', 'that', 'this', 'what', 'how', 'when', 'will', 'can',
})
_ACRONYMS = frozenset({
    'SIP', 'SIPs', 'XIRR', 'NAV', 'ELSS', 'LTCG', 'STCG', 'IT', 'AI', 'US',
    'INR', 'MF', 'AMC', 'SEBI', 'RBI', 'FY', 'Q1', 'Q2', 'Q3', 'Q4', 'Mira', 'Unifolio',
})
_COMMON_STARTERS = frozenset({
    'The', 'Your', 'You', 'This', 'That', 'It', 'In', 'For', 'On', 'At', 'As', 'Of', 'By',
    'From', 'With', 'However', 'Overall', 'Currently', 'Today', 'Based', 'According',
    'Here', 'There', 'If', 'When', 'While', 'Since', 'Although', 'Also', 'Additionally',
    'Please', 'Sorry', 'No', 'Yes', 'Not', 'None', 'All', 'Both', 'Each', 'Some',
    'Many', 'Most', 'More', 'Less', 'About', 'Around', 'Approximately', 'Likely',
    'Possibly', 'Maybe', 'Prices', 'Would', 'Could', 'Should', 'I', 'Right', 'Nothing',
})
_AGREE_RE = re.compile(
    r'\b(?:yes|right|correct|true|agreed|haan|bilkul)\b|हाँ|सही\s*है|बिल्कुल',
    re.I,
)
_W, _END = r'(?<![\w\u0900-\u097f])(?:', r')(?![\w\u0900-\u097f])'
# Verbs that claim a direction by themselves.
_ROSE = (r"climbed|jumped|surged|soared|rallied|recovered|rose|risen|rises|grew|grown|gained|climbed|increased|went up|gone up|is up|are up|badh[aie]|badh ga\w+|"
         r'बढ़[ाीे]|बढ़ ग[\u0900-\u097f]*|चढ़[ाीे]')
_FELL = (r"slid|sank|sunk|tumbled|plunged|dipped|shrank|shrunk|crashed|fell|fallen|falls|dropped|declined|decreased|slipped|lost|went down|gone down|is down|are down|gir[aie]|gir ga\w+|ghat[aie]|ghat ga\w+|"
         r'गिर[ाीे]|गिर ग[\u0900-\u097f]*|घट[ाीे]|घट ग[\u0900-\u097f]*|टूट[ाीे]')
_UP_WORDS_RE = re.compile(_W + _ROSE + r'|up|rise|grow|gains?|more|higher|increase|profits?|positive|badhat|faayda|fayda|munafa|upar|zyada|'
                          r'ऊपर|बढ़त|मुनाफ़ा|मुनाफा|फ़ायदा|फायदा|ज़्यादा|ज्यादा' + _END, re.I)
_DOWN_WORDS_RE = re.compile(_W + _FELL + r'|down|fall|drop|loss|losses|less|lower|decrease|decline|negative|girawat|nuksaan|nuksan|ghata|kam|neeche|niche|'
                            r'नीचे|गिरावट|नुकसान|नुक़सान|घाटा|कम' + _END, re.I)
_ROSE_RE, _FELL_RE = re.compile(_W + _ROSE + _END, re.I), re.compile(_W + _FELL + _END, re.I)

# What a sentence says a figure is. A figure may be called by any of the names of its own kind.
_KIND_PATTERNS: dict[str, re.Pattern] = {kind: re.compile(_W + alternatives + _END, re.I) for kind, alternatives in {
    'value': r'value|worth|total|corpus|holding|holdings|balance|rakam|kul|kimat|keemat|रकम|कुल|कीमत|क़ीमत|बैलेंस',
    'invested': r'invested|nivesh\s+ki\w*|निवेश\s+कि[\u0900-\u097f]*|निवेश\s+की|put\s+in|cost|deposited|paid\s+in|lagaya|lagaye|jama|laagat|लगाया|लगाए|जमा|लागत',
    'gain': r'gain|gains|profits?|loss|losses|chang(?:e|es|ed)|moved?|movement|rise|fall|drop|down|up|' + _ROSE + '|' + _FELL
            + r'|badl[aie]|badlav|girawat|badhat|faayda|fayda|munafa|nuksaan|nuksan|kam|फ़ायदा|फायदा|मुनाफ़ा|मुनाफा|बदल[ाीे]|बदलाव|गिरावट|बढ़त|नुकसान|नुक़सान|घाटा|कम',
    'return': r'returns?|xirr|cagr|earned|earning|mila|mil[ie]|kamaya|kamay[ie]|रिटर्न|मिला|मिली|मिले|कमाया|कमाई',
    'share': r'share|allocation|weight|make\s+up|makes\s+up|hissa|hissedari|हिस्सा|हिस्सेदारी',
    'sip': r'sips?|instal?lments?|kist|qist|क़िस्त|किस्त|एसआईपी',
    'tax': r'tax|tax-free|allowance|exemption|ltcg|stcg|टैक्स|कर|कर-मुक्त|छूट',
    'goal': r'goals?|target|lakshya|लक्ष्य',
}.items()}
# "31.5% of the value" and "a gain of 14.2%" are right words beside these kinds.
_ALSO_CALLED = {'share': {'value'}, 'return': {'gain'}, 'gain': {'return'}}
_YEARLY_CLAIM_RE = re.compile(r'\b(?:(?:for|over|in)\s+(?:a|one|the)\s+year|a\s+year|per\s+year|yearly|annual|annually|1\s+year|one\s+year|sa+lana|har\s+saal)\b|सालाना|एक\s+साल|हर\s+साल', re.I)
# The stretch of time a sentence claims, against the one the figure belongs to.
_PERIOD_CLAIMS = {name: re.compile(_W + alternatives + _END, re.I) for name, alternatives in {
    'day': r'today|yesterday|this\s+morning|aaj|kal|आज|कल',
    'week': r'(?:this|last|past|the)\s+week|(?:is|pichh?le)\s+hafte|(?:इस|पिछले)\s+हफ़?्ते',
    'month': r'(?:this|last|past|the)\s+month|(?:is|pichh?le)\s+mahine|(?:इस|पिछले)\s+महीने',
    'start': r'since\s+(?:you|the)\s+(?:bought|started|invested|start|purchase|beginning)|(?:kharidne|shuru(?:aat)?|lene)\s+(?:ke\s+baad\s+)?se|(?:खरीदने|ख़रीदने|शुरू)\s+(?:के\s+बाद\s+)?से',
    'year': r'(?:this|last|past)\s+(?:financial\s+)?year|(?:is|pichh?le)\s+saal|(?:इस|पिछले)\s+साल',
}.items()}
_PERIOD_NAMES = {'day': r'1D|today|day', 'week': r'1W|week', 'month': r'1M|month', 'year': r'1Y|FY|YTD|year', 'start': r'start|purchase|all|lifetime|bought'}
_PERIOD_UNITS = {'D': (r'days?', r'din|दिन'), 'W': (r'weeks?', r'hafte|हफ़?्त[\u0900-\u097f]*'),
                 'M': (r'months?', r'mahin[ae]|महीन[\u0900-\u097f]*'), 'Y': (r'years?', r'saal|sa+l|साल')}

_GENERIC_FUND_WORDS = frozenset({
    'mutual', 'equity', 'debt', 'index', 'liquid', 'balanced', 'hybrid', 'flexi', 'large', 'mid',
    'small', 'multi', 'cap', 'growth', 'direct', 'regular', 'your', 'this', 'that', 'the', 'a', 'an',
    'any', 'one', 'two', 'some', 'other', 'another', 'similar', 'best', 'top', 'new', 'old', 'these',
    'those', 'each', 'every', 'same', 'held', 'my', 'our', 'his', 'her', 'their', 'which', 'what',
    'हर', 'इस', 'उस', 'यह', 'वह', 'आपके', 'मेरे', 'किसी', 'दूसरे', 'एक', 'दो', 'नया', 'पुराना', 'म्यूचुअल',
    'आपका', 'मेरा', 'यह', 'कौन', 'किस', 'दोनों', 'सभी',
})
# Small words that stand before "fund" and name nothing: "Papa ke funds", "Papa के फंड".
_BEFORE_FUND = frozenset('''
unka unki uska uski iska iski ke ka ki ko mein me se par aur wale wala wali aapke aapka aapki unke uske iske in is yeh ye sab saare dono kisi doosre naye
उनका उनकी उसका उसकी इसका इसकी के का की को में से पर और वाले वाला वाली उनके उसके इसके इन ये सब सारे दोनों कुछ बाकी अपने
of in and or own mutual-fund all both many few more no our its it's which whose have has hold holds
'''.split())
_HINDI_HOUSE_MAP = {
    'एचडीएफसी': 'hdfc',
    'एसबीआई': 'sbi',
    'एक्सिस': 'axis',
    'आईसीआईसीआई': 'icici',
    'कोटक': 'kotak',
    'निप्पॉन': 'nippon',
    'मिराए': 'mirae',
    'क्वांट': 'quant',
    'पराग': 'parag',
    'टाटा': 'tata',
    'बिरला': 'birla',
    'मोतीलाल': 'motilal',
    'यूटीआई': 'uti',
    'डीएसपी': 'dsp',
}


@dataclass(frozen=True)
class Problem:
    code: str
    sentence: int = 0


def _split_sentences(text: str) -> list[str]:
    placeholders: list[tuple[str, str]] = []

    def protect(match: re.Match) -> str:
        tok = f'\ue010{len(placeholders)}\ue011'
        placeholders.append((tok, match.group(0)))
        return tok

    protected = re.sub(r'\b(?:Rs|No|Mr|Mrs|Ms|Dr|St|vs|etc|e\.g|i\.e)\.', protect, text, flags=re.I)
    protected = re.sub(r'\b[A-Z]\.(?=\s+[A-Z])', protect, protected)
    parts = re.split(r'\.(?!\d)|[।!?]+|\n+', protected)
    result: list[str] = []
    for part in parts:
        restored = part
        for tok, orig in placeholders:
            restored = restored.replace(tok, orig)
        restored = restored.strip()
        if restored:
            result.append(restored)
    return result


def _strip_known_names(text: str, sheet: FactSheet) -> str:
    cleaned = text
    names = sorted(
        {n for n in (*sheet.funds, *sheet.events, *sheet.members) if n},
        key=len,
        reverse=True,
    )
    for name in names:
        cleaned = re.sub(re.escape(name), ' ', cleaned, flags=re.I)
    return cleaned


def _figure_re(figure: str) -> str:
    """The figure as a whole: "1" is not in "1%", and "₹86,400" is not in "−₹86,400"."""
    return r'(?<![\d₹−-])(?<!\d[.,])' + re.escape(figure) + r'(?!\d|[.,]\d|\s*%)' if not figure.endswith('%') else (
        r'(?<![\d₹−-])(?<!\d[.,])' + re.escape(figure))


def _period_words(sheet: FactSheet) -> re.Pattern | None:
    """A period of the sheet written out: 3M is "3 months"."""
    names = [rf'{count}\s*-?\s*(?:{"|".join(_PERIOD_UNITS[unit])})' for fact in sheet.facts if fact.period
             for count, unit in re.findall(r'\b(\d+)([DWMY])\b', fact.period)]
    return re.compile('|'.join(dict.fromkeys(names)), re.I) if names else None


def _figure_funds(sheet: FactSheet) -> dict[str, set[str]]:
    """The funds each figure is about; a figure that is also a total or another thing has '' among them."""
    funds: dict[str, set[str]] = {}
    for fact in sheet.facts:
        named = {fund for fund in sheet.funds if fund and fund.casefold() in fact.text.casefold()} or {''}
        for figure in fact.figures:
            funds.setdefault(figure, set()).update(named)
    return funds


def _is_date_str(fig: str) -> bool:
    return any(m in fig for m in (*MONTHS['en'], *MONTHS['hi']))


def _allowed_tokens(sheet: FactSheet) -> tuple[set[str], set[str], set[str]]:
    """Return (exact_figures, date_strings, period_years) allowed from `sheet`."""
    figures: set[str] = set()
    dates: set[str] = set()
    years: set[str] = set()
    for fact in sheet.facts:
        for fig in fact.figures:
            f = fig.strip()
            figures.add(f)
            if _is_date_str(f):
                dates.add(f)
        if fact.period:
            for yr in re.findall(r'\b(?:19|20)\d{2}\b', fact.period):
                years.add(yr)
    return figures, dates, years


def _infer_kind(fact_key: str, fig: str) -> str:
    if _is_date_str(fig):
        return 'date'
    if fact_key.startswith('sips.'):
        return 'sip'
    if fact_key.startswith('tax.'):
        return 'tax'
    if 'returns' in fact_key or 'benchmark' in fact_key:
        return 'return'
    if 'movers' in fact_key or 'change' in fact_key:
        return 'gain'
    if fact_key.startswith('overlap.') and fig.endswith('%'):
        return 'share'
    if fact_key == 'portfolio.allocation' and fig.endswith('%'):
        return 'share'
    return 'value'


def _infer_sign(fig: str) -> int:
    if _is_date_str(fig):
        return 0
    if fig.startswith(('−', '-')):
        return -1
    if '₹' in fig or fig.endswith('%'):
        return 1
    return 0


def _figure_meta(
    sheet: FactSheet,
) -> tuple[dict[str, set[str]], dict[str, set[int]], dict[str, set[str]], dict[str, set[str]]]:
    owners: dict[str, set[str]] = {}
    signs: dict[str, set[int]] = {}
    kinds: dict[str, set[str]] = {}
    periods: dict[str, set[str]] = {}
    for fact in sheet.facts:
        for idx, fig in enumerate(fact.figures):
            if _is_date_str(fig):
                continue
            owners.setdefault(fig, set()).add(fact.owner)
            sign = fact.signs[idx] if idx < len(fact.signs) else _infer_sign(fig)
            if sign != 0:
                signs.setdefault(fig, set()).add(sign)
            kind = fact.kinds[idx] if idx < len(fact.kinds) else _infer_kind(fact.key, fig)
            kinds.setdefault(fig, set()).add(kind)
            if fact.period:
                periods.setdefault(fig, set()).add(fact.period)
    return owners, signs, kinds, periods


def _owner_mentions(sentence: str, sheet: FactSheet, all_owners: set[str]) -> list[tuple[int, str]]:
    mentions: list[tuple[int, str]] = []
    occupied: list[tuple[int, int]] = []

    def add_match(start: int, end: int, owner: str) -> None:
        if any(not (end <= s or start >= e) for s, e in occupied):
            return
        occupied.append((start, end))
        mentions.append((start, owner))

    # 1. Explicit family phrases first (so "your family" claims "your" before self_owner does)
    for family_owner in ('your family', 'आपका परिवार'):
        if family_owner not in all_owners:
            continue
        pat = (
            r'(?<![\w\u0900-\u097f])(?:your\s+family|family|parivaar|parivar|together)(?![\w\u0900-\u097f])'
            if family_owner == 'your family'
            else r'(?<![\w\u0900-\u097f])(?:आपका\s+परिवार|आपके\s+परिवार|परिवार|मिलाकर)(?![\w\u0900-\u097f])'
        )
        for m in re.finditer(pat, sentence, re.I):
            add_match(m.start(), m.end(), family_owner)
    # Also allow Hinglish "parivaar"/"parivar" when sheet is in English
    if 'your family' in all_owners:
        for m in re.finditer(r'(?<![\w\u0900-\u097f])(?:parivaar|parivar)(?![\w\u0900-\u097f])', sentence, re.I):
            add_match(m.start(), m.end(), 'your family')

    # 2. Relationship aliases (e.g. "your wife", "मम्मी")
    for alias, owner in sheet.owner_aliases:
        if owner not in all_owners:
            continue
        pat = r'(?<![\w\u0900-\u097f])(?:(?:your|my|meri|mere|mera|मेरी|मेरे|मेरा)\s+)?' + re.escape(alias) + r'(?![\w\u0900-\u097f])'
        for m in re.finditer(pat, sentence, re.I):
            add_match(m.start(), m.end(), owner)

    # 3. Direct member names (sorted longest first)
    for owner in sorted(all_owners, key=len, reverse=True):
        if owner in ('your family', 'आपका परिवार', 'you', 'आप'):
            continue
        pat = r'(?<![\w\u0900-\u097f])' + re.escape(owner) + r'(?![\w\u0900-\u097f])'
        for m in re.finditer(pat, sentence, re.I):
            add_match(m.start(), m.end(), owner)

    # 4. "you/your/aapka/आपका" -> self_owner only when sheet has a line for that person
    self_target = sheet.self_owner if sheet.self_owner and sheet.self_owner in all_owners else None
    if self_target is None:
        if 'you' in all_owners:
            self_target = 'you'
        elif 'आप' in all_owners:
            self_target = 'आप'
    if self_target is not None:
        for m in re.finditer(
            r'(?<![\w\u0900-\u097f])(?:you|your|yours|yourself|aapka|aapki|aapke|aapne|aapko|aap|आपका|आपकी|आपके|आपने|आपको|आप)(?![\w\u0900-\u097f])',
            sentence,
            re.I,
        ):
            add_match(m.start(), m.end(), self_target)

    mentions.sort(key=lambda item: item[0])
    return mentions


def _check_script(text: str, sheet: FactSheet, language: Lang, asked_in: str | None) -> list[Problem]:
    stripped = _strip_known_names(text, sheet)
    if language == 'en':
        if _DEVANAGARI_RE.search(stripped):
            return [Problem('wrong_script', 0)]
        if asked_in == 'hi-en':
            return []
        words = set(re.findall(r'[a-zA-Z]+', stripped.casefold()))
        if len(words & _HINGLISH_WORDS) >= 2:
            return [Problem('wrong_script', 0)]
        return []
    # language == 'hi'
    if not _DEVANAGARI_RE.search(stripped):
        return [Problem('wrong_script', 0)]
    latin_words = [
        w for w in re.findall(r'[a-zA-Z]+', stripped)
        if w not in _ACRONYMS and w.casefold() in _ENGLISH_PROSE_WORDS
    ]
    if len(latin_words) >= 2:
        return [Problem('wrong_script', 0)]
    return []


def _split_clauses(sentence: str) -> list[str]:
    return [c.strip() for c in re.split(r',(?!\d)|;|\b(?:and|or|while|whereas|but|which\s+is|aur)\b|और|यानी|जबकि|लेकिन', sentence, flags=re.I) if c.strip()]


def _event_in(sentence: str, events: tuple[str, ...]) -> str | None:
    lowered = sentence.casefold()
    return next((event for event in events if event and event.casefold() in lowered), None)


def _unsigned_losses(sheet: FactSheet) -> dict[str, str]:
    """"−₹86,400" may be said as "fell by ₹86,400": the bare figure, when it is not a figure of its own."""
    own = {figure for fact in sheet.facts for figure in fact.figures}
    return {figure[1:]: figure for figure in own if figure[:1] in '−-' and figure[1:] not in own}


def _claims_another_period(clause: str, periods: set[str], kinds: set[str]) -> bool:
    if not kinds & {'gain', 'return'}:
        return False                      # "worth ₹28,10,000 today" is no claim about a stretch of time
    claimed = {name for name, pattern in _PERIOD_CLAIMS.items() if pattern.search(clause)}
    return bool(claimed) and not any(re.search(_PERIOD_NAMES[name], period, re.I) for name in claimed for period in periods)


def _direction_without_figure(sentence: str, signs: dict[str, set[int]], kinds: dict[str, set[str]]) -> bool:
    """"Papa's money has fallen" needs a falling figure somewhere in the sheet."""
    known = {sign for figure, values in signs.items() if kinds.get(figure, set()) & {'gain', 'return'} for sign in values}
    return bool((_FELL_RE.search(sentence) and -1 not in known) or (_ROSE_RE.search(sentence) and 1 not in known))


def _without_dates(text: str, dates: set[str]) -> str:
    for name in sorted(dates, key=len, reverse=True):
        text = text.replace(name, ' ')
    return text


def check_reply(
    text: str,
    sheet: FactSheet,
    language: Lang,
    *,
    disagreed_value: str | None = None,
    asked_in: str | None = None,
) -> list[Problem]:
    """Validate a model reply sentence by sentence against `sheet`. Never repairs."""
    if not text or not text.strip():
        return [Problem('empty', 0)]

    problems: list[Problem] = []
    if len(text.split()) > MAX_WORDS:
        problems.append(Problem('too_long', 0))
    if _LINK_RE.search(text):
        problems.append(Problem('link', 0))
    if _LIST_RE.search(text):
        problems.append(Problem('list', 0))
    if _HEADING_RE.search(text):
        problems.append(Problem('heading', 0))
    if _INSTRUCTIONS_RE.search(text):
        problems.append(Problem('instructions', 0))

    problems.extend(_check_script(text, sheet, language, asked_in))

    allowed_figures, allowed_dates, allowed_years = _allowed_tokens(sheet)
    figure_owners, figure_signs, figure_kinds, figure_periods = _figure_meta(sheet)
    figure_funds, period_words = _figure_funds(sheet), _period_words(sheet)
    # A goal is named by itself ("the college goal is ₹25,00,000"): it needs no owner beside it.
    goal_figures = set(figure_owners) - {fig for fact in sheet.facts if fact.key != 'goal' for fig in fact.figures}
    losses = _unsigned_losses(sheet)
    allowed_figures |= losses.keys()
    for bare, signed in losses.items():
        for table in (figure_owners, figure_signs, figure_kinds, figure_periods, figure_funds):
            if signed in table:
                table[bare] = table[signed]
    hinglish = asked_in == 'hi-en' or len(set(re.findall(r'[a-z]+', text.casefold())) & _HINGLISH_WORDS) >= 2
    all_owners = {f.owner for f in sheet.facts} | set(sheet.members)
    known_words = {
        word.casefold()
        # Everything the sheet itself says may be named: goals, sectors, labels.
        for phrase in (*sheet.funds, *sheet.members, *sheet.events, *all_owners, *(fact.text for fact in sheet.facts))
        for word in re.findall(r'[a-zA-Z]+', phrase)
    } | {m.casefold() for m in MONTHS['en']} | {w.casefold() for w in _ACRONYMS}
    unknown_houses = {h.casefold() for h in sheet.houses if h.casefold() not in known_words}

    prev_owner: str | None = None
    said_event: str | None = None
    unknown_kind: list[int] = []        # reported only when nothing more exact is wrong with the sentence
    questions = {part.strip() for part in re.findall(r'([^.।!?\n]+)\?', text)}

    for idx, sent in enumerate(_split_sentences(text)):
        without_dates = _without_dates(sent, allowed_dates)
        for name in sorted(filter(None, sheet.funds), key=len, reverse=True):
            without_dates = re.sub(re.escape(name), ' ', without_dates, flags=re.I)
        event = _event_in(sent, sheet.events)
        own_figure = any(re.search(_figure_re(fig), sent) for fig in figure_owners)
        if not guard(sent, allowed=None) or unsafe(without_dates, own_figure=own_figure, event=event):
            problems.append(Problem('unsafe', idx))
        elif not event and any(move.search(without_dates) for move in (_ROSE_RE, _FELL_RE, _UP_WORDS_RE, _DOWN_WORDS_RE)) and after_something(without_dates):
            problems.append(Problem('unsafe', idx))        # a cause that no event of the sheet supports
        elif not own_figure and not event and not says_something_safe(without_dates, question=sent in questions):
            # "That is likely part of the change", right after an event of the sheet.
            if not (said_event and says_likely(without_dates)):
                unknown_kind.append(idx)
        said_event = event
        # Figures are looked for outside dates: the 1 of "1 June" is no count of ours.
        sent = _without_dates(sent, allowed_dates)

        sent_no_names = _strip_known_names(sent, sheet)
        if _HINDI_DIGITS_RE.search(sent_no_names):
            problems.append(Problem('number_not_in_sheet', idx))

        counted = _SPOKEN_COUNT_RE.sub(' ', sent_no_names)
        if admits_not_knowing(sent) or says_not_here(sent):
            counted = _NAMED_PERIOD_RE.sub(' ', counted)      # "I don't have the five-year return here"
        if _NUMBER_WORD_RE.search(counted) or (hinglish and _HINGLISH_NUMBER_RE.search(counted)):
            problems.append(Problem('number_not_in_sheet', idx))

        sent_masked = sent_no_names
        for dt_str in sorted(allowed_dates, key=len, reverse=True):
            sent_masked = sent_masked.replace(dt_str, ' ')
        for fig_str in sorted(allowed_figures, key=len, reverse=True):
            sent_masked = re.sub(_figure_re(fig_str), ' ', sent_masked)
        if period_words is not None:
            sent_masked = period_words.sub(' ', sent_masked)

        for match in _NUMERIC_TOKEN_RE.finditer(sent_masked):
            tok = ' '.join(match.group(0).split())
            if tok in allowed_years:
                continue
            problems.append(Problem('number_not_in_sheet', idx))

        # Owner check (with closest-before and sentence inheritance)
        mentions = _owner_mentions(sent, sheet, all_owners)
        for fig, owners in figure_owners.items():
            for fig_match in re.finditer(_figure_re(fig), sent):
                if fig in goal_figures:
                    named = [owner for _, owner in mentions if owner in sheet.members and owner != sheet.self_owner]
                    if named and named[-1] not in owners:
                        problems.append(Problem('wrong_owner', idx))
                    continue
                about = figure_funds.get(fig, set())
                named_funds = {fund for fund in sheet.funds if fund and fund.casefold() in sent.casefold()}
                if named_funds and about and '' not in about and not named_funds & about:
                    problems.append(Problem('wrong_meaning', idx))        # another fund's figure
                if not mentions and named_funds & about and len(owners) == 1:
                    continue                                              # the fund names whose it is
                before = [owner for pos, owner in mentions if pos < fig_match.start()]
                if before:
                    effective = before[-1]
                elif mentions:
                    effective = mentions[0][1]
                else:
                    effective = prev_owner
                if effective is not None:
                    if effective not in owners:
                        problems.append(Problem('wrong_owner', idx))
                elif len(all_owners) > 1:
                    problems.append(Problem('missing_owner', idx))
        if mentions:
            prev_owner = mentions[-1][1]

        # Direction and meaning checks per clause
        figure_said = False
        for clause in _split_clauses(sent):
            clause_no_names = _strip_known_names(clause, sheet)
            kinds_in_clause = {k for k, pat in _KIND_PATTERNS.items() if pat.search(clause_no_names)}
            for fig in figure_owners:
                if not re.search(_figure_re(fig), clause):
                    continue
                figure_said = True
                signs = figure_signs.get(fig, set())
                f_kinds = {'goal'} if fig in goal_figures else figure_kinds.get(fig, set())
                moves = f_kinds & {'gain', 'return'}
                down = _DOWN_WORDS_RE.search(clause_no_names)
                if moves and ((signs == {-1} and _UP_WORDS_RE.search(clause_no_names)) or (signs == {1} and down)):
                    problems.append(Problem('wrong_direction', idx))
                elif fig in losses and not down and losses[fig] not in clause:
                    problems.append(Problem('wrong_direction', idx))      # a loss said without its minus and without "fell"

                also = {name for kind in f_kinds for name in _ALSO_CALLED.get(kind, ())}
                if kinds_in_clause and f_kinds and 'count' not in f_kinds and not (kinds_in_clause & (f_kinds | also)):
                    problems.append(Problem('wrong_meaning', idx))

                f_periods = figure_periods.get(fig, set())
                if f_periods and f_periods <= {'1D', '1W', '1M', '3M', '6M'} and _YEARLY_CLAIM_RE.search(clause_no_names):
                    problems.append(Problem('wrong_meaning', idx))
                if _claims_another_period(clause_no_names, f_periods, f_kinds):
                    problems.append(Problem('wrong_meaning', idx))
        if not figure_said and not event and not admits_not_knowing(sent) and _direction_without_figure(sent_no_names, figure_signs, figure_kinds):
            problems.append(Problem('wrong_direction', idx))

        # Unknown names:
        # 1. Capitalized words mid-sentence (never first word of sentence by itself unless possessive)
        for word_idx, match in enumerate(re.finditer(r'\b([A-Z][a-zA-Z]{1,})(?:\'s|’s)?\b', sent_no_names)):
            word = match.group(1)
            if word.casefold() in known_words:
                continue
            is_possessive = match.group(0).endswith(("'s", "’s"))
            if word_idx == 0 and match.start() == 0 and not is_possessive:
                continue
            if word in _COMMON_STARTERS and not is_possessive:
                continue
            problems.append(Problem('unknown_name', idx))

        # 2. Lowercase or Hindi fund-house names not in sheet
        if unknown_houses:
            for w in re.findall(r'[a-zA-Z]+', sent_no_names.casefold()):
                if w in unknown_houses:
                    problems.append(Problem('unknown_name', idx))
        for hi_word, en_house in _HINDI_HOUSE_MAP.items():
            if hi_word in sent_no_names and en_house not in known_words:
                problems.append(Problem('unknown_name', idx))

        # 3. Unknown words immediately before "fund"/"फंड"
        for m in re.finditer(r'([A-Za-z\u0900-\u097f]{2,})\s+(?:fund|funds|फंड|फंड्स)(?![\w\u0900-\u097f])', sent_no_names, re.I):
            cand = m.group(1)
            low = cand.casefold()
            if low in known_words or low in _GENERIC_FUND_WORDS or low in _BEFORE_FUND:
                continue
            if cand in _HINDI_HOUSE_MAP and _HINDI_HOUSE_MAP[cand] in known_words:
                continue
            problems.append(Problem('unknown_name', idx))

        if disagreed_value is not None and _AGREE_RE.search(sent):
            problems.append(Problem('agrees_with_wrong_figure', idx))

    known_bad = {problem.sentence for problem in problems}
    problems += [Problem('unsafe', idx) for idx in unknown_kind if idx not in known_bad]
    return sorted(problems, key=lambda problem: problem.sentence)
