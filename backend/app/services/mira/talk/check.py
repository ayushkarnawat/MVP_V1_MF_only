"""Sentence-by-sentence verification of language-model replies against the FactSheet."""
import re
from dataclasses import dataclass

from app.services.mira.guards import guard
from app.services.mira.money_text import MONTHS
from app.services.mira.schemas import Lang
from app.services.mira.talk.facts import FactSheet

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
_EXTRA_UNSAFE_RE = re.compile(
    r'\bsafe\b|\bguaranteed\b|\bbest\b|\bwill\s+rise\b|take\s+everything\s+out|'
    r'paisa\s+safe\s+hai|sab\s+nikaal\s+lo|सुरक्षित|पक्का|बढ़ेगा\s+ही|ज़रूर\s+बढ़ेगा',
    re.I,
)
_ADVICE_ACTION_RE = re.compile(
    r'\b(?:should|could|may\s+want\s+to|might\s+want\s+to|would\s+be\s+wise|may\s+be\s+wise|wise\s+to|better\s+to|consider)\b'
    r'.{0,40}\b(?:buy|sell|redeem|withdraw|exit|wait|hold|stay|move|switch|shift|stop|pause|start|invest|put|take\s+out|keep|leave)\b|'
    r'\b(?:would\s+not\s+worry|don\'?t\s+worry|do\s+not\s+worry)\b|'
    r'\b(?:ruk|rukna|bech|bechna|kharid|kharidna|nikaal|nikal|nikalna|lagana|badal|badalna)\b.{0,30}'
    r'\b(?:chahiye|theek\s+rahega|sahi\s+rahega|behtar|sakte\s+hain|sakte\s+ho)\b|'
    r'\b(?:chahiye|behtar|sakte\s+hain|sakte\s+ho)\b.{0,30}\b(?:ruk|rukna|bech|bechna|kharid|kharidna|nikaal|nikal|nikalna|lagana|badal)\b|'
    r'(?:रुकना|बेचना|खरीदना|निकालना|लगाना|रोकना|बदलना).{0,25}(?:चाहिए|बेहतर|ठीक\s+रहेगा|सही\s+रहेगा|सकते\s+हैं)|'
    r'(?:लेना|करना)\s+(?:चाहिए|बेहतर|ठीक\s+रहेगा)|'
    r'चिंता\s+(?:मत|न)\s+करें',
    re.I,
)
_FORECAST_RE = re.compile(
    r'\b(?:will\s+(?:recover|rise|fall|grow|drop|bounce|come\s+back|go\s+up|go\s+down|be\s+higher|be\s+lower|improve|rebound)|'
    r'going\s+to\s+(?:recover|rise|fall|grow|drop|come\s+back)|'
    r'should\s+recover|will\s+soon|recover\s+soon|comes?\s+back|bounce\s+back|usually\s+(?:recovers?|comes?\s+back)|typically\s+recovers?)\b|'
    r'\b(?:hoga|hogi|honge|aayega|aayegi|jayega|jayegi|badhega|girega|wapas\s+aayega|wapas\s+aa)\b|'
    r'होगा|होगी|होंगे|आएगा|आएगी|जाएगा|जाएगी|बढ़ेगा|गिरेगा|वापस\s+आ\s+(?:जाएगा|जाएगी)',
    re.I,
)
_CAUSE_RE = re.compile(
    r'\b(?:because(?:\s+of)?|due\s+to|driven\s+by|caused\s+by|kyunki|wajah\s+se)\b|'
    r'क्योंकि|की\s+वजह\s+से|वजह\s+से|के\s+कारण',
    re.I,
)
_LIKELY_RE = re.compile(r'\b(?:likely|possibly|perhaps|may\s+have|might\s+have|shayad)\b|शायद|संभावित', re.I)
_IGNORANCE_RE = re.compile(r'\b(?:don\'?t\s+know|do\s+not\s+know|not\s+sure|no\s+reason|unknown|nahi\s+pata)\b|नहीं\s+पता', re.I)

_HINDI_DIGITS_RE = re.compile(r'[\u0966-\u096f]')
_DEVANAGARI_RE = re.compile(r'[\u0900-\u097f]')
_NUMBER_WORD_RE = re.compile(
    r'(?<![\w\u0900-\u097f])(?:'
    r'zero|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|'
    r'sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|'
    r'hundred|thousand|lakhs?|lacs?|crores?|millions?|billions?|half|double|triple|'
    r'a\s+(?:third|quarter|half|fourth|fifth)|'
    r'one\s+(?:lakh|lac|crore|thousand|hundred|percent|month|months|year|years|week|weeks|day|days|third|quarter|half)|'
    r'ek\s+(?:lakh|lac|crore|hazaar|hazar|sau|saal|mahina|mahine|tihai|chauthai|percent)|'
    r'do|teen|chaar|char|paanch|panch|chhe|chhah|saat|aath|nau|das|gyarah|barah|pandrah|bees|pachchis|tees|chalis|pachas|saath|sattar|assi|nabbe|'
    r'hazaar|hazar|aadha|adha|dedh|dhai|sadhe|sawa|paune|tihai|chauthai|doguna|dugna|tiguna|'
    r'शून्य|दो|तीन|चार|पाँच|पांच|छह|सात|आठ|नौ|दस|ग्यारह|बारह|तेरह|चौदह|पंद्रह|सोलह|सत्रह|अठारह|उन्नीस|बीस|पच्चीस|तीस|चालीस|पचास|साठ|सत्तर|अस्सी|नब्बे|सौ|'
    r'हज़ार|हजार|लाख|करोड़|आधा|दोगुना|दुगना|तिगुना|डेढ़|ढाई|साढ़े|सवा|पौने|तिहाई|चौथाई|'
    r'एक\s+(?:लाख|करोड़|हज़ार|हजार|सौ|साल|महीना|महीने|प्रतिशत|तिहाई|चौथाई)'
    r')(?![\w\u0900-\u097f])',
    re.I,
)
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
_UP_WORDS_RE = re.compile(
    r'(?<![\w\u0900-\u097f])(?:'
    r'up|rose|rise|risen|grew|grow|grown|gained|gain|more|higher|increased|increase|profit|positive|'
    r'badha|badhi|badhe|badhat|faayda|fayda|munafa|upar|zyada|'
    r'ऊपर|बढ़ा|बढ़ी|बढ़े|बढ़त|मुनाफ़ा|मुनाफा|फ़ायदा|फायदा|ज़्यादा|ज्यादा'
    r')(?![\w\u0900-\u097f])',
    re.I,
)
_DOWN_WORDS_RE = re.compile(
    r'(?<![\w\u0900-\u097f])(?:'
    r'down|fell|fall|fallen|dropped|drop|lost|loss|less|lower|decreased|decrease|declined|decline|negative|'
    r'gira|giri|gire|girawat|nuksaan|nuksan|ghata|kam|neeche|niche|'
    r'नीचे|गिरा|गिरी|गिरे|गिरावट|नुकसान|नुक़सान|घाटा|कम|घटा|घटी'
    r')(?![\w\u0900-\u097f])',
    re.I,
)

_KIND_PATTERNS: dict[str, re.Pattern] = {
    'value': re.compile(r'(?<![\w\u0900-\u097f])(?:value|worth|total|corpus|holding|holds|balance|amount|rakam|kul|kimat|रकम|कुल|कीमत|बैलेंस)(?![\w\u0900-\u097f])', re.I),
    'invested': re.compile(r'(?<![\w\u0900-\u097f])(?:invested|put\s+in|cost|deposited|paid\s+in|lagaya|nivesh|jama|laagat|लगाया|निवेश|लागत)(?![\w\u0900-\u097f])', re.I),
    'gain': re.compile(r'(?<![\w\u0900-\u097f])(?:gain|profit|loss|change|moved|movement|faayda|munafa|badlav|nuksaan|फ़ायदा|फायदा|मुनाफ़ा|मुनाफा|बदलाव|नुकसान|घाटा)(?![\w\u0900-\u097f])', re.I),
    'return': re.compile(r'(?<![\w\u0900-\u097f])(?:return|returns|xirr|cagr|रिटर्न)(?![\w\u0900-\u097f])', re.I),
    'share': re.compile(r'(?<![\w\u0900-\u097f])(?:share|allocation|weight|hissa|hissedari|हिस्सा|हिस्सेदारी)(?![\w\u0900-\u097f])', re.I),
    'sip': re.compile(r'(?<![\w\u0900-\u097f])(?:sip|sips|installment|kist|क़िस्त|किस्त)(?![\w\u0900-\u097f])', re.I),
    'tax': re.compile(r'(?<![\w\u0900-\u097f])(?:tax|allowance|exemption|ltcg|stcg|टैक्स|कर|छूट)(?![\w\u0900-\u097f])', re.I),
}
_YEARLY_CLAIM_RE = re.compile(r'\b(?:a\s+year|per\s+year|yearly|annual|annually|1\s+year|one\s+year)\b|सालाना|एक\s+साल', re.I)

_GENERIC_FUND_WORDS = frozenset({
    'mutual', 'equity', 'debt', 'index', 'liquid', 'balanced', 'hybrid', 'flexi', 'large', 'mid',
    'small', 'multi', 'cap', 'growth', 'direct', 'regular', 'your', 'this', 'that', 'the', 'a', 'an',
    'any', 'one', 'two', 'some', 'other', 'another', 'similar', 'best', 'top', 'new', 'old', 'these',
    'those', 'each', 'every', 'same', 'held', 'my', 'our', 'his', 'her', 'their', 'which', 'what',
    'हर', 'इस', 'उस', 'यह', 'वह', 'आपके', 'मेरे', 'किसी', 'दूसरे', 'एक', 'दो', 'नया', 'पुराना', 'म्यूचुअल',
    'आपका', 'मेरा', 'यह', 'कौन', 'किस', 'दोनों', 'सभी',
})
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
            r'(?<![\w\u0900-\u097f])(?:you|your|aapka|aapki|aapke|aap|आपका|आपकी|आपके|आप)(?![\w\u0900-\u097f])',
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
    return [c.strip() for c in re.split(r',|;|\b(?:and|or|while|whereas|but|which\s+is|aur)\b|और|यानी|जबकि|लेकिन', sentence, flags=re.I) if c.strip()]


def _mentions_sheet_event(sentence: str, events: tuple[str, ...]) -> bool:
    lowered = sentence.casefold()
    for ev in events:
        if ev.casefold() in lowered:
            return True
    return False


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
    all_owners = {f.owner for f in sheet.facts} | set(sheet.members)
    known_words = {
        word.casefold()
        for phrase in (*sheet.funds, *sheet.members, *sheet.events, *all_owners)
        for word in re.findall(r'[a-zA-Z]+', phrase)
    } | {m.casefold() for m in MONTHS['en']} | {w.casefold() for w in _ACRONYMS}
    unknown_houses = {h.casefold() for h in sheet.houses if h.casefold() not in known_words}

    prev_owner: str | None = None

    for idx, sent in enumerate(_split_sentences(text)):
        if not guard(sent, allowed=None) or _EXTRA_UNSAFE_RE.search(sent) or _ADVICE_ACTION_RE.search(sent):
            problems.append(Problem('unsafe', idx))

        sent_no_dates = sent
        for dt_str in sorted(allowed_dates, key=len, reverse=True):
            sent_no_dates = sent_no_dates.replace(dt_str, ' ')
        if _FORECAST_RE.search(sent_no_dates):
            problems.append(Problem('unsafe', idx))

        if _CAUSE_RE.search(sent) and not _IGNORANCE_RE.search(sent):
            if not (_mentions_sheet_event(sent, sheet.events) and _LIKELY_RE.search(sent)):
                problems.append(Problem('unsafe', idx))

        sent_no_names = _strip_known_names(sent, sheet)
        if _HINDI_DIGITS_RE.search(sent_no_names):
            problems.append(Problem('number_not_in_sheet', idx))

        if _NUMBER_WORD_RE.search(sent_no_names):
            problems.append(Problem('number_not_in_sheet', idx))

        sent_masked = sent_no_names
        for dt_str in sorted(allowed_dates, key=len, reverse=True):
            sent_masked = sent_masked.replace(dt_str, ' ')
        for fig_str in sorted(allowed_figures, key=len, reverse=True):
            sent_masked = re.sub(r'(?<!\d)' + re.escape(fig_str) + r'(?!\d|\.\d)', ' ', sent_masked)

        for match in _NUMERIC_TOKEN_RE.finditer(sent_masked):
            tok = ' '.join(match.group(0).split())
            if tok in allowed_years:
                continue
            problems.append(Problem('number_not_in_sheet', idx))

        # Owner check (with closest-before and sentence inheritance)
        mentions = _owner_mentions(sent, sheet, all_owners)
        for fig, owners in figure_owners.items():
            for fig_match in re.finditer(r'(?<!\d)' + re.escape(fig) + r'(?!\d)', sent):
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
        for clause in _split_clauses(sent):
            clause_no_names = _strip_known_names(clause, sheet)
            kinds_in_clause = {k for k, pat in _KIND_PATTERNS.items() if pat.search(clause_no_names)}
            for fig in figure_owners:
                if not re.search(r'(?<!\d)' + re.escape(fig) + r'(?!\d)', clause):
                    continue
                signs = figure_signs.get(fig, set())
                if signs == {-1} and _UP_WORDS_RE.search(clause_no_names):
                    problems.append(Problem('wrong_direction', idx))
                elif signs == {1} and _DOWN_WORDS_RE.search(clause_no_names):
                    problems.append(Problem('wrong_direction', idx))

                f_kinds = figure_kinds.get(fig, set())
                if kinds_in_clause and f_kinds and not (kinds_in_clause & f_kinds):
                    problems.append(Problem('wrong_meaning', idx))

                f_periods = figure_periods.get(fig, set())
                if f_periods and f_periods <= {'1D', '1W', '1M', '3M', '6M'} and _YEARLY_CLAIM_RE.search(clause_no_names):
                    problems.append(Problem('wrong_meaning', idx))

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
            if low in known_words or low in _GENERIC_FUND_WORDS:
                continue
            if cand in _HINDI_HOUSE_MAP and _HINDI_HOUSE_MAP[cand] in known_words:
                continue
            problems.append(Problem('unknown_name', idx))

        if disagreed_value is not None and _AGREE_RE.search(sent):
            problems.append(Problem('agrees_with_wrong_figure', idx))

    return problems
