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
_HINDI_DIGITS_RE = re.compile(r'[\u0966-\u096f]')
_DEVANAGARI_RE = re.compile(r'[\u0900-\u097f]')
_NUMBER_WORD_RE = re.compile(
    r'(?<![\w\u0900-\u097f])(?:'
    r'two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|'
    r'sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|'
    r'hundred|thousand|lakhs?|lacs?|crores?|millions?|billions?|half|double|triple|'
    r'one\s+(?:lakh|lac|crore|thousand|hundred|percent|month|year)|'
    r'दो|तीन|चार|पाँच|पांच|छह|सात|आठ|नौ|दस|ग्यारह|बारह|पंद्रह|बीस|पच्चीस|तीस|चालीस|पचास|सौ|'
    r'हज़ार|हजार|लाख|करोड़|आधा|दोगुना|तिगुना|डेढ़|ढाई|'
    r'एक\s+(?:लाख|करोड़|हज़ार|हजार|सौ|साल|महीना|महीने|प्रतिशत)'
    r')(?![\w\u0900-\u097f])',
    re.I,
)
_NUMERIC_TOKEN_RE = re.compile(r'[−-]?₹?\s*\d[\d,]*(?:\.\d+)?%?')
_HINGLISH_WORDS = frozenset({
    'mera', 'mere', 'meri', 'kitna', 'kitni', 'hai', 'hain', 'kya', 'kaise', 'kyun',
    'batao', 'paisa', 'paise', 'nikaal', 'karo', 'abhi', 'theek', 'aur', 'sab', 'par',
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
    'Possibly', 'Maybe', 'Prices', 'Would', 'Could', 'Should', 'I',
})
_AGREE_RE = re.compile(
    r'\b(?:yes|right|correct|true|agreed|haan|bilkul)\b|हाँ|सही\s*है|बिल्कुल',
    re.I,
)


@dataclass(frozen=True)
class Problem:
    code: str
    sentence: int = 0


def _split_sentences(text: str) -> list[str]:
    parts = re.split(r'(?<!\d)\.(?!\d)|[।!?]+|\n+', text)
    return [part.strip() for part in parts if part.strip()]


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


def _allowed_tokens(sheet: FactSheet, language: Lang) -> tuple[set[str], set[str]]:
    """Return (exact_figure_tokens, date_strings) allowed from `sheet`."""
    tokens: set[str] = set()
    dates: set[str] = set()
    for fact in sheet.facts:
        for fig in fact.figures:
            tokens.add(fig.strip())
            if any(m in fig for m in (*MONTHS['en'], *MONTHS['hi'])):
                dates.add(fig.strip())
        if fact.as_of is not None:
            tokens.add(str(fact.as_of.year))
        cleaned_fact = _strip_known_names(fact.text, sheet)
        for match in _NUMERIC_TOKEN_RE.finditer(cleaned_fact):
            tok = ' '.join(match.group(0).split())
            tokens.add(tok)
    return tokens, dates


def _figure_owners(sheet: FactSheet) -> dict[str, set[str]]:
    owners: dict[str, set[str]] = {}
    for fact in sheet.facts:
        for fig in fact.figures:
            if any(m in fig for m in (*MONTHS['en'], *MONTHS['hi'])):
                continue
            owners.setdefault(fig, set()).add(fact.owner)
    return owners


def _named_owners(sentence: str, all_owners: set[str]) -> set[str]:
    found: set[str] = set()
    lowered = sentence.casefold()
    for owner in all_owners:
        if owner == 'your family':
            if 'your family' in lowered or re.search(r'\bfamily\b', lowered):
                found.add(owner)
        elif owner == 'आपका परिवार':
            if 'परिवार' in sentence:
                found.add(owner)
        elif owner == 'you':
            if re.search(r'\b(?:you|your)\b', lowered):
                found.add(owner)
        elif owner == 'आप':
            if 'आप' in sentence:
                found.add(owner)
        elif re.search(r'(?<!\w)' + re.escape(owner) + r'(?!\w)', sentence, re.I):
            found.add(owner)
    return found


def _check_script(text: str, sheet: FactSheet, language: Lang) -> list[Problem]:
    stripped = _strip_known_names(text, sheet)
    if language == 'en':
        if _DEVANAGARI_RE.search(stripped):
            return [Problem('wrong_script', 0)]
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


def check_reply(
    text: str,
    sheet: FactSheet,
    language: Lang,
    *,
    disagreed_value: str | None = None,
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

    problems.extend(_check_script(text, sheet, language))

    allowed_tokens, allowed_dates = _allowed_tokens(sheet, language)
    figure_owners = _figure_owners(sheet)
    all_owners = {f.owner for f in sheet.facts} | set(sheet.members)
    known_words = {
        word.casefold()
        for phrase in (*sheet.funds, *sheet.members, *sheet.events, *all_owners)
        for word in re.findall(r'[a-zA-Z]+', phrase)
    } | {m.casefold() for m in MONTHS['en']} | {w.casefold() for w in _ACRONYMS}

    for idx, sent in enumerate(_split_sentences(text)):
        if not guard(sent, allowed=None) or _EXTRA_UNSAFE_RE.search(sent):
            problems.append(Problem('unsafe', idx))

        if _HINDI_DIGITS_RE.search(sent):
            problems.append(Problem('number_not_in_sheet', idx))

        sent_no_names = _strip_known_names(sent, sheet)
        if _NUMBER_WORD_RE.search(sent_no_names):
            problems.append(Problem('number_not_in_sheet', idx))

        sent_masked = sent_no_names
        for dt_str in allowed_dates:
            sent_masked = sent_masked.replace(dt_str, ' ')

        for match in _NUMERIC_TOKEN_RE.finditer(sent_masked):
            tok = ' '.join(match.group(0).split())
            if tok not in allowed_tokens:
                problems.append(Problem('number_not_in_sheet', idx))

        named = _named_owners(sent, all_owners)
        for fig, owners in figure_owners.items():
            if re.search(r'(?<!\d)' + re.escape(fig) + r'(?!\d)', sent):
                if named:
                    if not (named & owners):
                        problems.append(Problem('wrong_owner', idx))
                elif len(owners) > 1:
                    problems.append(Problem('missing_owner', idx))

        # Unknown proper names (capitalized words not in sheet, months, acronyms, or common starters).
        for word_idx, match in enumerate(re.finditer(r'\b([A-Z][a-zA-Z]{1,})(?:\'s|’s)?\b', sent_no_names)):
            word = match.group(1)
            if word.casefold() in known_words:
                continue
            if word_idx == 0 and match.start() == 0 and word in _COMMON_STARTERS:
                continue
            if word in _COMMON_STARTERS and not match.group(0).endswith(("'s", "’s")):
                continue
            problems.append(Problem('unknown_name', idx))

        if disagreed_value is not None and _AGREE_RE.search(sent):
            problems.append(Problem('agrees_with_wrong_figure', idx))

    return problems
