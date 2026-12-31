"""Rule-based parser for 'just say it' job requests, plus shared recipe helpers."""
from __future__ import annotations

import hashlib
import json
import re
from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import HouseholdMember
from app.services.dashboard.member_details import require_member
from app.services.import_.preview_store import serialize
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft
from app.services.mira.resolve import find_funds, read_amounts, read_periods
from app.services.mira.skills.shared import line
from app.services.mira.templates.doing import TEXTS

_IST = ZoneInfo('Asia/Kolkata')

_PAN_RE = re.compile(r'(?<![A-Za-z0-9])[A-Za-z](?:\s*[A-Za-z]){4}\s*(?:\d\s*){4}[A-Za-z](?![A-Za-z0-9])')

_HINDI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_NUMBER_WORDS: dict[str, str] = {
    'one': '1', 'ek': '1', 'एक': '1',
    'two': '2', 'do': '2', 'दो': '2',
    'three': '3', 'teen': '3', 'तीन': '3',
    'four': '4', 'char': '4', 'chaar': '4', 'चार': '4',
    'five': '5', 'panch': '5', 'paanch': '5', 'पांच': '5', 'पाँच': '5',
    'six': '6', 'che': '6', 'chhe': '6', 'chhah': '6', 'छह': '6', 'छः': '6',
    'seven': '7', 'sat': '7', 'saat': '7', 'सात': '7',
    'eight': '8', 'ath': '8', 'aath': '8', 'आठ': '8',
    'nine': '9', 'nau': '9', 'नौ': '9',
    'ten': '10', 'das': '10', 'दस': '10',
    'eleven': '11', 'gyarah': '11', 'ग्यारह': '11',
    'twelve': '12', 'barah': '12', 'baarah': '12', 'बारह': '12',
}

_RELATIVES: dict[str, tuple[str, ...]] = {
    'father': ('papa', 'father', 'dad', 'पापा', 'पिता'),
    'mother': ('mummy', 'mama', 'mother', 'mom', 'मम्मी', 'माँ'),
    'spouse': ('wife', 'husband', 'spouse', 'पत्नी', 'पति'),
    'child': ('son', 'beta', 'बेटा', 'daughter', 'beti', 'बेटी'),
    'sibling': ('brother', 'sister', 'bhai', 'behen', 'behan', 'भाई', 'बहन'),
}
_ALL_RELATIVE_WORDS = {w for words in _RELATIVES.values() for w in words}

_NON_PERSON_WORDS = set((
    'me myself self family everyone all tax journal gold property portfolio fund funds '
    'my our the a an this that these those next last every each some any '
    'mere apne khud sab parivar kiske iske uske '
    'today tomorrow yesterday month year week day it what who there here let '
    'bank market company sbi hdfc icici axis kotak nippon uti dsp tata '
    'sgb etf sip sips lic elss flat house plot land office shop report note reminder watchlist watch '
    'investment savings retirement wedding home car college trip business '
    'january february march april may june july august september october november december '
    'jan feb mar apr jun jul aug sep sept oct nov dec '
    'मेरे अपने खुद सब परिवार किसके इसके उसके आज कल'
).split())

_QUESTION_RE = re.compile(
    r'\?\s*$|？\s*$|'
    r'^\s*(?:how\s+(?:much|many|to|do|can)|what|when|where|which|who|whose|why|'
    r'is\s+(?:there|it)|do\s+i|does|did|can\s+(?:i|you)|could\s+(?:i|you)|'
    r'should\s+i|shall\s+i|would\s+i|may\s+i|have\s+i|tell\s+me|show\s+me|'
    r'kitna|kitne|kitni|kya|kab|kahan|kaun|kiska|kiski|kiske|kaise|kyun|'
    r'कितना|कितने|कितनी|क्या|कब|कहाँ|कौन|किस|कैसे|क्यों)\b|'
    r'\b(?:how\s+much|how\s+many|kitna|kitne|kitni|kiya\s+kya|kya\s+maine)\b|'
    r'(?:कितना|कितने|कितनी|किया\s+क्या|क्या\s+मैंने|चाहिए\s+क्या)',
    re.I,
)

_NEGATION_RE = re.compile(
    r"\b(?:don'?t|do\s+not|never|no\s+need\s+to)\s+(?:add|record|save|create|put|remind|note|watch)\b|"
    r'\b(?:mat|na|nahi|nahin)\s+(?:jodo|jodna|likho|banao|karo|daalo|dalo|rakho|add)\b|'
    r'(?:मत\s*(?:जोड़ो|जोड़ना|लिखो|बनाओ|करो|डालो|रखो)|नहीं\s*(?:जोड़ना|बनाना|लिखना))',
    re.I,
)

_REMOVE_WATCHLIST_RE = re.compile(
    r'\b(?:remove|delete|drop|hatao|hatana)\b.*\b(?:watchlist|watch\s+list)\b|'
    r'(?:वॉचलिस्ट\s*से\s*(?:हटाओ|निकालो))',
    re.I,
)

_DISALLOWED_ACTION_RE = re.compile(
    r'\b(?:sell|redeem|withdraw|pay|transfer|send\s+money|send\s+a\s+message|send\s+message|whatsapp|email|sms|becho|bhejo)\b|'
    r'(?:बेचो|भेजो)',
    re.I,
)

_OPEN_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r'\b(?:delete\s+(?:my\s+)?account|close\s+(?:my\s+)?account|account\s+delete)\b|खाता\s+हटा|अकाउंट\s+डिलीट', re.I),
     '/profile/data-privacy'),
    (re.compile(r'\b(?:change\s+(?:my\s+)?(?:phone|mobile|number|email)|update\s+(?:my\s+)?(?:phone|mobile|email))\b|फोन\s+नंबर\s+बदल', re.I),
     '/profile/personal'),
    (re.compile(r'\b(?:sign|consent|permission)\b|अनुमति|सहमति', re.I),
     '/profile/data-privacy'),
)

_WISH_RE = re.compile(
    r'\b(?:add|record|save|log|create|put|bought|purchased|note|remind|reminder|watch|alert|notify|watchlist|report|generate|'
    r'liya|li|liye|kharida|khareeda|kharidi|jodo|likho|yaad|banao|rakho|daalo|dalo|set)\b|'
    r'(?:जोड़ो|लिया|खरीदा|खरीदी|लिखो|याद\s*दिलाना|याद|नोट|रिमाइंडर|वॉचलिस्ट|नज़र\s*रखो|रिपोर्ट|बनाओ|रखो|बताओ|बताना)',
    re.I,
)

_PAST_VERB_RE = re.compile(
    r'\b(?:liya|li|liye|kharida|khareeda|kharidi|khareedi|bought|purchased|added|noted|recorded|saved|paid|mila|mili|tha|thi|the)\b|'
    r'(?:लिया|ली|लिये|खरीदा|खरीदी|मिला|मिली|था|थी|थे)',
    re.I,
)

_FUTURE_VERB_RE = re.compile(
    r'\b(?:will|shall|going\s+to|remind|yaad\s+dilana|yaad\s+dila|lena\s+hai|karna\s+hai|dena\s+hai|bharna\s+hai|hoga|hogi|honge)\b|'
    r'(?:याद\s*दिलाना|लेना\s*है|करना\s*है|देना\s*है|होगा|होगी)',
    re.I,
)

_REMINDER_RE = re.compile(
    r'\b(?:remind(?:\s+me)?|reminder|yaad\s*dila\w*)\b|याद\s*दिला(?:ना|ओ|एं)|रिमाइंडर',
    re.I,
)

_NOTE_RE = re.compile(
    r'(?:^|\b)(?:add\s+(?:a\s+)?note|save\s+(?:a\s+)?note|note\s*:|journal\s+(?:entry|note)|likho)\b|'
    r'(?:नोट\s*(?:लिखो|जोड़ो|:)|लिखो\s*:)',
    re.I,
)

_MONTH_MAP: dict[str, int] = {
    'january': 1, 'jan': 1, 'जनवरी': 1,
    'february': 2, 'feb': 2, 'फ़रवरी': 2, 'फरवरी': 2,
    'march': 3, 'mar': 3, 'मार्च': 3,
    'april': 4, 'apr': 4, 'अप्रैल': 4,
    'may': 5, 'मई': 5,
    'june': 6, 'jun': 6, 'जून': 6,
    'july': 7, 'jul': 7, 'जुलाई': 7,
    'august': 8, 'aug': 8, 'अगस्त': 8,
    'september': 9, 'sep': 9, 'sept': 9, 'सितंबर': 9, 'सितम्बर': 9,
    'october': 10, 'oct': 10, 'अक्टूबर': 10, 'अक्तूबर': 10,
    'november': 11, 'nov': 11, 'नवंबर': 11, 'नवम्बर': 11,
    'december': 12, 'dec': 12, 'दिसंबर': 12, 'दिसम्बर': 12,
}

_WATCHLIST_CMD_WORDS = set((
    'add put save track watchlist watch list alerts alert please pls my to into on in me mein '
    'jodo dal daal rakh rakho karo '
    'वॉचलिस्ट में जोड़ो डालो रखो करो कृपया मेरा मेरी'
).split())

_WATCH_CMD_WORDS = set((
    'watch alert notify tell me when if goes crosses drops falls rises moves above below over under '
    'more than less than portfolio family value worth share price '
    'नज़र रखो बताओ बताना जब अगर ऊपर नीचे ज़्यादा कम'
).split())


def contains_pan(value: Any) -> bool:
    if isinstance(value, str):
        return bool(_PAN_RE.search(value))
    if isinstance(value, dict):
        return any(contains_pan(v) for v in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(contains_pan(v) for v in value)
    return False


def reject_pan(ctx: Context, value: Any) -> None:
    if contains_pan(value):
        err = MiraError('failed', ctx.language)
        err.text = 'say.pan_refused'
        err.message = text_or_key(ctx, 'say.pan_refused')
        raise err


def today_ist(ctx: Context | Any | None = None) -> date:
    override = getattr(ctx, 'today', None) if ctx is not None else None
    if isinstance(override, date):
        return override
    return datetime.now(_IST).date()


def text_or_key(ctx: Context, key: str, **slots: Any) -> str:
    if key in TEXTS:
        return line(ctx, TEXTS, key, **slots)
    return key


def child_session(db: Session) -> Session:
    connection = db.connection()
    if connection.dialect.name == 'sqlite' and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql('BEGIN')
    return Session(bind=connection, join_transaction_mode='create_savepoint', expire_on_commit=False)


def validate_member(ctx: Context, member_id: str) -> str:
    try:
        uid = UUID(str(member_id))
        require_member(ctx.db, ctx.user.id, uid)
    except (HTTPException, ValueError):
        raise MiraError('not_found', ctx.language) from None
    return str(uid)


def fingerprint_hash(ctx: Context, draft: dict, *queries: Any) -> str:
    rows = [sorted((dict(row) for row in ctx.db.execute(q).mappings()), key=lambda r: str(r)) for q in queries]
    payload = serialize({'draft': draft, 'rows': rows})
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def strip_watchlist_commands(text: str) -> str:
    tokens = re.findall(r'[a-zA-Z0-9]+|[\u0900-\u097f]+', text)
    kept = [t for t in tokens if t.casefold() not in _WATCHLIST_CMD_WORDS]
    return ' '.join(kept)


def _strip_watch_commands(text: str) -> str:
    tokens = re.findall(r'[a-zA-Z0-9]+|[\u0900-\u097f]+', text)
    kept = [t for t in tokens if t.casefold() not in _WATCH_CMD_WORDS]
    return ' '.join(kept)


def _normalise_numbers(text: str) -> str:
    out = text.translate(_HINDI_DIGITS)
    for word, digit in _NUMBER_WORDS.items():
        out = re.sub(r'(?<!\w)' + re.escape(word) + r'(?!\w)', digit, out, flags=re.I)
    return out


def _mentioned(text: str, name: str) -> bool:
    return bool(re.search(r'(?<!\w)' + re.escape(name.casefold()) + r'(?!\w)', text.casefold()))


def _extract_purity_and_strip(text: str) -> tuple[str | None, bool, str]:
    cleaned = text.translate(_HINDI_DIGITS)
    m = re.search(r'(?<!\w)(24|22|18|14)\s*(?:k|kt|carat|कैरेट)(?!\w)', cleaned, re.I)
    if m:
        cleaned = cleaned[:m.start()] + ' ' + cleaned[m.end():]
        return f'{m.group(1)}k', False, cleaned
    hallmark = re.search(r'(?<!\w)(916|999|750|585)(?!\w)', cleaned)
    if hallmark:
        code_map = {'916': '22k', '999': '24k', '750': '18k', '585': '14k'}
        cleaned = cleaned[:hallmark.start()] + ' ' + cleaned[hallmark.end():]
        return code_map[hallmark.group(1)], False, cleaned
    return None, True, cleaned


def _extract_weight_and_strip(text: str) -> tuple[Decimal | None, str]:
    norm = _normalise_numbers(text.casefold())
    match = re.search(r'(\d+(?:\.\d+)?)\s*(grams?|gms?|gm|g|tolas?|tola|ग्राम|तोला|तोले)(?!\w)', norm)
    if not match:
        return None, text
    qty = Decimal(match.group(1))
    unit = match.group(2)
    grams = (qty * Decimal('11.6638')).quantize(Decimal('0.0001')) if (unit.startswith('tola') or unit in ('तोला', 'तोले')) else qty
    stripped = norm[:match.start()] + ' ' + norm[match.end():]
    return grams, stripped


def _read_repeat(text: str) -> str | None:
    low = text.casefold()
    if re.search(r'\b(?:every\s+week|weekly|har\s+hafte|har\s+week)\b|हर\s*हफ़्ते|हर\s*हफ्ते', low):
        return 'weekly'
    if re.search(r'\b(?:every\s+month|monthly|har\s+mahine)\b|हर\s*महीने|(?:every|har|हर)\s*\d{1,2}(?:st|nd|rd|th)?\b|(?:on\s+the\s+)\d{1,2}(?:st|nd|rd|th)\s+of\s+every\s+month', low):
        return 'monthly'
    if re.search(r'\b(?:every\s+year|yearly|annually|har\s+saal)\b|हर\s*साल', low):
        return 'yearly'
    return None


def _read_date(text: str, today: date, *, prefer_future: bool = False) -> tuple[date | None, bool, str | None, str | None]:
    """Return (parsed_date, date_unsure, repeat, precision)."""
    norm = _normalise_numbers(text.casefold())
    repeat = _read_repeat(norm)

    day_match = re.search(r'(?:every|har|हर)\s*(\d{1,2})(?:st|nd|rd|th)?\b|(?:on\s+the\s+)(\d{1,2})(?:st|nd|rd|th)\s+of\s+every\s+month', norm)
    if day_match:
        day_num = int(day_match.group(1) or day_match.group(2))
        if 1 <= day_num <= 31:
            year, month = today.year, today.month
            if today.day > day_num:
                month += 1
                if month > 12:
                    month = 1
                    year += 1
            clamped = min(day_num, monthrange(year, month)[1])
            return date(year, month, clamped), False, 'monthly', 'day'

    if re.search(r'\byesterday\b|beeta\s+kal|बीता\s+कल', norm):
        return today - timedelta(days=1), False, repeat, 'day'
    if re.search(r'\btomorrow\b|aane\s+wala\s+kal|आने\s+वाला\s+कल', norm):
        return today + timedelta(days=1), False, repeat, 'day'
    if re.search(r'(?<!\w)(?:kal|कल)(?!\w)', norm):
        has_past = bool(_PAST_VERB_RE.search(text))
        has_future = bool(_FUTURE_VERB_RE.search(text))
        if has_past and not has_future:
            return today - timedelta(days=1), False, repeat, 'day'
        if has_future and not has_past:
            return today + timedelta(days=1), False, repeat, 'day'
        return None, True, repeat, None

    # DD/MM/YYYY or DD-MM-YYYY
    dmy = re.search(r'(?<!\d)(\d{1,2})[/-](\d{1,2})[/-](\d{4})(?!\d)', norm)
    if dmy:
        d_num, m_num, y_num = int(dmy.group(1)), int(dmy.group(2)), int(dmy.group(3))
        try:
            return date(y_num, m_num, d_num), False, repeat, 'day'
        except ValueError:
            pass

    # DD Month [YYYY] (English or Hindi)
    month_pat = '|'.join(sorted(_MONTH_MAP.keys(), key=len, reverse=True))
    dm = re.search(rf'(?<!\w)(\d{{1,2}})(?:st|nd|rd|th)?\s+({month_pat})(?:\s+(\d{{4}}))?(?!\w)', norm)
    if dm:
        d_num = int(dm.group(1))
        m_num = _MONTH_MAP[dm.group(2)]
        y_str = dm.group(3)
        try:
            if y_str:
                return date(int(y_str), m_num, d_num), False, repeat, 'day'
            cand = date(today.year, m_num, d_num)
            if prefer_future and cand < today:
                cand = date(today.year + 1, m_num, d_num)
            elif not prefer_future and cand > today:
                cand = date(today.year - 1, m_num, d_num)
            return cand, False, repeat, 'day'
        except ValueError:
            pass

    # Month YYYY (e.g. "in March 2026", "मार्च 2026")
    my = re.search(rf'(?<!\w)({month_pat})\s+(\d{{4}})(?!\w)', norm)
    if my:
        m_num = _MONTH_MAP[my.group(1)]
        y_num = int(my.group(2))
        if 1 <= y_num <= 9999:
            return date(y_num, m_num, 1), False, repeat, 'month'

    # YYYY-MM
    ym = re.search(r'\b(\d{4})-(\d{2})\b', norm)
    if ym:
        try:
            return date(int(ym.group(1)), int(ym.group(2)), 1), False, repeat, 'month'
        except ValueError:
            pass

    periods = read_periods(text, today)
    if periods:
        p = periods[0]
        if re.fullmatch(r'\d{4}-\d{2}', p.label):
            return p.start, False, repeat, 'month'
        if re.fullmatch(r'\d{4}', p.label) or p.label.startswith('FY '):
            return p.start, False, repeat, 'year'
        return p.start, False, repeat, 'day'

    return None, False, repeat, None


def _resolve_person(text: str, ctx: Context, *, kind: str) -> tuple[str | None, bool, list[str]]:
    members = list(ctx.db.scalars(
        select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id).order_by(HouseholdMember.created_at)
    ))
    aliases: dict[str, UUID] = {}
    try:
        from app.services.mira.memory import person_aliases
        for k, v in (person_aliases(ctx.db, ctx.user) or {}).items():
            aliases[k.casefold()] = UUID(str(v))
    except (ImportError, AttributeError, ValueError):
        pass
    ctx_memories = getattr(ctx, 'memories', None)
    if ctx_memories:
        for k, v in ctx_memories.items():
            aliases[k.casefold()] = UUID(str(v))

    member_by_id = {m.id: m for m in members}
    found: dict[UUID, HouseholdMember] = {}

    for m in members:
        if _mentioned(text, m.name) or _mentioned(text, m.name.split()[0]):
            found[m.id] = m

    for alias, mid in aliases.items():
        if _mentioned(text, alias) and mid in member_by_id:
            found[mid] = member_by_id[mid]

    unsure = False
    options: list[str] = []

    if kind != 'member':
        for rel, words in _RELATIVES.items():
            if any(_mentioned(text, w) for w in words):
                alias_hits = [member_by_id[aliases[w]] for w in words if w in aliases and aliases[w] in member_by_id]
                named_hits = [m for m in members if m.name.casefold() in words]
                matches = alias_hits or named_hits
                if not matches and rel in ('spouse', 'child', 'sibling'):
                    matches = [m for m in members if getattr(m.relationship, 'value', m.relationship) == rel]
                if len(matches) == 1:
                    found[matches[0].id] = matches[0]
                else:
                    unsure = True
                    options = [str(m.id) for m in (matches if len(matches) > 1 else members)]

        # Only a name after "for", "ke liye", "के लिए", "'s" that nobody has is member_unsure.
        known_words = (
            {part.casefold() for m in members for part in m.name.split()}
            | set(aliases.keys())
            | _ALL_RELATIVE_WORDS
            | _NON_PERSON_WORDS
        )
        possessives: list[str] = []
        possessives += re.findall(r"(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)['’]s\b", text)
        possessives += re.findall(r'(?<![\w\u0900-\u097f])([^\W\d_][\w\u0900-\u097f]*)\s+(?:ke\s+liye|के\s+लिए)(?!\w)', text, re.I)
        possessives += re.findall(r'(?<!\w)for\s+([^\W\d_][\w\u0900-\u097f]*)', text, re.I)
        for cand in possessives:
            if cand.casefold() not in known_words and not re.fullmatch(r'fy\d{2,4}', cand, re.I):
                unsure = True
                options = [str(m.id) for m in members]
                return None, True, options

    if len(found) > 1:
        return None, True, [str(mid) for mid in found]
    if unsure:
        return None, True, options or [str(m.id) for m in members]
    if len(found) == 1:
        return str(next(iter(found))), False, []
    return None, False, []


def _detect_kind(text: str) -> str | None:
    low = text.casefold()
    if re.search(r'\b(?:watchlist|watch\s+list)\b|वॉचलिस्ट', low):
        return 'watchlist'
    if _REMINDER_RE.search(text):
        return 'reminder'
    if re.search(r'\b(?:gold|sona|soona|sgb|jewellery|jewelry)\b|सोना|गोल्ड', low):
        return 'gold'
    if re.search(r'\b(?:property|flat|house|apartment|plot|land|villa|commercial|office|shop)\b|प्रॉपर्टी|मकान|फ्लैट|ज़मीन', low):
        return 'property'
    if re.search(r'\b(?:contact|advisor|adviser|distributor|mfd|chartered accountant|stockbroker|broker|agent|rm)\b|संपर्क', low):
        return 'contact'
    if re.search(r'\b(?:family\s+member|member)\b|सदस्य', low):
        return 'member'
    if re.search(r'\b(?:watch|alert|notify|tell\s+me\s+when)\b|नज़र\s*रखो', low):
        return 'watch'
    if re.search(r'\b(?:report)\b|रिपोर्ट', low):
        return 'report'
    if _NOTE_RE.search(text):
        return 'note'
    return None


def _clean_note_text(raw: str) -> str:
    cleaned = re.sub(
        r'^(?:add\s+(?:a\s+)?note|save\s+(?:a\s+)?note|note|journal\s+(?:entry|note)|likho|नोट\s*लिखो|नोट\s*जोड़ो|नोट|लिखो)\s*:?\s*',
        '',
        raw,
        flags=re.I,
    ).strip()
    return cleaned or raw


def _clean_reminder_title(raw: str) -> str:
    cleaned = re.sub(
        r'^(?:please\s+)?(?:set\s+(?:a\s+)?reminder(?:\s+to)?|add\s+(?:a\s+)?reminder(?:\s+to)?|remind\s+me(?:\s+to)?|yaad\s*dila\w*|याद\s*दिला(?:ना|ओ|एं)|रिमाइंडर)\s*:?\s*',
        '',
        raw,
        flags=re.I,
    ).strip()
    cleaned = re.sub(r'\s+(?:on\s+every\s+\d+(?:st|nd|rd|th)?|every\s+\w+(?:\s+on\s+\d+\s+\w+)?|har\s+\w+|हर\s+\S+)\s*$', '', cleaned, flags=re.I).strip()
    cleaned = re.sub(r'^(?:on\s+every\s+\d+(?:st|nd|rd|th)?\s+to\s+|to\s+)', '', cleaned, flags=re.I).strip()
    return (cleaned or raw)[:200]


def _parse_watch(raw: str, ctx: Context, base: Draft) -> Draft | None:
    low = raw.casefold()
    op = 'gt'
    if re.search(r'\b(?:or\s+more|at\s+least|>=)\b', low):
        op = 'gte'
    elif re.search(r'\b(?:or\s+less|at\s+most|<=)\b', low):
        op = 'lte'
    elif re.search(r'\b(?:below|under|drops?\s+below|falls?\s+below|less\s+than|niche|kam)\b|नीचे|कम', low):
        op = 'lt'

    # 1. exit_load {fund} (op load_ends)
    if re.search(r'\bexit\s+load\b|एग्ज़िट\s*लोड', low):
        query = _strip_watch_commands(re.sub(r'\bexit\s+load\b|एग्ज़िट\s*लोड|ends?|over|finish\w*', ' ', raw, flags=re.I))
        match = find_funds(ctx.db, ctx.user, query) if query else None
        scheme_id = match.options[0].key if (match and match.kind == 'one') else None
        fund_options = [{'key': o.key, 'label': o.label} for o in match.options] if match else []
        return {
            **base,
            'watch_kind': 'exit_load',
            'op': 'load_ends',
            'value': None,
            'scheme_id': scheme_id,
            'fund_options': fund_options,
            'sector': None,
        }

    pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%', _normalise_numbers(raw))

    # 2. sector_share {sector}
    if re.search(r'\bsector\b|सेक्टर', low) and pct_match:
        sec_match = re.search(r'\b([A-Za-z&/]+(?:\s+[A-Za-z&/]+)?)\s+sector\b', raw, re.I)
        sector = sec_match.group(1).strip() if sec_match else None
        if sector and sector.casefold() in _WATCH_CMD_WORDS:
            sector = None
        return {
            **base,
            'watch_kind': 'sector_share',
            'op': op,
            'value': pct_match.group(1),
            'scheme_id': None,
            'fund_options': [],
            'sector': sector,
        }

    # 3. day_change (op move)
    if pct_match and re.search(r'\b(?:drop|drops|fall|falls|rise|rises|gain|gains|move|moves|change|day|badle)\b|गिर|बढ़|बदलाव|एक\s+दिन', low):
        query = _strip_watch_commands(re.sub(r'\d+(?:\.\d+)?\s*%', ' ', raw))
        match = find_funds(ctx.db, ctx.user, query) if query else None
        scheme_id = match.options[0].key if (match and match.kind == 'one') else None
        fund_options = [{'key': o.key, 'label': o.label} for o in match.options] if match else []
        return {
            **base,
            'watch_kind': 'day_change',
            'op': 'move',
            'value': pct_match.group(1),
            'scheme_id': scheme_id,
            'fund_options': fund_options,
            'sector': None,
        }

    # 4. fund_value / family_value
    amounts = read_amounts(raw)
    if amounts or re.search(r'\b(?:value|worth|crosses|above|below|portfolio|family)\b|रकम|पोर्टफोलियो', low):
        val = str(amounts[0].value) if len(amounts) == 1 else None
        query = _strip_watch_commands(raw)
        match = find_funds(ctx.db, ctx.user, query) if query else None
        if match and match.kind != 'none':
            return {
                **base,
                'watch_kind': 'fund_value',
                'op': op,
                'value': val,
                'scheme_id': match.options[0].key if match.kind == 'one' else None,
                'fund_options': [{'key': o.key, 'label': o.label} for o in match.options],
                'sector': None,
            }
        if val is not None or re.search(r'\b(?:portfolio|family)\b|पोर्टफोलियो|परिवार', low):
            return {
                **base,
                'watch_kind': 'family_value',
                'op': op,
                'value': val,
                'scheme_id': None,
                'fund_options': [],
                'sector': None,
            }

    return None


def read_request(text: str, ctx: Context) -> Draft | None:
    raw = (text or '').strip()
    if not raw:
        return None

    reject_pan(ctx, raw)

    if _QUESTION_RE.search(raw) or _NEGATION_RE.search(raw) or _REMOVE_WATCHLIST_RE.search(raw):
        return None

    today = today_ist(ctx)

    # Point 5: reminder or note is recognised first, before open rules and disallowed-action checks.
    if _REMINDER_RE.search(raw):
        member_id, member_unsure, member_options = _resolve_person(raw, ctx, kind='reminder')
        parsed_date, date_unsure, repeat, precision = _read_date(raw, today, prefer_future=True)
        if precision in ('month', 'year'):
            date_unsure = True
        return {
            'kind': 'reminder',
            'text': raw,
            'member_id': member_id,
            'member_unsure': member_unsure,
            'member_options': member_options,
            'title': _clean_reminder_title(raw),
            'next_on': parsed_date.isoformat() if parsed_date else None,
            'date_unsure': date_unsure,
            'repeat': repeat or 'none',
        }

    if _NOTE_RE.search(raw):
        member_id, member_unsure, member_options = _resolve_person(raw, ctx, kind='note')
        cleaned = _clean_note_text(raw)
        return {
            'kind': 'note',
            'text': raw,
            'member_id': member_id,
            'member_unsure': member_unsure,
            'member_options': member_options,
            'title': cleaned[:200] if cleaned else None,
            'body': cleaned or None,
        }

    for pattern, href in _OPEN_RULES:
        if pattern.search(raw):
            return {'kind': 'open', 'href': href, 'sentence_key': 'job.opens_page'}

    kind = _detect_kind(raw)

    # Buying/selling/paying/sending money or a message is not a job, except recording gold/property purchases.
    if _DISALLOWED_ACTION_RE.search(raw):
        return None
    if re.search(r'\b(?:buy|invest|purchase|khareed\w*|kharid\w*)\b|खरीद|निवेश', raw, re.I) and kind not in ('gold', 'property'):
        return None

    if not _WISH_RE.search(raw):
        return None
    if kind is None:
        return None

    member_id, member_unsure, member_options = _resolve_person(raw, ctx, kind=kind)

    base: Draft = {
        'kind': kind,
        'text': raw,
        'member_id': member_id,
        'member_unsure': member_unsure,
        'member_options': member_options,
    }

    if kind == 'gold':
        purity_found, purity_unsure, after_purity = _extract_purity_and_strip(raw)
        grams, after_weight = _extract_weight_and_strip(after_purity)
        amounts = read_amounts(after_weight)
        amount_str = str(amounts[0].value) if len(amounts) == 1 else None
        amount_unsure = len(amounts) > 1
        amount_options = [str(a.value) for a in amounts] if len(amounts) > 1 else []

        parsed_date, date_unsure, _, precision = _read_date(raw, today, prefer_future=False)
        if precision in ('month', 'year'):
            date_unsure = True

        form = None
        for candidate, pat in (
            ('coin', r'\bcoin\b|सिक्का|sikka'),
            ('bar', r'\bbar\b|बिस्कुट'),
            ('jewellery', r'\bjewellery\b|\bjewelry\b|गहने|जेवर|gahn[ae]'),
        ):
            if re.search(pat, raw, re.I):
                form = candidate
                break

        gold_type = None
        if re.search(r'\bsgb\b|sovereign\s+gold|एसजीबी', raw, re.I):
            gold_type = 'sgb'
        elif re.search(r'\betf\b|ईटीएफ', raw, re.I):
            gold_type = 'etf'
        elif re.search(r'\bgold\s+fund\b|गोल्ड\s+फंड', raw, re.I):
            gold_type = 'fund'
        elif form is not None:
            gold_type = 'physical'

        if gold_type in ('sgb', 'etf', 'fund'):
            purity_unsure = False

        purity_code = purity_found or '24k'
        name = f'Gold {form}' if form else ('SGB' if gold_type == 'sgb' else 'Gold')
        return {
            **base,
            'gold_type': gold_type,
            'name': name,
            'form': form,
            'quantity': str(grams) if grams is not None else None,
            'purity_code': purity_code,
            'purity_unsure': purity_unsure,
            'acquired_on': parsed_date.isoformat() if parsed_date else None,
            'date_unsure': date_unsure,
            'amount_paid': amount_str,
            'amount_unsure': amount_unsure,
            'amount_options': amount_options,
        }

    if kind == 'property':
        amounts = read_amounts(raw)
        amount_str = str(amounts[0].value) if len(amounts) == 1 else None
        amount_unsure = len(amounts) > 1
        parsed_date, date_unsure, _, precision = _read_date(raw, today, prefer_future=False)
        if precision == 'month':
            date_unsure = False
        elif precision == 'year':
            date_unsure = True

        prop_type = None
        for candidate in ('flat', 'house', 'plot', 'office', 'shop', 'agricultural', 'land'):
            if re.search(rf'\b{candidate}\b', raw, re.I):
                prop_type = 'land_other' if candidate == 'land' else candidate
                break
        if prop_type is None:
            for key, pat in (('flat', 'फ्लैट'), ('house', 'मकान'), ('land_other', 'ज़मीन')):
                if pat in raw:
                    prop_type = key
                    break

        pin_match = re.search(r'\b([1-9][0-9]{5})\b', raw)
        return {
            **base,
            'type': prop_type,
            'pin': pin_match.group(1) if pin_match else None,
            'purchase_price': amount_str,
            'amount_unsure': amount_unsure,
            'purchase_month': parsed_date.isoformat() if parsed_date else None,
            'date_unsure': date_unsure,
        }

    if kind == 'member':
        rel = None
        for key, words in (
            ('spouse', ('wife', 'husband', 'spouse', 'पत्नी', 'पति')),
            ('parent', ('mother', 'mummy', 'father', 'papa', 'parent', 'माँ', 'मम्मी', 'पापा', 'पिता')),
            ('child', ('son', 'daughter', 'child', 'बेटा', 'बेटी')),
            ('sibling', ('brother', 'sister', 'sibling', 'bhai', 'behen', 'भाई', 'बहन')),
        ):
            if any(re.search(r'(?<!\w)' + re.escape(w) + r'(?!\w)', raw, re.I) for w in words):
                rel = key
                break
        return {
            **base,
            'name': None,
            'relationship': rel,
        }

    if kind == 'contact':
        role = None
        for key, pat in (
            ('mf_distributor', r'\b(?:distributor|mfd)\b'),
            ('ria', r'\b(?:ria|adviser|advisor)\b'),
            ('ca', r'\b(?:ca|chartered accountant)\b'),
            ('insurance_agent', r'\b(?:insurance)\b'),
            ('bank_rm', r'\b(?:bank|rm)\b'),
            ('stockbroker', r'\b(?:broker|stockbroker)\b'),
        ):
            if re.search(pat, raw, re.I):
                role = key
                break
        return {**base, 'name': None, 'role': role}

    if kind == 'watchlist':
        cleaned_query = strip_watchlist_commands(raw)
        match = find_funds(ctx.db, ctx.user, cleaned_query) if cleaned_query else None
        scheme_id = match.options[0].key if (match and match.kind == 'one') else None
        options = [{'key': o.key, 'label': o.label} for o in match.options] if match else []
        return {
            **base,
            'scheme_id': scheme_id,
            'fund_options': options,
            'alerts': True,
        }

    if kind == 'watch':
        return _parse_watch(raw, ctx, base)

    if kind == 'report':
        report_kind = 'tax' if re.search(r'\btax\b|टैक्स', raw, re.I) else 'journal' if re.search(r'\bjournal\b|जर्नल', raw, re.I) else None
        tax_year = None
        if report_kind == 'tax':
            periods = read_periods(raw, today)
            for p in periods:
                if p.label.startswith('FY '):
                    tax_year = p.label.removeprefix('FY ').strip()
                    break
        return {**base, 'report_kind': report_kind, 'tax_year': tax_year, 'which': 'all', 'filter': {}}

    return None
