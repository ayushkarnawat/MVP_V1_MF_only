"""Check before I press (package 43): read-only check of an order ticket from on-device OCR lines."""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import Relationship, SchemePlanType
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.journal.notes import NoteLinkIn
from app.services.journal.search import search_notes
from app.services.mira import sheet
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day as format_day, rupees
from app.services.mira.resolve import find_funds, read_amounts
from app.services.mira.schemas import (
    Block,
    Field,
    FigureBlock,
    Lang,
    Option,
    QuoteBlock,
    Row,
    RowsBlock,
    SentenceBlock,
    WideSheet,
)
from app.services.mira.status import load_status
from app.services.mira.templates import say
from app.services.tax.lots import build_lots
from app.services.tax.rules import NoTaxRule
from app.services.tax.whatif import run_whatif
from app.services.tax.whatif_exit_load import exit_load_for
from app.services.tax.whatif_lots import WhatIfInputError
from app.services.tax.whatif_schemas import SellIn, WhatIfRequest

_HINDI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')

_PAYMENT_RE = re.compile(
    r'\botp\b|one[\s-]*time[\s-]*password|resend\s+otp|enter\s+otp|enter\s+(?:the\s+)?code\s+sent\s+to|ओटीपी|'
    r'\b(?:debit|credit)\s+card\b|\bcard\s+(?:no|number|details)\b|\bcvv\b|\bcvc\b|'
    r'\bvalid\s+thru\b|\bexpiry\b|'
    r'(?<!\d)3[47]\d{2}[\s-]?\d{6}[\s-]?\d{5}(?!\d)|'
    r'(?<!\d)\d{4}(?:[\s-]\d{4}){2,3}(?:[\s-]\d{1,3})?(?!\d)|'
    r'(?<!\d)\d{13,19}(?!\d)|कार्ड|\bupi\s*pin\b|\bmpin\b|\benter\s+pin\b|\bnet\s*banking\b|'
    r'\bpay\s+using\b|\bpayment\s+(?:gateway|method|details)\b|\brazorpay\b|\bbilldesk\b',
    re.I,
)
_OTP_HINT_RE = re.compile(r'\b(?:verify|otp)\b|कोड|ओटीपी', re.I)
_OTP_CODE_RE = re.compile(r'(?:^|\s)\d(?: ?\d){3,7}(?:\s|$)')
_SIP_RE = re.compile(r'\bsip\b|systematic\s+investment|monthly\s+install?ment|एसआईपी|मासिक|किस्त', re.I)
_SELL_RE = re.compile(r'\bsell\b|\bredeem(?:ing)?\b|\bredemption\b|\bwithdraw(?:al)?\b|\bswitch\s+out\b|रिडीम|बेच|निकासी', re.I)
_BUY_RE = re.compile(r'\bbuy\b|\bpurchase\b|\binvest\b|\blump\s*sum\b|खरीद|निवेश', re.I)
_UNITS_RE = re.compile(
    r'(?:units?(?:\s+to\s+redeem)?\s*[:=-]?\s*(\d+(?:,\d+)*(?:\.\d+)?)|(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:units?|यूनिट))',
    re.I,
)
_IGNORE_VALUE_LINE_RE = re.compile(
    r'\b(?:nav|current\s+value|available\s+units?|balance)\b|एनएवी|मौजूदा\s+मूल्य|उपलब्ध\s+यूनिट|बैलेंस',
    re.I,
)
_AMOUNT_LABEL_RE = re.compile(
    r'\b(?:amount|redeem(?:\s+amount)?|investment(?:\s+amount)?|sip\s+amount|order\s+amount)\b|रकम|राशि',
    re.I,
)
_ORDER_WORD_RE = re.compile(r'\b(?:sell|redeem|withdraw|buy|purchase|invest|sip|lump\s*sum)\b|निवेश|किस्त|रिडीम|एसआईपी', re.I)
_CODE_HINT_RE = re.compile(r'\benter\b.*\bcode\b|^\s*(?:security\s+|verification\s+)?code\s*:?\s*$|कोड\s+(?:डालें|दर्ज)', re.I)
_LONE_CODE_RE = re.compile(r'\s*\d(?: ?\d){3,7}\s*')
_UNITS_LABEL_RE = re.compile(r'\b(?:units?\s+to\s+redeem|redeem\s+units?|units?)\b|यूनिट', re.I)
_BARE_NUM_RE = re.compile(r'(?<![\w./-])(\d+(?:,\d+)*(?:\.\d+)?)(?![\w./-])')
_FOLIO_RE = re.compile(
    r'(?:folio|फ़ोलियो)\s*(?:no\.?|number|#|:)?\s*([*\dxX/ \t-]{3,24})',
    re.I,
)
_DAY_RE = re.compile(
    r'(?:(?:every|on|date|day|तारीख)\s*[:=-]?\s*(\d{1,2})(?:st|nd|rd|th)?\b|'
    r'\b(\d{1,2})(?:st|nd|rd|th)\s+(?:of\s+every\s+month|every\s+month))',
    re.I,
)
_FUND_HINT_RE = re.compile(
    r'\b(?:fund|equity|cap|debt|liquid|hybrid|nifty|index|elss|tax\s*saver|direct|regular|growth|idcw|flexi|mid|small|large)\b|फंड',
    re.I,
)
_CTA_RE = re.compile(
    r'^(?:confirm(?:\s+\w+)?|redeem(?:\s+now)?|place\s+order|start\s+sip|invest(?:\s+now)?|proceed|submit|pay(?:\s+now)?|कन्फर्म)$',
    re.I,
)
_SKIP_FUND_LINE_RE = re.compile(
    r'^(?:folio|फ़ोलियो|amount|रकम|units?|यूनिट|date|तारीख|plan|प्लान|action|sip|sell|buy|redeem|nav|current\s+value|available\s+units?|balance)\b',
    re.I,
)

_ACTION_LABELS = {
    'en': {'sell': 'Sell / Redeem', 'buy': 'Buy', 'sip': 'SIP', 'payment': 'Payment'},
    'hi': {'sell': 'बिक्री / रिडीम', 'buy': 'खरीद', 'sip': 'SIP', 'payment': 'भुगतान'},
}
_FIELD_LABELS = {
    'en': {
        'action': 'Action', 'fund': 'Fund', 'plan': 'Plan', 'folio': 'Folio', 'person': 'Person',
        'amount': 'Amount', 'units': 'Units', 'day': 'SIP day', 'cta': 'Button', 'card': 'Card / OTP',
    },
    'hi': {
        'action': 'काम', 'fund': 'फंड', 'plan': 'प्लान', 'folio': 'फ़ोलियो', 'person': 'किसका',
        'amount': 'रकम', 'units': 'यूनिट', 'day': 'SIP तारीख़', 'cta': 'बटन', 'card': 'कार्ड / OTP',
    },
}
_TITLES = {
    'en': ('Check before you press', 'Facts from your portfolio, not advice'),
    'hi': ('दबाने से पहले जाँच', 'आपके पोर्टफोलियो के तथ्य, सलाह नहीं'),
}


def _units(value: Decimal, language: Lang) -> str:
    # normalize() alone writes 10 as 1E+1
    return f"{value.normalize():,f} {'यूनिट' if language == 'hi' else 'units'}"


@dataclass(frozen=True)
class Order:
    kind: Literal['sell', 'buy', 'sip', 'payment']
    fund: str | None
    plan: Literal['direct', 'regular'] | None
    folio_tail: str | None
    amount: Decimal | None
    units: Decimal | None
    unsure: tuple[str, ...]
    day: int | None = None
    cta: str | None = None
    person: str | None = None
    folio_full: str | None = None  # all digits, when the number was not hidden


def _norm(text: str) -> str:
    return text.translate(_HINDI_DIGITS)


def _is_payment(lines: Sequence[str]) -> bool:
    norm_lines = [_norm(line).strip() for line in lines if line and line.strip()]
    if any(_PAYMENT_RE.search(line) for line in norm_lines):
        return True
    for i, line in enumerate(norm_lines):
        if _OTP_HINT_RE.search(line):
            for adj in norm_lines[max(0, i - 1):min(len(norm_lines), i + 2)]:
                if _FOLIO_RE.search(adj) or '₹' in adj:
                    continue
                if _OTP_CODE_RE.search(adj):
                    return True
        if _CODE_HINT_RE.search(line) and any(_LONE_CODE_RE.fullmatch(near) for near in norm_lines[max(0, i - 3):i + 4]):
            return True
    return False


def _extract_amounts_and_units(
    norm_lines: list[str],
) -> tuple[Decimal | None, Decimal | None, list[str]]:
    amount_candidates: list[Decimal] = []
    unit_candidates: list[Decimal] = []
    unlabelled_numbers: list[str] = []
    rupees_alone: list[Decimal] = []
    # A label often stands on its own line, with its value on the next one.
    waiting: str | None = None

    for line in norm_lines:
        if _CTA_RE.match(line) and not _AMOUNT_LABEL_RE.fullmatch(line):
            waiting = None
            continue
        if _IGNORE_VALUE_LINE_RE.search(line) or _FOLIO_RE.search(line):
            label = 'ignore'
        elif _UNITS_LABEL_RE.search(line):
            label = 'units'
        elif _AMOUNT_LABEL_RE.search(line):
            label = 'amount'
        else:
            label = None
        numbers = [Decimal(m.group(1).replace(',', '')) for m in _BARE_NUM_RE.finditer(line)]
        scaled = [a.value for a in read_amounts(line) if a.value > 0]
        if not numbers and not scaled:
            waiting = label
            continue
        meaning, waiting = label or waiting, None
        if meaning == 'ignore':
            continue
        if meaning == 'units':
            found = [Decimal((m.group(1) or m.group(2)).replace(',', '')) for m in _UNITS_RE.finditer(line)] or numbers
            unit_candidates.extend(value for value in found if value > 0)
        elif meaning == 'amount' or (scaled and _ORDER_WORD_RE.search(line)):
            amount_candidates.extend(scaled or [value for value in numbers if value > 0])
        elif scaled:
            rupees_alone.extend(scaled)
        elif not _DAY_RE.search(line) and re.fullmatch(r'\s*\d+(?:,\d+)*(?:\.\d+)?\s*', line):
            unlabelled_numbers.append(line.strip())

    if rupees_alone and not amount_candidates and not unit_candidates:
        # Many apps show the order as one large "₹10,000". Two of them, and Mira asks.
        amount_candidates = rupees_alone

    unsure: list[str] = []
    amount: Decimal | None = None
    units: Decimal | None = None

    if len(amount_candidates) == 1:
        amount = amount_candidates[0]
    elif len(amount_candidates) > 1:
        unsure.append('amount')

    if len(unit_candidates) == 1:
        units = unit_candidates[0]
    elif len(unit_candidates) > 1:
        unsure.append('units')

    if (amount is None and units is None) or (unlabelled_numbers and 'amount' not in unsure):
        if 'amount' not in unsure:
            unsure.append('amount')

    return amount, units, unsure


def read_order(lines: Sequence[str]) -> Order:
    """Parse on-device OCR lines into an Order. Keeps nothing from card/payment/OTP screens."""
    if _is_payment(lines):
        return Order(kind='payment', fund=None, plan=None, folio_tail=None, amount=None, units=None, unsure=())

    norm_lines = [_norm(line).strip() for line in lines if line and line.strip()]
    joined = '\n'.join(norm_lines)

    kind: Literal['sell', 'buy', 'sip', 'payment'] = 'buy'
    action_patterns = (('sip', _SIP_RE), ('sell', _SELL_RE), ('buy', _BUY_RE))
    headings = [ln for ln in norm_lines if any(p.fullmatch(ln) for _, p in action_patterns)
                or _CTA_RE.fullmatch(ln) and any(p.search(ln) for _, p in action_patterns)]
    candidates = headings or [ln for ln in norm_lines if not re.search(r'exit\s+load|within|anytime|will\s+continue', ln, re.I)]
    actions = {key for ln in candidates for key, pattern in action_patterns if pattern.search(ln)}
    if actions == {'buy'} and headings and all(re.fullmatch(r'invest(?:\s+now)?|निवेश', ln, re.I) for ln in headings) and any(_SIP_RE.search(ln) for ln in norm_lines
                                if not re.search(r'exit\s+load|within|anytime|will\s+continue', ln, re.I)):
        actions = {'sip'}
    if len(actions) == 1:
        kind = next(iter(actions))

    # Both tabs on one page, or a sale with an Invest button: which one is pressed cannot be seen.
    said = [ln for ln in norm_lines if not re.search(r'exit\s+load|within|anytime|will\s+continue', ln, re.I)]
    once = any(re.search(r'\bone[- ]?time\b|\blump\s*sum\b|एकमुश्त', ln, re.I) for ln in said)
    sale = any(_SELL_RE.search(ln) for ln in said)
    buying = any(_CTA_RE.fullmatch(ln) and _BUY_RE.search(ln) for ln in said)
    if once and any(_SIP_RE.search(ln) for ln in said) or sale and (kind == 'buy' or buying):
        actions = {'buy', 'sip', 'sell'}

    amount, units, value_unsure = _extract_amounts_and_units(norm_lines)

    plan: Literal['direct', 'regular'] | None = None
    if re.search(r'\bdirect\b|डायरेक्ट', joined, re.I):
        plan = 'direct'
    elif re.search(r'\bregular\b|रेगुलर', joined, re.I):
        plan = 'regular'

    folio_match = _FOLIO_RE.search(joined)
    folio_tail, folio_full = _folio_parts(folio_match.group(1) if folio_match else '')

    sip_day: int | None = None
    if kind == 'sip':
        day_match = _DAY_RE.search(joined)
        if day_match:
            candidate = int(day_match.group(1) or day_match.group(2))
            if 1 <= candidate <= 31:
                sip_day = candidate

    cta: str | None = None
    fund: str | None = None
    for line in norm_lines:
        if cta is None and _CTA_RE.match(line):
            cta = line
            continue
        if _SKIP_FUND_LINE_RE.match(line):
            continue
        if fund is None and _FUND_HINT_RE.search(line):
            fund = line

    if fund is None:
        for line in norm_lines:
            if line != cta and not _SKIP_FUND_LINE_RE.match(line) and re.search(r'[A-Za-z]{3,}', line):
                if not _SELL_RE.fullmatch(line) and not _BUY_RE.fullmatch(line) and not _SIP_RE.fullmatch(line):
                    fund = line
                    break

    unsure: list[str] = []
    if len(actions) != 1:
        unsure.append('action')
    if fund is None:
        unsure.append('fund')
    for u in value_unsure:
        if u not in unsure:
            unsure.append(u)

    return Order(
        kind=kind,
        fund=fund,
        plan=plan,
        folio_tail=folio_tail,
        amount=amount,
        units=units,
        unsure=tuple(unsure),
        day=sip_day,
        cta=cta,
        folio_full=folio_full,
    )


_ORDER_LINE_RE = re.compile(r'^(?:(?:start|place|confirm|review|new|your)\s+)*(?:sip|sell|redeem|redemption|withdraw|buy|purchase|invest|switch(?:\s+out)?|lump\s*sum)'
                            r'(?:\s+(?:units?|now|order|amount|fund|funds|more|details|summary|request))*$', re.I)
_ORDER_LABEL_RE = re.compile(r'\b(?:order\s+(?:amount|value|type|summary|details)|units?\s+to\s+redeem|redeem\s+(?:amount|units?)|sip\s+(?:amount|date)|investment\s+amount)\b', re.I)


_HOLDINGS_HEAD_RE = re.compile(r'(?:invested|current(?:\s+value)?|market\s+value|profit|p\s*&\s*l|gain|returns?|fund|scheme|निवेश|मौजूदा\s+मूल्य|लाभ|फंड)', re.I)


def is_order(lines: Sequence[str]) -> bool:
    """An order or a payment page, not a list of holdings or any other picture."""
    norm = [_norm(line).strip() for line in lines if line and line.strip()]
    heads = len({line for line in norm if _HOLDINGS_HEAD_RE.fullmatch(line)})
    if _is_payment(lines):
        return heads < 2        # an account number above a list of holdings does not make it a payment page
    for line in norm:
        if line == 'निवेश' and heads > 1:
            continue            # the heading of a column, "invested"
        if _CTA_RE.fullmatch(line) or _ORDER_LINE_RE.fullmatch(line) or _ORDER_LABEL_RE.search(line):
            return True
        if any(pattern.fullmatch(line) for pattern in (_SIP_RE, _SELL_RE, _BUY_RE)):
            return True
    return False


def _folio_parts(raw: str) -> tuple[str | None, str | None]:
    digits = re.sub(r'\D', '', raw)
    if len(digits) < 3:
        return None, None
    hidden = re.search(r'[*xX•]', raw) is not None
    return digits[-4:], digits if len(digits) >= 6 and not hidden else None


_PLAN_IN_NAME_RE = re.compile(r'(?<!\w)(direct|regular|डायरेक्ट|रेगुलर)(?!\w)', re.IGNORECASE)


def _order_from_fields(fields: dict[str, str]) -> Order:
    if any(k in fields for k in ('card', 'otp')) or _is_payment(list(fields.values())):
        return Order(kind='payment', fund=None, plan=None, folio_tail=None, amount=None, units=None, unsure=())

    action_raw = _norm(fields.get('action', ''))
    kind: Literal['sell', 'buy', 'sip', 'payment'] = 'buy'
    if _SIP_RE.search(action_raw):
        kind = 'sip'
    elif _SELL_RE.search(action_raw):
        kind = 'sell'

    fund = fields.get('fund', '').strip() or None
    plan_raw = fields.get('plan', '').strip().casefold()
    plan: Literal['direct', 'regular'] | None = (
        'direct' if 'direct' in plan_raw else 'regular' if 'regular' in plan_raw else None
    )
    # The name chosen last says it best: "Nova Flexi Cap Regular Growth" answers the question about the plan.
    named = _PLAN_IN_NAME_RE.search(fund or '')
    if named:
        plan = 'direct' if named.group(1).casefold() in ('direct', 'डायरेक्ट') else 'regular'

    folio_tail, folio_full = _folio_parts(_norm(fields.get('folio', '')))

    amount: Decimal | None = None
    raw_amount = _norm(fields.get('amount', '')).replace(',', '').replace('₹', '').strip()
    if raw_amount:
        parsed = read_amounts(fields.get('amount', ''))
        if parsed and parsed[0].value > 0:
            amount = parsed[0].value
        else:
            try:
                val = Decimal(raw_amount)
                if val > 0:
                    amount = val
            except InvalidOperation:
                amount = None

    units: Decimal | None = None
    raw_units = _norm(fields.get('units', '')).replace(',', '').strip()
    if raw_units:
        try:
            val = Decimal(re.sub(r'[^\d.]', '', raw_units))
            if val > 0:
                units = val
        except InvalidOperation:
            units = None

    sip_day: int | None = None
    raw_day = _norm(fields.get('day', '')).strip()
    if raw_day.isdigit() and 1 <= int(raw_day) <= 31:
        sip_day = int(raw_day)

    unsure: list[str] = []
    if fund is None:
        unsure.append('fund')
    if amount is None and units is None:
        unsure.append('amount')

    return Order(
        kind=kind,
        fund=fund,
        plan=plan,
        folio_tail=folio_tail,
        amount=amount,
        units=units,
        unsure=tuple(unsure),
        day=sip_day,
        cta=fields.get('cta', '').strip() or None,
        person=fields.get('person', '').strip() or None,
        folio_full=folio_full,
    )


def _payment_sheet(language: Lang) -> WideSheet:
    title, subtitle = _TITLES[language]
    labels = _FIELD_LABELS[language]
    msg = say('order.do_not_read', language)
    fields = [
        Field(key='action', label=labels['action'], value=_ACTION_LABELS[language]['payment'], kind='text', unsure=False),
        Field(key='card', label=labels['card'], value='•••• •••• ••••', kind='text', unsure=False),
    ]
    sentence = SentenceBlock(type='sentence', text=msg, plain=msg)
    return WideSheet(
        sheet='order',
        id='order-check',
        title=title,
        subtitle=subtitle,
        left=[sentence],
        right=[sentence],
        fields=fields,
    )


def _heavy_day_total(db: Session, user: User, day_of_month: int, today: date) -> Decimal | None:
    try:
        from app.services.mira import outgoings
    except ImportError:
        return None
    month_fn = getattr(outgoings, 'month', None)
    if month_fn is None:
        return None
    result = month_fn(db, user, today.strftime('%Y-%m'), None)
    for d in result.days:
        if d.on.day == day_of_month:
            return d.total
    return None


def _match_user_folios(
    db: Session,
    adult_member_ids: list[UUID],
    folio_tail: str,
    *,
    scheme_id: UUID | None = None,
) -> list[Folio]:
    if not adult_member_ids:
        return []
    stmt = select(Folio).where(Folio.household_member_id.in_(adult_member_ids))
    if scheme_id is not None:
        stmt = stmt.where(Folio.scheme_id == scheme_id)
    folios = db.scalars(stmt.order_by(Folio.id)).all()
    matches: list[Folio] = []
    for folio in folios:
        digits = re.sub(r'\D', '', folio.folio_number or '')
        if digits.endswith(folio_tail) or (folio.folio_number or '').endswith(folio_tail):
            matches.append(folio)
    return matches


def _holds_direct_sibling(db: Session, adult_member_ids: list[UUID], scheme: Scheme | None, fund_text: str | None) -> bool:
    if not adult_member_ids:
        return False
    held_schemes = db.scalars(
        select(Scheme).join(Folio, Folio.scheme_id == Scheme.id).where(
            Folio.household_member_id.in_(adult_member_ids),
            Scheme.plan_type == SchemePlanType.DIRECT,
        )
    ).all()
    if not held_schemes:
        return False
    if scheme is not None:
        for held in held_schemes:
            if scheme.family_key and held.family_key == scheme.family_key:
                return True
            if scheme.base_name and held.base_name == scheme.base_name and held.amc_name == scheme.amc_name:
                return True
    if fund_text:
        base_hint = re.sub(r'\b(?:regular|direct|plan|growth|idcw)\b', '', fund_text, flags=re.I).strip().casefold()
        for held in held_schemes:
            if base_hint and (base_hint in held.name.casefold() or (held.base_name and held.base_name.casefold() in base_hint)):
                return True
    return False


def _held_back_rows(blocked, language: Lang) -> list[Row]:
    rows: list[Row] = []
    for item in blocked:
        amount = _units(Decimal(item.units), language)
        if item.reason == 'elss_lock_in' and item.until:
            rows.append(Row(label=say('order.locked', language, value=amount, date=format_day(item.until, language)), mark='x'))
        elif item.reason == 'pledged':
            rows.append(Row(label=say('order.pledged', language, value=amount), mark='x'))
        else:
            rows.append(Row(label=say('order.tax_unknown', language), mark='q'))
    return rows


def check_order(
    db: Session,
    user: User,
    *,
    lines: Sequence[str] | None = None,
    fields: dict[str, str] | None = None,
    today: date | None = None,
) -> WideSheet:
    status = load_status(db, user)
    language: Lang = status.language
    today = today or today_ist()

    order = read_order(lines) if lines is not None else _order_from_fields(fields or {})
    if order.kind == 'payment':
        return _payment_sheet(language)

    title, subtitle = _TITLES[language]
    labels = _FIELD_LABELS[language]
    adult_members = [
        m for m in db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id)).all()
        if m.relationship != Relationship.CHILD
    ]
    adult_ids = [m.id for m in adult_members]
    member_names = {m.id: m.name for m in adult_members}

    scheme: Scheme | None = None
    fund_options: list[Option] = []
    fund_unsure = 'fund' in order.unsure
    if order.fund:
        match = find_funds(db, user, order.fund)
        if match.kind == 'one':
            try:
                scheme = db.get(Scheme, UUID(match.options[0].key))
            except ValueError:
                scheme = None
        elif match.kind == 'choose':
            fund_unsure = True
            fund_options = [Option(key=o.key, label=o.label) for o in match.options]
        else:
            fund_unsure = True
        if scheme is not None and order.kind in ('buy', 'sip') and order.plan is None and scheme.family_key:
            # The screen does not say direct or regular. Taking the one they hold would hide a regular plan from them.
            family = list(db.scalars(select(Scheme).where(
                Scheme.family_key == scheme.family_key, Scheme.is_active.is_(True)).order_by(Scheme.name)))
            if len({s.plan_type for s in family}) > 1:
                fund_unsure = True
                fund_options = [Option(key=str(s.id), label=s.name) for s in family
                                if scheme.option_kind is None or s.option_kind in (scheme.option_kind, None)]
                scheme = None

    folio_matches = (
        _match_user_folios(db, adult_ids, order.folio_tail, scheme_id=scheme.id if scheme else None)
        if order.folio_tail
        else []
    )
    same_ending = len(folio_matches)
    if order.folio_full:
        # A number shown in full must fit in full; a screen may leave out the part after the slash.
        folio_matches = [f for f in folio_matches if re.sub(r'\D', '', f.folio_number or '').endswith(order.folio_full)] or [
            f for f in _match_user_folios(db, adult_ids, '', scheme_id=scheme.id if scheme else None)
            if re.sub(r'\D', '', f.folio_number or '').startswith(order.folio_full)
        ]
    folio_foreign = bool(order.folio_tail and not folio_matches)
    folio_ambiguous = len(folio_matches) > 1
    matched_folio = folio_matches[0] if len(folio_matches) == 1 else None

    checks: list[Row] = []
    right_blocks: list[Block] = []
    left_blocks: list[Block] = [
        SentenceBlock(
            type='sentence',
            text=say('picture.not_stored', language),
            plain=say('picture.not_stored', language),
        )
    ]

    if folio_foreign:
        checks.append(Row(label=say('order.other_folio', language), mark='x'))
    elif folio_ambiguous:
        checks.append(Row(label=say('ask.which', language), mark='ask'))

    if fund_unsure:
        checks.append(Row(label=say('ask.which_fund', language), mark='ask'))

    if {'action', 'amount', 'units'} & set(order.unsure):
        checks.append(Row(label=say('ask.which', language), mark='ask'))

    is_regular = order.plan == 'regular' or (scheme is not None and scheme.plan_type == SchemePlanType.REGULAR)
    if is_regular and _holds_direct_sibling(db, adult_ids, scheme, order.fund):
        checks.append(Row(label=say('order.regular_plan', language), mark='q'))

    if order.kind == 'sip' and order.day is not None:
        heavy = _heavy_day_total(db, user, order.day, today)
        if heavy is not None and heavy > 0:
            checks.append(
                Row(
                    label=say('order.heavy_day', language, total=rupees(heavy), day=str(order.day)),
                    mark='q',
                )
            )

    person_field: Field | None = None
    if order.kind == 'sell' and scheme is not None and not folio_foreign and not folio_ambiguous:
        target_member_id: UUID | None = matched_folio.household_member_id if matched_folio else None
        holding_folios = db.scalars(
            select(Folio).where(
                Folio.household_member_id.in_(adult_ids),
                Folio.scheme_id == scheme.id,
            ).order_by(Folio.id)
        ).all()
        holding_member_ids = list(dict.fromkeys(f.household_member_id for f in holding_folios))

        if target_member_id is None:
            if order.person:
                for mid in holding_member_ids:
                    if str(mid) == order.person or member_names[mid].casefold() == order.person.casefold():
                        target_member_id = mid
                        break
            if target_member_id is None and len(holding_member_ids) == 1:
                target_member_id = holding_member_ids[0]
            elif target_member_id is None and len(holding_member_ids) > 1:
                checks.append(Row(label=say('order.whose_folio', language), mark='ask'))
                person_field = Field(
                    key='person',
                    label=labels['person'],
                    value=None,
                    kind='choice',
                    options=[Option(key=str(mid), label=member_names[mid]) for mid in holding_member_ids],
                    unsure=True,
                )

        if target_member_id is not None:
            target_name = member_names[target_member_id]
            if person_field is None:
                person_field = Field(
                    key='person',
                    label=labels['person'],
                    value=target_name,
                    kind='choice' if len(holding_member_ids) > 1 else 'person',
                    options=[Option(key=str(mid), label=member_names[mid]) for mid in holding_member_ids] if len(holding_member_ids) > 1 else None,
                    unsure=False,
                )
            lots = build_lots(db, member_id=target_member_id, scheme_id=scheme.id, as_of=today)
            if matched_folio is not None:
                lots = [lot for lot in lots if lot.folio_id == matched_folio.id]
            held_units = sum((lot.units for lot in lots), Decimal('0'))

            units_known = order.units is not None and 'units' not in order.unsure
            amount_known = order.amount is not None and not {'amount', 'units'} & set(order.unsure)
            if units_known and order.units > held_units:
                checks.append(
                    Row(
                        label=f"{target_name}: {say('order.not_enough', language, value=_units(held_units, language))}",
                        mark='x',
                    )
                )
            elif units_known or amount_known:  # nothing is worked out from a number Mira is not sure of
                sell_req = SellIn(
                    scheme_id=scheme.id,
                    folio_id=matched_folio.id if matched_folio else None,
                    by='units' if order.units is not None else 'amount',
                    value=order.units if order.units is not None else order.amount,
                )
                try:
                    whatif = run_whatif(
                        db,
                        WhatIfRequest(member_id=target_member_id, sale_date=today, sells=[sell_req]),
                    )
                except NoTaxRule:
                    checks.append(Row(label=say('order.tax_unknown', language), mark='q'))
                except WhatIfInputError as exc:
                    held_back = exc.ctx.get('blocked') or []
                    if exc.code == 'sale_over_holding' and held_back:
                        checks.extend(_held_back_rows(held_back, language))
                    elif exc.code == 'sale_over_holding':
                        checks.append(
                            Row(
                                label=f"{target_name}: {say('order.not_enough', language, value=_units(held_units, language))}",
                                mark='x',
                            )
                        )
                    elif exc.code == 'recent_price_missing':
                        checks.append(Row(label=say('order.no_price', language), mark='q'))
                    else:
                        checks.append(Row(label=say('error.figure_check', language), mark='q'))
                else:
                    checks.extend(_held_back_rows(whatif.blocked or [], language))

                    if whatif.withheld is not None:
                        reason = whatif.withheld.reason
                        if reason == 'exit_load_unknown':
                            checks.append(Row(label=say('order.load_unknown', language), mark='q'))
                        elif reason == 'recent_price_missing':
                            checks.append(Row(label=say('order.no_price', language), mark='q'))
                        else:
                            checks.append(Row(label=say('order.tax_unknown', language), mark='q'))
                    elif whatif.costs is not None:
                        if whatif.costs.tax_total is None:
                            checks.append(Row(label=say('order.tax_unknown', language), mark='q'))
                        else:
                            sale_val = Decimal(whatif.costs.sale_value)
                            exit_load = Decimal(whatif.costs.exit_load)
                            stt = Decimal(whatif.costs.stt)
                            tax_total = Decimal(whatif.costs.tax_total)
                            receive = sale_val - exit_load - stt - tax_total
                            caption = f"{say('order.receive', language)} ({target_name})"
                            right_blocks.append(
                                FigureBlock(
                                    type='figure',
                                    value=rupees(receive),
                                    tone='plain',
                                    caption=caption,
                                    plain=f'{caption}: {rupees(receive)}',
                                )
                            )
                            if exit_load > 0:
                                checks.append(
                                    Row(
                                        label=say('order.exit_load', language, load=rupees(exit_load)),
                                        mark='nn',
                                        mark_text=rupees(exit_load),
                                    )
                                )
                            else:
                                _ = exit_load_for(db, scheme.id, today)
                            if matched_folio is not None:
                                checks.append(Row(label=f"{target_name}: {say('order.folio_ok', language)}", mark='ok'))

    if scheme is not None and not folio_foreign and status.consent.get('mira_journal'):
        notes = search_notes(db, user_id=user.id, link=NoteLinkIn('scheme', str(scheme.id)), today=today)
        if not notes:
            notes = search_notes(db, user_id=user.id, q=scheme.name, today=today)
        for note in notes[:2]:
            note_text = note.title or note.excerpt
            left_blocks.append(
                QuoteBlock(
                    type='quote',
                    kind='note',
                    text=note_text,
                    small=format_day(note.note_date, language),
                    plain=note_text,
                )
            )

    if checks:
        right_blocks.append(
            RowsBlock(
                type='rows',
                style='checks',
                rows=checks,
                plain='; '.join(r.label for r in checks),
            )
        )

    out_fields = [
        Field(
            key='action',
            label=labels['action'],
            value=_ACTION_LABELS[language][order.kind],
            kind='text',
            unsure='action' in order.unsure,
        ),
        Field(
            key='fund',
            label=labels['fund'],
            value=scheme.name if scheme else order.fund,
            kind='choice' if fund_options else 'text',
            options=fund_options or None,
            unsure=fund_unsure,
        ),
    ]
    if order.plan is not None or scheme is not None:
        plan_val = order.plan or (
            'direct' if scheme and scheme.plan_type == SchemePlanType.DIRECT else 'regular' if scheme else None
        )
        out_fields.append(Field(key='plan', label=labels['plan'], value=plan_val, kind='text', unsure=False))
    if order.folio_tail is not None:
        if folio_ambiguous:
            out_fields.append(
                Field(
                    key='folio',
                    label=labels['folio'],
                    value=f'****{order.folio_tail}',
                    kind='choice',
                    options=[
                        Option(key=f.folio_number, label=f'{f.folio_number} ({member_names[f.household_member_id]})')
                        for f in folio_matches
                    ],
                    unsure=True,
                )
            )
        else:
            out_fields.append(Field(
                key='folio', label=labels['folio'], kind='text', unsure=folio_foreign,
                # Two folios with the same ending: only the whole number keeps the choice that was made.
                value=matched_folio.folio_number if matched_folio is not None and same_ending > 1 else f'****{order.folio_tail}',
            ))
    if person_field is not None:
        out_fields.append(person_field)
    if order.amount is not None or 'amount' in order.unsure:
        out_fields.append(
            Field(
                key='amount',
                label=labels['amount'],
                value=rupees(order.amount) if order.amount is not None else None,
                kind='money',
                unsure='amount' in order.unsure,
            )
        )
    if order.units is not None or 'units' in order.unsure:
        out_fields.append(
            Field(
                key='units',
                label=labels['units'],
                value=f'{order.units.normalize():f}' if order.units is not None else None,
                kind='text',
                unsure='units' in order.unsure,
            )
        )
    if order.day is not None:
        out_fields.append(Field(key='day', label=labels['day'], value=str(order.day), kind='text', unsure=False))
    if order.cta is not None:
        out_fields.append(Field(key='cta', label=labels['cta'], value=order.cta, kind='text', unsure=False))

    return WideSheet(
        sheet='order',
        id='order-check',
        title=title,
        subtitle=subtitle,
        left=left_blocks,
        right=right_blocks,
        fields=out_fields,
    )


@sheet('order')
def order_sheet(db: Session, user: User, **params) -> WideSheet:
    if not params.get('id'):
        raise MiraError('not_found', load_status(db, user).language)
    raise MiraError('not_found', load_status(db, user).language)
