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
    r'\botp\b|one[\s-]*time[\s-]*password|resend\s+otp|enter\s+otp|ओटीपी|'
    r'\b(?:debit|credit)\s+card\b|\bcard\s+(?:no|number|details)\b|\bcvv\b|\bcvc\b|'
    r'\bvalid\s+thru\b|\bexpiry\b|(?<!\d)\d{4}[\s-]\d{4}[\s-]\d{4}(?:[\s-]\d{4})?(?!\d)|'
    r'\b\d{16}\b|कार्ड|\bupi\s*pin\b|\bmpin\b|\benter\s+pin\b|\bnet\s*banking\b|'
    r'\bpay\s+using\b|\bpayment\s+(?:gateway|method|details)\b|\brazorpay\b|\bbilldesk\b',
    re.I,
)
_SIP_RE = re.compile(r'\bsip\b|systematic\s+investment|monthly\s+install?ment|एसआईपी|मासिक|किस्त', re.I)
_SELL_RE = re.compile(r'\bsell\b|\bredeem\b|\bredemption\b|\bwithdraw(?:al)?\b|\bswitch\s+out\b|रिडीम|बेच|निकासी', re.I)
_BUY_RE = re.compile(r'\bbuy\b|\bpurchase\b|\binvest\b|\blump\s*sum\b|खरीद|निवेश', re.I)
_UNITS_RE = re.compile(
    r'(?:units?\s*[:=-]?\s*(\d+(?:,\d+)*(?:\.\d+)?)|(\d+(?:,\d+)*(?:\.\d+)?)\s*(?:units?|यूनिट))',
    re.I,
)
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
    r'^(?:folio|फ़ोलियो|amount|रकम|units?|यूनिट|date|तारीख|plan|प्लान|action|sip|sell|buy|redeem)\b',
    re.I,
)

_ACTION_LABELS = {
    'en': {'sell': 'Sell / Redeem', 'buy': 'Buy', 'sip': 'SIP', 'payment': 'Payment'},
    'hi': {'sell': 'बिक्री / रिडीम', 'buy': 'खरीद', 'sip': 'SIP', 'payment': 'भुगतान'},
}
_FIELD_LABELS = {
    'en': {
        'action': 'Action', 'fund': 'Fund', 'plan': 'Plan', 'folio': 'Folio',
        'amount': 'Amount', 'units': 'Units', 'day': 'SIP day', 'cta': 'Button', 'card': 'Card / OTP',
    },
    'hi': {
        'action': 'काम', 'fund': 'फंड', 'plan': 'प्लान', 'folio': 'फ़ोलियो',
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


def _norm(text: str) -> str:
    return text.translate(_HINDI_DIGITS)


def _is_payment(lines: Sequence[str]) -> bool:
    return any(_PAYMENT_RE.search(_norm(line)) for line in lines)


def read_order(lines: Sequence[str]) -> Order:
    """Parse on-device OCR lines into an Order. Keeps nothing from card/payment/OTP screens."""
    if _is_payment(lines):
        return Order(kind='payment', fund=None, plan=None, folio_tail=None, amount=None, units=None, unsure=())

    norm_lines = [_norm(line).strip() for line in lines if line and line.strip()]
    joined = '\n'.join(norm_lines)

    kind: Literal['sell', 'buy', 'sip', 'payment'] = 'buy'
    if _SIP_RE.search(joined):
        kind = 'sip'
    elif _SELL_RE.search(joined):
        kind = 'sell'
    elif _BUY_RE.search(joined):
        kind = 'buy'

    amounts = [a.value for a in read_amounts(joined) if a.value > 0]
    amount = amounts[0] if amounts else None

    units: Decimal | None = None
    units_match = _UNITS_RE.search(joined)
    if units_match:
        raw_units = (units_match.group(1) or units_match.group(2)).replace(',', '')
        try:
            units = Decimal(raw_units)
        except InvalidOperation:
            units = None

    plan: Literal['direct', 'regular'] | None = None
    if re.search(r'\bdirect\b|डायरेक्ट', joined, re.I):
        plan = 'direct'
    elif re.search(r'\bregular\b|रेगुलर', joined, re.I):
        plan = 'regular'

    folio_tail: str | None = None
    folio_match = _FOLIO_RE.search(joined)
    if folio_match:
        digits = re.sub(r'\D', '', folio_match.group(1))
        if len(digits) >= 3:
            folio_tail = digits[-4:]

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
        cta=cta,
    )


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

    folio_digits = re.sub(r'\D', '', _norm(fields.get('folio', '')))
    folio_tail = folio_digits[-4:] if len(folio_digits) >= 3 else None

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
    fn = getattr(outgoings, 'heavy_day_total', None) or getattr(outgoings, 'total_on_day', None)
    if fn is None:
        return None
    result = fn(db, user, day_of_month, today)
    return Decimal(str(result)) if result is not None else None


def _match_user_folio(db: Session, adult_member_ids: list[UUID], folio_tail: str) -> Folio | None:
    if not adult_member_ids:
        return None
    folios = db.scalars(
        select(Folio).where(Folio.household_member_id.in_(adult_member_ids)).order_by(Folio.id)
    ).all()
    for folio in folios:
        digits = re.sub(r'\D', '', folio.folio_number or '')
        if digits.endswith(folio_tail) or (folio.folio_number or '').endswith(folio_tail):
            return folio
    return None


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


def check_order(
    db: Session,
    user: User,
    *,
    lines: Sequence[str] | None = None,
    fields: dict[str, str] | None = None,
    today: date | None = None,
) -> WideSheet:
    language: Lang = load_status(db, user).language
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

    matched_folio = _match_user_folio(db, adult_ids, order.folio_tail) if order.folio_tail else None
    folio_foreign = bool(order.folio_tail and matched_folio is None)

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

    if fund_unsure:
        checks.append(Row(label=say('ask.which_fund', language), mark='ask'))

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

    if order.kind == 'sell' and scheme is not None and not folio_foreign:
        target_member_id: UUID | None = matched_folio.household_member_id if matched_folio else None
        if target_member_id is None:
            holder_folio = db.scalar(
                select(Folio).where(
                    Folio.household_member_id.in_(adult_ids),
                    Folio.scheme_id == scheme.id,
                ).order_by(Folio.id)
            )
            if holder_folio is not None:
                target_member_id = holder_folio.household_member_id

        if target_member_id is not None:
            lots = build_lots(db, member_id=target_member_id, scheme_id=scheme.id, as_of=today)
            if matched_folio is not None:
                lots = [lot for lot in lots if lot.folio_id == matched_folio.id]
            held_units = sum((lot.units for lot in lots), Decimal('0'))

            if order.units is not None and order.units > held_units:
                checks.append(
                    Row(
                        label=say('order.not_enough', language, value=_units(held_units, language)),
                        mark='x',
                    )
                )
            elif order.amount is not None or order.units is not None:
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
                except (NoTaxRule, WhatIfInputError) as exc:
                    if isinstance(exc, WhatIfInputError) and 'insufficient' in str(exc):
                        checks.append(
                            Row(
                                label=say('order.not_enough', language, value=_units(held_units, language)),
                                mark='x',
                            )
                        )
                else:
                    if not whatif.withheld and whatif.costs is not None:
                        sale_val = Decimal(whatif.costs.sale_value)
                        exit_load = Decimal(whatif.costs.exit_load)
                        stt = Decimal(whatif.costs.stt)
                        tax_total = Decimal(whatif.costs.tax_total or '0')
                        receive = sale_val - exit_load - stt - tax_total
                        caption = say('order.receive', language)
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
                        checks.append(Row(label=say('order.folio_ok', language), mark='ok'))
                    elif whatif.blocked:
                        checks.append(
                            Row(
                                label=say('order.not_enough', language, value=_units(held_units, language)),
                                mark='x',
                            )
                        )

    if scheme is not None and not folio_foreign:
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
            unsure=False,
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
        out_fields.append(Field(key='folio', label=labels['folio'], value=f'****{order.folio_tail}', kind='text', unsure=folio_foreign))
    if order.amount is not None:
        out_fields.append(Field(key='amount', label=labels['amount'], value=rupees(order.amount), kind='money', unsure='amount' in order.unsure))
    if order.units is not None:
        out_fields.append(Field(key='units', label=labels['units'], value=f'{order.units.normalize():f}', kind='text', unsure=False))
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
