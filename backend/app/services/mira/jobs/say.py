"""Rule-based parser for 'just say it' job requests, plus shared recipe helpers."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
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
from app.services.mira.dates import MONTHS
from app.services.mira.errors import MiraError
from app.services.mira.jobs import asset_guard
from app.services.mira.jobs.recipe import Context, Draft
from app.services.mira.resolve import find_funds, read_amounts, read_periods
from app.services.mira.numbers import words_to_digits
from app.services.mira.picture_rows import mask_sensitive_digits
from app.services.mira.skills.shared import line
from app.services.mira.templates.doing import TEXTS

_IST = ZoneInfo('Asia/Kolkata')

# With spaces only in capitals: "I paid 5000 a month" is no PAN.
_PAN_RE = re.compile(r'(?<![A-Za-z0-9])(?:[A-Za-z]{5}\d{4}[A-Za-z]|[A-Z](?:\s*[A-Z]){4}\s*(?:\d\s*){4}[A-Z])(?![A-Za-z0-9])')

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
    r'should\s+i|shall\s+i|would\s+i|may\s+i|have\s+i|tell\s+me(?!\s+when)|show\s+me|'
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

# An order to take something away. Mira never does that from a sentence; notes and reminders may still speak of it.
_REMOVE_RE = re.compile(
    r'^\s*(?:please\s+)?(?:remove|delete|cancel|stop|clear|erase|drop|turn\s+off|switch\s+off)\b|'
    r'\b(?:hatao|hatana|hata\s+do|mitao|mita\s+do|band\s+kar(?:o|\s+do|na)?|(?:delete|cancel|remove|stop)\s+kar(?:o|\s+do|na)?)'
    r'(?:\s+hai)?\s*[.!]*$|'
    r'(?:हटाओ|हटाना|हटा\s*दो|मिटाओ|मिटा\s*दो|निकालो|बंद\s*कर(?:ो|\s*दो|ना)|(?:डिलीट|कैंसल)\s*कर(?:ो|\s*दो|ना))(?:\s*है)?\s*[.!।]*$',
    re.I,
)
_STARTS_NOTE_RE = re.compile(
    r'^\s*(?:please\s+)?(?:(?:add|save)\s+(?:a\s+)?note|note\s*:|journal\s+(?:entry|note)|likho|remind\s+me|'
    r'(?:add|set)\s+(?:a\s+)?reminder\s+to|नोट|लिखो)', re.I)

# Sentences about an action that are no order: "sona kab liya tha", "if I add gold", "later, not now".
_NO_ORDER_RE = re.compile(
    r'\b(?:kya|kaise|kab|tarika|tareeka|later|not\s+now|baad\s+mein|abhi\s+nahi)\b|^\s*(?:if|agar|suppose)\s+(?:i|main|mai)\b|'
    r'(?<![\w\u0900-\u097f])(?:क्या|कैसे|कब|तरीका|तरीक़ा|बाद\s+में|अभी\s+नहीं)(?![\w\u0900-\u097f])', re.I)
# A watchlist and a report are also things one only looks at, so they need a verb.
_MAKE_RE = re.compile(
    r'\b(?:add|put|save|track|create|generate|make|prepare|jodo|jod\s+do|dalo|daalo|daal\s+do|rakho|banao|bana\s+do|nikalo)\b|'
    r'जोड़(?:ो|ें|िए|\s*(?:दो|दें|दीजिए))|डाल(?:ो|ें|िए|\s*(?:दो|दें|दीजिए))|रख(?:ो|ें|िए|\s*(?:दो|दें|दीजिए))|'
    r'बना(?:ओ|एँ|इए|\s*(?:दो|दें|दीजिए))|शामिल\s*कर(?:ो|ें|\s*(?:दो|दें|दीजिए))?|शामिल\s*कीजिए', re.I)

_DISALLOWED_ACTION_RE = re.compile(
    r'\b(?:sell|redeem|withdraw|pay|transfer|send\s+money|send\s+a\s+message|send\s+message|whatsapp|email|sms|becho|bhejo)\b|'
    r'(?:बेचो|भेजो)',
    re.I,
)

_OPEN_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r'\b(?:delete\s+(?:my\s+)?account|close\s+(?:my\s+)?account|account\s+delete)\b|खाता\s+हटा|अकाउंट\s+डिलीट', re.I),
     '/profile/data-privacy'),
    (re.compile(r'\b(?:change\s+(?:my\s+)?(?:phone|mobile|number|email)|update\s+(?:my\s+)?(?:phone|mobile|email))\b|\b(?:phone|mobile|email)\s+(?:number\s+)?(?:change|badal\w*|update)\b|(?:फ़ोन|फोन|मोबाइल|ईमेल)\s+(?:नंबर\s+)?बदल', re.I),
     '/profile/personal'),
    (re.compile(r'\b(?:sign|consent|permission)\b|अनुमति|सहमति', re.I),
     '/profile/data-privacy'),
)

_WISH_RE = re.compile(
    r'\b(?:add|record|save|log|create|put|bought|purchased|note|remind|reminder|watch|alert|notify|tell\s+me\s+when|watchlist|report|generate|'
    r'liya|li|liye|kharida|khareeda|kharidi|jodo|likho|yaad|banao|rakho|daalo|dalo)\b|'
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
    r'\b(?:(?:add\s+(?:a\s+)?note|save\s+(?:a\s+)?note|journal\s+(?:entry|note)|likho)\b|note\s*:)|'
    r'(?:नोट\s*(?:लिखो|जोड़ो|:)|लिखो\s*:)',
    re.I,
)


_WATCHLIST_CMD_WORDS = set((
    'add put save track watchlist watch list alerts alert please pls my to into on in me mein '
    'jodo jod dal daal dalo daalo rakh rakho kar karo kare karen kijiye ko do dena dijiye de lo shamil zara '
    'वॉचलिस्ट में को जोड़ो जोड़ जोड़िए जोड़ें डालो डाल डालिए डालें रखो रख रखिए रखें कर करो करें कीजिए दो दें दीजिए देना '
    'शामिल ज़रा कृपया मेरा मेरी मेरे'
).split())

_WATCH_CMD_WORDS = set((
    'watch alert notify tell me when if goes crosses drops falls rises moves above below over under '
    'more than less than portfolio family value worth share price '
    'my the a an is are has it its of on in at to or least most day one total money investments investment wealth all '
    'reaches hits becomes crossed drop fall rise gains loses percent rs inr rupees lakh lakhs lac crore crores cr thousand k l '
    'jab agar cross kare karta ho hota jaye jaaye jata to toh se par ka ki ke ko mein me ek din lagao laga do karo rakho batana '
    'upar niche neeche zyada kam gire gir giri badhe badh mera meri mere paisa khatam khatm hazar hazaar '
    'नज़र रखो बताओ बताना जब अगर ऊपर नीचे ज़्यादा कम लाख करोड़ हज़ार हजार रुपये रुपए से तो जाए जाये हो को का की के में एक दिन '
    'गिरे गिर बढ़े बढ़ पोर्टफोलियो परिवार मेरा मेरी मेरे कुल रकम पैसा अलर्ट लगाओ खत्म ख़त्म पहुँचे'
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


def _watch_subject(text: str, ctx: Context) -> str:
    """What is left of the sentence when the order, the amounts and the people are taken out: a fund, or nothing."""
    names = {part.casefold() for name in ctx.db.scalars(
        select(HouseholdMember.name).where(HouseholdMember.user_id == ctx.user.id)) for part in name.split()}
    skip = _WATCH_CMD_WORDS | names | _ALL_RELATIVE_WORDS
    text = re.sub(r'[\d०-९][\d०-९,.]*\s*%?', ' ', re.sub(r"['’]s\b", ' ', text))
    return ' '.join(t for t in re.findall(r'[a-zA-Z0-9]+|[\u0900-\u097f]+', text) if t.casefold() not in skip)


_SECTOR_WORDS = {'it': 'information technology', 'tech': 'information technology', 'software': 'information technology',
                 'bank': 'financial', 'banks': 'financial', 'banking': 'financial', 'finance': 'financial',
                 'pharma': 'health', 'healthcare': 'health', 'auto': 'automobile', 'fmcg': 'fast moving',
                 'metal': 'metals', 'energy': 'oil', 'telecom': 'telecommunication', 'realty': 'realty', 'power': 'power'}


def sector_names(db: Session) -> list[str]:
    from app.models.reference import StockMaster
    return sorted(set(db.scalars(select(StockMaster.sector).where(StockMaster.sector.is_not(None)).distinct())))


def _match_sector(raw: str, known: list[str]) -> str | None:
    """The sector's name as our own list writes it. A name that is not in the list would be a watch that never fires."""
    before = re.split(r'\bsector\b|सेक्टर', raw, maxsplit=1, flags=re.I)[0]
    words = [w for w in re.findall(r'[A-Za-z&]+', before) if w == 'IT' or w.casefold() not in _WATCH_CMD_WORDS]
    for size in (3, 2, 1):
        said = ' '.join(words[-size:]).casefold()
        if not said:
            continue
        exact = [name for name in known if name.casefold() == said]
        if exact:
            return exact[0]
        start = _SECTOR_WORDS.get(said, said)
        near = [name for name in known if name.casefold().startswith(start)]
        if len(near) == 1:
            return near[0]
    return None


def _amounts(text: str):
    """Amounts of an order: "₹80,000 जोड़ो" is ₹80,000, the verb behind it is no unknown unit."""
    return read_amounts(_WISH_RE.sub(' ', text))


def _normalise_numbers(text: str) -> str:
    out = text.translate(_HINDI_DIGITS)
    for word, digit in _NUMBER_WORDS.items():
        out = re.sub(r'(?<!\w)' + re.escape(word) + r'(?!\w)', digit, out, flags=re.I)
    return out


def _mentioned(text: str, name: str) -> bool:
    return bool(re.search(r'(?<!\w)' + re.escape(name.casefold()) + r'(?!\w)', text.casefold()))


def _extract_purity_and_strip(text: str) -> tuple[str | None, bool, str]:
    cleaned = text.translate(_HINDI_DIGITS)
    matches = list(re.finditer(r'(?<!\w)(24|22|18|14)\s*(?:k|kt|carat|कैरेट)(?!\w)', cleaned, re.I))
    purities = []
    stripped = re.sub(r'(?<!\w)(24|22|18|14)\s*(?:k|kt|carat|कैरेट)(?!\w)', ' ', cleaned, flags=re.I)
    other_amount = bool(_amounts(stripped))
    remove = []
    for m in matches:
        before, after = cleaned[:m.start()], cleaned[m.end():]
        price = (re.search(r'(?:₹|\brs\.?|\binr|\bfor|\bat|\bpaid|\bprice|\bcost|\bamount|\bworth)\s*[:=]?\s*$', before, re.I)
                 or re.match(r'\s*(?:diye|rupees?|rs\.?|में\s+liya)(?!\w)', after, re.I))
        prep = re.match(r'\s*(?:ka|ki|ke|mein|का|की|के|में)(?!\w)\s*', after, re.I)
        gold_after = re.match(r'(?:gold|sona|sone|sikka|coin|सोना|सोने|सिक्का|सिक्के)(?!\w)', after[prep.end():] if prep else after.lstrip(), re.I)
        explicit = re.search(r'(?:kt|carat|कैरेट)$', m[0], re.I)
        weight = r'(\d+(?:\.\d+)?)\s*(?:grams?|gms?|gm|g|tolas?|ग्राम|तोला|तोले)(?!\w)'
        rest = after[prep.end():] if prep else after.lstrip()
        beside = re.match(r'(?:hallmark\w*\s+)?(?:gold|sona|sone|सोना|सोने)(?!\w)|' + weight, rest, re.I)
        gold_before = re.search(r'(?<!\w)(?:gold|sona|sone|सोना|सोने|hallmark\w*|purity|शुद्धता)\W*$', before, re.I)
        # "2 gram gold 18k" may be the price of two grams: only a larger weight or another amount makes it a carat.
        weights = [Decimal(w[1]) for w in re.finditer(weight, cleaned, re.I)]
        clear = other_amount or not weights or max(weights) > 5 or re.search(r'purity\W*$|शुद्धता\W*$|hallmark\w*\W*$', before, re.I)
        if not price:
            remove.append(m)
        if not price and (explicit or gold_after or prep and other_amount or (beside or gold_before) and clear):
            purities.append(m)
    if remove:
        for m in reversed(remove):
            cleaned = cleaned[:m.start()] + ' ' + cleaned[m.end():]
        sure = len(remove) == 1 and len(purities) == 1
        return (f'{purities[0].group(1)}k' if sure else None), not sure, cleaned
    # 916 is a stamp only when it stands alone: not in ₹74,999, not in "750 rupees" or "999 gram".
    hallmark = re.search(r'(?<![\w₹])(?<!\d[,.])(?<!₹\s)(?<!rs\s)(?<!rs\.)(?<!rs\.\s)(916|999|750|585)(?![\w%]|[,.]\d)'
                         r'(?!\s*(?:rs|rupees?|inr|lakhs?|crores?|k|g|gm|grams?|tolas?|रुपये|रुपए|लाख|ग्राम|तोला)(?!\w))', cleaned, re.I)
    if hallmark:
        code_map = {'916': '22k', '999': '24k', '750': '18k', '585': '14k'}
        cleaned = cleaned[:hallmark.start()] + ' ' + cleaned[hallmark.end():]
        return code_map[hallmark.group(1)], False, cleaned
    return None, True, cleaned


def _extract_weight_and_strip(text: str) -> tuple[Decimal | None, str]:
    unit = r'(?:grams?|gms?|gm|g|tolas?|tola|ग्राम|तोला|तोले|mg|milligrams?|मिलीग्राम)(?!\w)'
    norm = re.sub(r'(\d)\s*[-–]\s*(?=\d+\s*/\s*\d)', r'\1 ', text.casefold().translate(_HINDI_DIGITS))           # "1-1/2 tola"
    norm = re.sub(r'(?<!\w)(kar|laga|daal|dal|bata|jod|likh|rakh|dikha|de)\s+do(?!\w)', r'\1', norm)                # "add kar do aadha tola"
    norm = re.sub(r'(?<![\d,.])\d{1,3}(?: \d{3})+(?=\s*' + unit + ')', lambda m: m[0].replace(' ', ''), norm)     # "10 000 gram"
    norm = words_to_digits(norm, scale=unit)
    norm = _normalise_numbers(norm)
    norm = re.sub(r'(\d*)½', lambda m: str(Decimal(m[1] or '0') + Decimal('0.5')), norm)
    norm = re.sub(r'(?<![\d/])(\d+)\s*/\s*(\d+)\s*(?=' + unit + ')',
                  lambda m: str(Decimal(m[1]) / Decimal(m[2])) if Decimal(m[2]) else 'unknown ', norm)
    found = list(re.finditer(r'(?<![\d.,/])(\d[\d,]*(?:\.\d+)?)\s*(' + unit + ')', norm))
    if not found:
        return None, text
    match = found[0]
    several = re.search(r'(?<!\w)(?:each|per\s+coin|per\s+piece|har\s+ek|हर\s+एक|प्रत्येक)(?!\w)', norm) or any(
        int(m.group(1)) > 1 for m in re.finditer(r'(?<![\d.,])(\d{1,4})\s+(?:gold\s+|सोने\s+के\s+|sone\s+ke\s+)?(?:coins?|bars?|sikk[ae]|biscuits?|सिक्के|सिक्का|बिस्कुट)(?!\w)', norm))
    composite = len(found) == 2 and found[0][2] in ('gram', 'grams', 'g', 'gm', 'ग्राम') and found[1][2] in ('mg', 'milligram', 'milligrams', 'मिलीग्राम') and not norm[found[0].end():found[1].start()].strip()
    if (len(found) > 1 and not composite) or several:
        # Two weights, or "two coins of 10 gram each": Mira does not multiply, she asks for the weight.
        for m in reversed(found):
            norm = norm[:m.start()] + ' ' + norm[m.end():]
        return None, norm
    # Something of the number stands outside the match: "3, 5 tola", "3 point 5 tola", "10 20 gram", "3 tola aur aadha".
    left = (re.search(r'(?<![\d,./₹-])\d{1,3}\s*[,./-]?\s*$|(?<!\w)(?:point|dot|aadha|adha|half|आधा)\s+$', norm[:match.start()])
            or re.match(r'\s*(?:,\s*|(?:aur|and|और)\s+)?(?:a\s+)?(?:aadha|adha|half|आधा|\d+\s*/\s*\d+)(?![\w\u0900-\u097f])', norm[match.end():]))
    if left:
        return None, norm[:match.start()] + ' ' + norm[match.end():]
    qty = Decimal(match.group(1).replace(',', ''))
    if ',' in match[1] and not re.fullmatch(r'(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.\d+)?', match[1]):
        return None, norm[:match.start()] + ' ' + norm[match.end():]
    unit = match.group(2)
    grams = (qty * Decimal('11.6638')).quantize(Decimal('0.0001')) if (unit.startswith('tola') or unit in ('तोला', 'तोले')) else qty
    if unit in ('mg', 'milligram', 'milligrams', 'मिलीग्राम'):
        grams /= Decimal('1000')
    if composite:
        grams += Decimal(found[1][1]) / Decimal('1000')
        return grams, norm[:match.start()] + ' ' + norm[found[1].end():]
    stripped = norm[:match.start()] + ' ' + norm[match.end():]
    return grams, stripped


_UNIT = r'(?:days?|weeks?|months?|years?|din|dino|haft[ae]|hafton|mahin[ae]|mahino|saal|saalon|दिन|दिनों|हफ़्ते|हफ्ते|महीने|महीनों|साल)'
_ODD_REPEAT_RE = re.compile(
    rf'(?:every|har|हर)\s*(?:other|alternate|doosre|दूसरे|[2-9]|[1-9]\d+)\s*{_UNIT}(?!\w)|'
    r'(?<!\w)(?:daily|every\s*day|roz|rozana|har\s+din|हर\s+दिन|रोज़|रोज|quarterly|every\s+quarter|half[\s-]?yearly|fortnightly|har\s+timahi|तिमाही)(?!\w)')


def _read_repeat(text: str) -> str | None:
    low = re.sub(rf'(every|har|हर)\s*1\s*(?={_UNIT})', r'\1 ', text.casefold())
    if _ODD_REPEAT_RE.search(low):
        return None
    if re.search(r'\b(?:every\s+week|weekly|har\s+hafte|har\s+week)\b|हर\s*हफ़्ते|हर\s*हफ्ते', low):
        return 'weekly'
    if re.search(r'\b(?:every\s+month|monthly|har\s+mahine)\b|हर\s*महीने|(?:every|har|हर)\s*\d{1,2}(?:st|nd|rd|th)?\b(?!\s*' + _UNIT + r')|(?:on\s+the\s+)\d{1,2}(?:st|nd|rd|th)\s+of\s+every\s+month', low):
        return 'monthly'
    if re.search(r'\b(?:every\s+year|yearly|annually|har\s+saal)\b|हर\s*साल', low):
        return 'yearly'
    return None


def _read_date(text: str, today: date, *, prefer_future: bool = False) -> tuple[date | None, bool, str | None, str | None]:
    """Return (parsed_date, date_unsure, repeat, precision)."""
    norm = _normalise_numbers(text.casefold())
    repeat = _read_repeat(norm)

    day_match = re.search(r'(?:every|har|हर)\s*(\d{1,2})(?:st|nd|rd|th)?\b(?!\s*' + _UNIT + r')|(?:on\s+the\s+)(\d{1,2})(?:st|nd|rd|th)\s+of\s+every\s+month', norm)
    if day_match:
        day_num = int(day_match.group(1) or day_match.group(2))
        if 1 <= day_num <= 31:
            year, month = today.year, today.month
            if today.day >= min(day_num, monthrange(year, month)[1]):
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
    month_pat = '|'.join(sorted(MONTHS.keys(), key=len, reverse=True))
    dm = re.search(rf'(?<!\w)(\d{{1,2}})(?:st|nd|rd|th)?\s+({month_pat})(?:\s+(\d{{4}}))?(?!\w)', norm)
    if dm:
        d_num = int(dm.group(1))
        m_num = MONTHS[dm.group(2)]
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
        m_num = MONTHS[my.group(1)]
        y_num = int(my.group(2))
        if 1 <= y_num <= 9999:
            return date(y_num, m_num, 1), False, repeat, 'month'

    # A consecutive year pair is a financial year, not a certain month.
    fy = re.search(r'\b(\d{4})-(\d{2}|\d{4})\b', norm)
    if fy and int(fy[2]) == (int(fy[1]) + 1) % (100 if len(fy[2]) == 2 else 10000):
        return None, True, repeat, 'year'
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
    if re.search(r'\b(?:gold|sona|soona|sgb|jewellery|jewelry)\b|सोना|गोल्ड|एसजीबी', low):
        return 'gold'
    if re.search(r'\b(?:24|22|18|14)k\s+(?:ka|ki|ke)\s+sikka\b', low):
        return 'gold'
    if re.search(r'\b(?:property|flat|house|apartment|plot|land|villa|commercial|office|shop)\b|प्रॉपर्टी|मकान|फ्लैट|ज़मीन', low):
        return 'property'
    if re.search(r'\b(?:contact|advisor|adviser|distributor|mfd|chartered accountant|stockbroker|broker|agent|rm)\b|संपर्क', low):
        return 'contact'
    if re.search(r'\b(?:family\s+member|member)\b|सदस्य', low):
        return 'member'
    if re.search(r'\b(?:watch|alert|notify|tell\s+me\s+when)\b|नज़र\s*रखो|तो\s+बता(?:ओ|ना)', low):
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
    # "on 3 January 2027 that ₹65,300 leaves": the day is kept beside the title already.
    cleaned = re.sub(r'^(?:on\s+\d{1,2}\s+\w+(?:\s+\d{4})?\s+that\s+|\d{1,2}\s+\S+(?:\s+\d{4})?\s+को\s+याद\s+दिला\S*\s+कि\s+)', '', cleaned, flags=re.I).strip()
    cleaned = re.sub(r'\s+(?:on\s+every\s+\d+(?:st|nd|rd|th)?|every\s+\w+(?:\s+on\s+\d+\s+\w+)?|har\s+\w+|हर\s+\S+)\s*$', '', cleaned, flags=re.I).strip()
    cleaned = re.sub(r'^(?:on\s+every\s+\d+(?:st|nd|rd|th)?\s+to\s+|to\s+)', '', cleaned, flags=re.I).strip()
    return (cleaned or raw)[:200]


def _open_watch(base: Draft, match) -> Draft:
    """Something was named that this watch cannot be set for: ask, never fall back to the whole portfolio."""
    return {**base, 'watch_kind': None, 'op': 'gt', 'value': None, 'sector': None,
            'scheme_id': match.options[0].key if match.kind == 'one' else None,
            'fund_options': [{'key': o.key, 'label': o.label} for o in match.options]}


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
        query = _watch_subject(re.sub(r'\bexit\s+load\b|एग्ज़िट\s*लोड|\bends?\b|\bover\b|\bfinish\w*', ' ', raw, flags=re.I), ctx)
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
        sector = _match_sector(raw, sector_names(ctx.db))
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
    if pct_match and re.search(r'\b(?:drops?|falls?|rises?|gains?|moves?|change|day|badle|gir\w*|badh\w*)\b|गिर|बढ़|बदलाव|एक\s+दिन', low):
        subject = _watch_subject(raw, ctx)
        if subject:
            # Only the whole portfolio can be watched for a change in one day. A fund was named, so Mira asks what to watch.
            return _open_watch(base, find_funds(ctx.db, ctx.user, subject))
        return {
            **base,
            'watch_kind': 'day_change',
            'op': 'move',
            'value': pct_match.group(1),
            'scheme_id': None,
            'fund_options': [],
            'sector': None,
        }

    # 4. fund_value / family_value
    amounts = _amounts(raw)
    if amounts or re.search(r'\b(?:value|worth|crosses|above|below|portfolio|family)\b|रकम|पोर्टफोलियो', low):
        val = str(amounts[0].value) if len(amounts) == 1 else None
        subject = _watch_subject(raw, ctx)
        match = find_funds(ctx.db, ctx.user, subject) if subject else None
        if match and match.kind == 'none':
            return _open_watch(base, match)
        if match:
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
    # One spelling for "ड़" and "फ़", whichever keyboard typed them.
    raw = unicodedata.normalize('NFC', text or '').strip()
    if not raw:
        return None

    reject_pan(ctx, raw)

    if _QUESTION_RE.search(raw) or _NEGATION_RE.search(raw):
        return None

    today = today_ist(ctx)
    if _REMOVE_RE.search(raw) and not _STARTS_NOTE_RE.search(raw):
        return next(({'kind': 'open', 'href': href, 'sentence_key': 'job.opens_page'}
                     for pattern, href in _OPEN_RULES if pattern.search(raw)), None)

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
            'title': mask_sensitive_digits(_clean_reminder_title(raw)),
            'next_on': parsed_date.isoformat() if parsed_date else None,
            'date_unsure': date_unsure,
            'repeat': repeat or 'none',
            'repeat_unsure': bool(_ODD_REPEAT_RE.search(_normalise_numbers(raw.casefold()))),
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
            'title': mask_sensitive_digits(cleaned[:200]) if cleaned else None,
            'body': cleaned or None,
        }

    kind = _detect_kind(raw)
    if kind is None:      # "add contact Ramesh, needs my permission to call" is about the contact
        for pattern, href in _OPEN_RULES:
            if pattern.search(raw):
                return {'kind': 'open', 'href': href, 'sentence_key': 'job.opens_page'}
    if _NO_ORDER_RE.search(raw) or kind in ('watchlist', 'report') and not _MAKE_RE.search(raw):
        return None

    # Buying/selling/paying/sending money or a message is not a job, except recording gold/property purchases.
    if _DISALLOWED_ACTION_RE.search(raw):
        return None
    if re.search(r'\b(?:buy|invest|purchase|khareed\w*|kharid\w*)\b|खरीद|निवेश', raw, re.I) and kind not in ('gold', 'property'):
        return None

    if not _WISH_RE.search(raw) and not (kind == 'gold' and re.search(r'\bpaid\b', raw, re.I)):
        return None
    if kind is None:
        return None
    if kind in asset_guard.PAGES and (reason := asset_guard.refusal(ctx.db, ctx.user, kind)):
        # The page asks for the asset permission itself. A class that is switched off has no page.
        return {'kind': 'open', 'href': asset_guard.PAGES[kind], 'sentence_key': 'job.opens_page'} if reason == 'consent_needed' else None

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
        amounts = _amounts(after_weight)
        amount_str = str(amounts[0].value) if len(amounts) == 1 else None
        amount_unsure = len(amounts) != 1
        amount_options = [str(a.value) for a in amounts] if len(amounts) > 1 else []
        price_unit = r'(?:g(?:rams?|ms?)?|tolas?|ग्राम|तोला|तोले)(?!\w)'
        price_text = raw.casefold() + '\n' + words_to_digits(raw.casefold().translate(_HINDI_DIGITS), scale=price_unit)
        # "कैरेट" ends in "रेट": Hindi vowel signs are no \w, so the edges name them.
        if re.search(r'(?:(?<![\w\u0900-\u097f])(?:rate|bhav|bhaav|भाव|रेट)(?![\w\u0900-\u097f])|@|(?<!\w)(?:for\s+(?:one|each|1)|each|प्रत्येक)\s+' + price_unit
                     + r'|(?<!\w)(?:ek|one|1|एक)\s+' + price_unit + r'\s+(?:ka|ke|का|के)\s*(?:₹|rs|inr|\d)|(?<!\w)(?:per|a|har|प्रति|हर)\s+(?:(?:\d+(?:\.\d+)?|one|ek|एक)\s+)?' + price_unit
                     + r'|/\s*' + price_unit + r'|' + price_unit + r'\s+(?:ka|ke|का|के)\s+(?:bhav|bhaav|rate|भाव|रेट)(?!\w))', price_text, re.I):
            amount_str, amount_unsure, amount_options = None, True, []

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
        amounts = _amounts(raw)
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
