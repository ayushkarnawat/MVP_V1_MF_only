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
from app.services.mira.resolve import find_funds, read_amounts, read_periods, read_people
from app.services.mira.skills.shared import line
from app.services.mira.templates.doing import TEXTS

_IST = ZoneInfo('Asia/Kolkata')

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

_RELATIVE_ALIASES = ('mummy', 'mama', 'mother', 'mom', 'मम्मी', 'माँ',
                     'papa', 'father', 'dad', 'पापा', 'पिता',
                     'wife', 'husband', 'spouse', 'पत्नी', 'पति',
                     'son', 'beta', 'बेटा', 'daughter', 'beti', 'बेटी')

_QUESTION_RE = re.compile(
    r'\?\s*$|？\s*$|^\s*(?:how much|how many|what|when|where|which|who|whose|why|is there|do i|does|did|can you|tell me|show me|'
    r'kitna|kitne|kitni|kya|kab|kahan|kaun|kiska|kiski|kiske|कितना|कितने|कितनी|क्या|कब|कहाँ|कौन|किस)\b|'
    r'\b(?:how much|how many|kitna|kitne|kitni|कितना|कितने|कितनी)\b',
    re.I,
)

_DISALLOWED_ACTION_RE = re.compile(
    r'\b(?:sell|redeem|withdraw|pay|transfer|send money|send a message|send message|whatsapp|email|sms|becho|bhejo|बेचो|भेजो)\b',
    re.I,
)

_OPEN_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r'\b(?:delete\s+(?:my\s+)?account|close\s+(?:my\s+)?account|account\s+delete|खाता\s+हटा|अकाउंट\s+डिलीट)\b', re.I),
     '/profile/data-privacy'),
    (re.compile(r'\b(?:change\s+(?:my\s+)?(?:phone|mobile|number|email)|update\s+(?:my\s+)?(?:phone|mobile|email)|फोन\s+नंबर\s+बदल)\b', re.I),
     '/profile/personal'),
    (re.compile(r'\b(?:sign|consent|permission|अनुमति|सहमति)\b', re.I),
     '/profile/data-privacy'),
)

_WISH_RE = re.compile(
    r'\b(?:add|record|save|log|create|put|bought|purchased|note|remind|reminder|watch|alert|watchlist|report|generate|'
    r'liya|li|liye|kharida|khareeda|jodo|likho|yaad|banao)\b|'
    r'(?:जोड़ो|लिया|खरीदा|लिखो|याद\s*दिलाना|याद|नोट|रिमाइंडर|वॉचलिस्ट|नज़र\s*रखो|रिपोर्ट|बनाओ)',
    re.I,
)

_PAST_VERB_RE = re.compile(
    r'\b(?:liya|li|liye|kharida|khareeda|kharidi|khareedi|bought|purchased|added|noted|recorded|saved|paid|mila|mili|tha|thi|the)\b|'
    r'(?:लिया|ली|लिये|खरीदा|खरीदी|मिला|मिली|था|थी|थे)',
    re.I,
)

_FUTURE_VERB_RE = re.compile(
    r'\b(?:will|shall|going to|remind|yaad dilana|yaad dila|lena hai|karna hai|dena hai|bharna hai|hoga|hogi|honge)\b|'
    r'(?:याद\s*दिलाना|लेना\s*है|करना\s*है|देना\s*है|होगा|होगी)',
    re.I,
)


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


def _normalise_numbers(text: str) -> str:
    out = text.translate(_HINDI_DIGITS)
    for word, digit in _NUMBER_WORDS.items():
        out = re.sub(r'(?<!\w)' + re.escape(word) + r'(?!\w)', digit, out, flags=re.I)
    return out


def _read_weight_grams(text: str) -> Decimal | None:
    norm = _normalise_numbers(text.casefold())
    match = re.search(r'(\d+(?:\.\d+)?)\s*(grams?|gms?|gm|g|tolas?|tola|ग्राम|तोला|तोले)(?!\w)', norm)
    if not match:
        return None
    qty = Decimal(match.group(1))
    unit = match.group(2)
    if unit.startswith('tola') or unit in ('तोला', 'तोले'):
        return (qty * Decimal('11.6638')).quantize(Decimal('0.0001'))
    return qty


def _read_date(text: str, today: date) -> tuple[date | None, bool, str | None]:
    """Return (parsed_date, date_unsure, repeat)."""
    low = text.casefold()
    repeat: str | None = None
    day_match = re.search(r'(?:every|har|हर)\s*(\d{1,2})(?:st|nd|rd|th)?\b|(?:on\s+the\s+)(\d{1,2})(?:st|nd|rd|th)\s+of\s+every\s+month', low)
    if day_match:
        day_num = int(day_match.group(1) or day_match.group(2))
        if 1 <= day_num <= 31:
            repeat = 'monthly'
            year, month = today.year, today.month
            if today.day > day_num:
                month += 1
                if month > 12:
                    month = 1
                    year += 1
            clamped = min(day_num, monthrange(year, month)[1])
            return date(year, month, clamped), False, repeat

    if re.search(r'\byesterday\b|beeta\s+kal|बीता\s+कल', low):
        return today - timedelta(days=1), False, repeat
    if re.search(r'\btomorrow\b|aane\s+wala\s+kal|आने\s+वाला\s+कल', low):
        return today + timedelta(days=1), False, repeat
    if re.search(r'(?<!\w)(?:kal|कल)(?!\w)', low):
        has_past = bool(_PAST_VERB_RE.search(text))
        has_future = bool(_FUTURE_VERB_RE.search(text))
        if has_past and not has_future:
            return today - timedelta(days=1), False, repeat
        if has_future and not has_past:
            return today + timedelta(days=1), False, repeat
        return None, True, repeat

    periods = read_periods(text, today)
    if periods:
        return periods[0].start, False, repeat

    month_match = re.search(r'\b(\d{4})-(\d{2})\b', low)
    if month_match:
        try:
            return date(int(month_match.group(1)), int(month_match.group(2)), 1), False, repeat
        except ValueError:
            pass
    return None, False, repeat


def _resolve_person(text: str, ctx: Context) -> tuple[str | None, bool, list[str]]:
    members = list(ctx.db.scalars(
        select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id).order_by(HouseholdMember.created_at)
    ))
    memories: dict[str, UUID] = getattr(ctx, 'memories', {}) or {}
    low = text.casefold()
    has_relative_word = any(re.search(r'(?<!\w)' + re.escape(alias) + r'(?!\w)', low) for alias in _RELATIVE_ALIASES)
    try:
        people = read_people(text, members, memories)
    except MiraError:
        if has_relative_word:
            return None, True, [str(m.id) for m in members]
        raise
    if len(people) > 1:
        return None, True, [str(p.member_id) for p in people]
    if len(people) == 1:
        return str(people[0].member_id), False, []
    return None, False, []


def _detect_kind(text: str) -> str | None:
    low = text.casefold()
    if re.search(r'\b(?:watchlist|watch\s+list)\b|वॉचलिस्ट', low):
        return 'watchlist'
    if re.search(r'\b(?:remind|reminder|yaad\s*dila\w*)\b|याद\s*दिलाना|रिमाइंडर', low):
        return 'reminder'
    if re.search(r'\b(?:gold|sona|soona|sgb|jewellery|jewelry)\b|सोना|गोल्ड', low):
        return 'gold'
    if re.search(r'\b(?:property|flat|house|apartment|plot|land|villa|commercial|office|shop)\b|प्रॉपर्टी|मकान|फ्लैट|ज़मीन', low):
        return 'property'
    if re.search(r'\b(?:contact|advisor|adviser|distributor|mfd|chartered accountant|stockbroker|broker|agent|rm)\b|संपर्क', low):
        return 'contact'
    if re.search(r'\b(?:family\s+member|member)\b|सदस्य', low):
        return 'member'
    if re.search(r'\b(?:watch|alert\s+me|tell\s+me\s+when|notify\s+me\s+when)\b|नज़र\s*रखो', low):
        return 'watch'
    if re.search(r'\b(?:report)\b|रिपोर्ट', low):
        return 'report'
    if re.search(r'\b(?:note|journal|likho)\b|नोट|लिखो', low):
        return 'note'
    return None


def read_request(text: str, ctx: Context) -> Draft | None:
    raw = (text or '').strip()
    if not raw:
        return None

    for pattern, href in _OPEN_RULES:
        if pattern.search(raw):
            return {'kind': 'open', 'href': href, 'sentence_key': 'job.opens_page'}

    if _QUESTION_RE.search(raw):
        return None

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

    today = today_ist(ctx)
    member_id, member_unsure, member_options = _resolve_person(raw, ctx)
    amounts = read_amounts(raw)
    amount_str = str(amounts[0].value) if amounts else None
    parsed_date, date_unsure, repeat = _read_date(raw, today)

    base: Draft = {
        'kind': kind,
        'text': raw,
        'member_id': member_id,
        'member_unsure': member_unsure,
        'member_options': member_options,
    }

    if kind == 'gold':
        form = None
        for candidate in ('coin', 'bar', 'jewellery'):
            if re.search(rf'\b{candidate}\b', raw, re.I):
                form = candidate
                break
        if form is None and re.search(r'\bjewelry\b', raw, re.I):
            form = 'jewellery'
        purity_match = re.search(r'\b(24|22|18|14)\s*(?:k|kt|carat|कैरेट)\b', raw, re.I)
        purity_code = f'{purity_match.group(1)}k' if purity_match else '24k'
        purity_unsure = purity_match is None
        grams = _read_weight_grams(raw)
        name = f'Gold {form}' if form else 'Gold'
        return {
            **base,
            'gold_type': 'physical' if (grams is not None or form is not None or 'gold' in raw.casefold() or 'सोना' in raw) else None,
            'name': name,
            'form': form,
            'quantity': str(grams) if grams is not None else None,
            'purity_code': purity_code,
            'purity_unsure': purity_unsure,
            'acquired_on': parsed_date.isoformat() if parsed_date else None,
            'date_unsure': date_unsure,
            'amount_paid': amount_str,
        }

    if kind == 'property':
        prop_type = None
        for candidate in ('flat', 'house', 'plot', 'office', 'shop', 'agricultural', 'land'):
            if re.search(rf'\b{candidate}\b', raw, re.I):
                prop_type = 'land_other' if candidate == 'land' else candidate
                break
        pin_match = re.search(r'\b([1-9][0-9]{5})\b', raw)
        return {
            **base,
            'type': prop_type,
            'pin': pin_match.group(1) if pin_match else None,
            'purchase_price': amount_str,
            'purchase_month': parsed_date.isoformat() if parsed_date else None,
            'date_unsure': date_unsure,
        }

    if kind == 'member':
        rel = None
        for key, words in (
            ('spouse', ('wife', 'husband', 'spouse', 'पत्नी', 'पति')),
            ('parent', ('mother', 'mummy', 'father', 'papa', 'parent', 'माँ', 'मम्मी', 'पापा')),
            ('child', ('son', 'daughter', 'child', 'बेटा', 'बेटी')),
            ('sibling', ('brother', 'sister', 'sibling', 'भाई', 'बहन')),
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

    if kind == 'note':
        cleaned = re.sub(r'^(?:add\s+a?\s*note|note|likho|नोट|लिखो)\s*:?\s*', '', raw, flags=re.I).strip()
        return {**base, 'title': cleaned[:200] if cleaned else None, 'body': cleaned or None}

    if kind == 'reminder':
        return {
            **base,
            'title': raw[:200],
            'next_on': parsed_date.isoformat() if parsed_date else None,
            'date_unsure': date_unsure,
            'repeat': repeat or 'none',
        }

    if kind == 'watchlist':
        match = find_funds(ctx.db, ctx.user, raw)
        scheme_id = match.options[0].key if match.kind == 'one' else None
        return {
            **base,
            'scheme_id': scheme_id,
            'fund_options': [{'key': o.key, 'label': o.label} for o in match.options],
            'alerts': True,
        }

    if kind == 'watch':
        return {
            **base,
            'condition': raw,
            'skill_key': 'custom',
            'inputs': {},
        }

    if kind == 'report':
        report_kind = 'tax' if re.search(r'\btax\b|टैक्स', raw, re.I) else 'journal' if re.search(r'\bjournal\b|जर्नल', raw, re.I) else None
        return {**base, 'report_kind': report_kind}

    return None
