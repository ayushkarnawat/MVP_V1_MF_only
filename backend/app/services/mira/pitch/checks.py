"""Pitch Check service: checks extracted claims against stored registers and prices."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Literal
from uuid import UUID

from sqlalchemy import func, literal, select
from sqlalchemy.orm import Session

from app.models.contacts import IntermediaryRegister
from app.models.enums import ArnStatus, SchemePlanType
from app.models.mira import MiraPitch
from app.models.reference import ArnDirectory, Scheme
from app.models.user import User
from app.services.contacts.lookup import lookup_name
from app.services.contacts.rules import normalise_arn
from app.services.fund_page.returns import inception_returns
from app.services.fund_page.schemas import Unavailable
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.mira import sheet
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day as format_day, percent, rupees
from app.services.mira.picture_rows import mask_sensitive_digits
from app.services.mira.pitch.claims import Claim, find_claims
from app.services.mira.pitch.work_out import work_out
from app.services.mira.resolve import read_amounts
from app.services.mira.schemas import (
    Block,
    Lang,
    Next,
    NextBlock,
    Row,
    RowsBlock,
    SentenceBlock,
    SheetAction,
    Slider,
    TextMark,
    WideSheet,
)
from app.services.mira.status import load_status
from app.services.mira.templates import say

_HINDI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_REG_RE = re.compile(r'\b(ARN[-\s]?\d{4,7}|INA\d{9})\b', re.I)
_SELLER_PREFIX_RE = re.compile(r'^(?:advisor|distributor|agent|seller|from|by)\s+', re.I)
_FIRM_SUFFIX_RE = re.compile(r'\b(?:private\s+limited|pvt\.?\s*ltd\.?|llp)\b', re.I)
_YEARS_RE = re.compile(r'\bfor\s+(\d{1,2})\s+(?:years?|yrs?|साल|वर्ष)\b|\b(\d{1,2})\s+(?:years?|yrs?|साल|वर्ष)\b', re.I)
_AT_YEAR_RE = re.compile(r'\b(?:at|in)\s+year\s+(\d{1,2})\b|(\d{1,2})\s*(?:वें\s+साल|साल\s+में)', re.I)
_PAY_WORD_RE = re.compile(r'\b(?:pay|invest|put\s+in|deposit|save)\b|देना|निवेश|भरें|डालें', re.I)
_GET_WORD_RE = re.compile(r'\b(?:get|receive|becomes?|turns?\s+into|grows?\s+to|returns?|maturity|double\s+your\s+money\s+to)\b|मिलेगा|पाएँ|बन\s*जाएगा', re.I)
_MONTHLY_RE = re.compile(r'\b(?:per\s+month|a\s+month|monthly|every\s+month|/month|/mo)\b|हर\s+महीने|मासिक|महीने\s+का', re.I)
_AMOUNT_SPAN_RE = re.compile(
    r'(?P<currency>₹|rs\.?|inr|रु\.?|रुपये)?\s*(?P<number>\d+(?:,\d+)*(?:\.\d+)?)\s*'
    r'(?P<unit>lakhs?|lacs?|crores?|cr|thousand|haza?ar|k|लाख|करोड़|हज़ार|हजार)?',
    re.I,
)
_OTP_TEXT_RE = re.compile(r'(?i)(\b(?:otp|pin|mpin|cvv|cvc|कोड|ओटीपी)\b[^\d\n]{0,12})\d{4,8}\b')
_OTP_AFTER_RE = re.compile(r'(?i)\b\d{4,8}(?=\s+(?:is\s+)?(?:your|the|आपका)?\s*(?:otp|pin|mpin|code|ओटीपी|कोड)\b)')
# A full stop at the end of the sentence is no web domain.
_UPI_TEXT_RE = re.compile(r'\b[A-Za-z0-9._-]+@[A-Za-z]{2,}(?![A-Za-z0-9])(?!\.[A-Za-z])')
_MAX_SLIDER_AMOUNT = Decimal('1000000000')  # 100 crore

_TITLES = {
    'en': ('Pitch Check', 'Save to Promise Book'),
    'hi': ('पिच जाँच', 'वादा बही में सहेजें'),
}


@dataclass(frozen=True)
class Check:
    mark: Literal['ok', 'q', 'nn']
    title: str
    text: str


@dataclass(frozen=True)
class PitchContext:
    db: Session
    user: User
    language: Lang
    today: date
    full_text: str
    sliders: dict[str, str] | None = None


def _mask_pitch_text(text: str) -> str:
    masked = mask_sensitive_digits(text)
    masked = _OTP_AFTER_RE.sub('••••', _OTP_TEXT_RE.sub(r'\1••••', masked))
    return _UPI_TEXT_RE.sub('••••@upi', masked)


def _slice_utf16(text: str, start: int, end: int) -> str:
    encoded = text.encode('utf-16-le')
    return encoded[start * 2:end * 2].decode('utf-16-le', errors='replace')


def _validate_sliders(sliders: dict[str, str] | None, language: Lang) -> tuple[Decimal, int, Decimal, int, bool] | None:
    if sliders is None:
        return None
    if not all(k in sliders for k in ('pay', 'years', 'get', 'end')):
        raise MiraError('failed', language)
    try:
        pay = Decimal(str(sliders['pay']))
        get = Decimal(str(sliders['get']))
        years_raw = str(sliders['years']).strip()
        end_raw = str(sliders['end']).strip()
        if not years_raw.lstrip('-').isdigit() or not end_raw.lstrip('-').isdigit():
            raise MiraError('failed', language)
        years = int(years_raw)
        end_year = int(end_raw)
    except (InvalidOperation, ValueError):
        raise MiraError('failed', language) from None
    if not pay.is_finite() or not get.is_finite():
        raise MiraError('failed', language)
    if not (1 <= years <= 40) or not (years <= end_year <= 60):
        raise MiraError('failed', language)
    if not (Decimal('1') <= pay <= _MAX_SLIDER_AMOUNT) or not (Decimal('1') <= get <= _MAX_SLIDER_AMOUNT):
        raise MiraError('failed', language)
    return pay, years, get, end_year, False


def _nearest_meaning(words: str, *, before: bool) -> str | None:
    found = [(m.start(), kind) for kind, rule in (('pay', _PAY_WORD_RE), ('get', _GET_WORD_RE))
             for m in rule.finditer(words)]
    if not found:
        return None
    return (max if before else min)(found)[1]


def _parse_double_inputs(
    text: str,
    sliders: dict[str, str] | None,
    language: Lang = 'en',
) -> tuple[Decimal, int, Decimal, int, bool] | None:
    if sliders is not None:
        checked = _validate_sliders(sliders, language)
        # The sliders do not say "a month"; the pitch does.
        said = _parse_double_inputs(text, None, language)
        return (*checked[:4], said[4]) if checked is not None and said is not None else checked

    norm = text.translate(_HINDI_DIGITS)
    years_matches = [int(m.group(1) or m.group(2)) for m in _YEARS_RE.finditer(norm)]
    if not years_matches:
        return None

    pay: Decimal | None = None
    get: Decimal | None = None
    is_monthly = False
    for m in _AMOUNT_SPAN_RE.finditer(norm):
        if not (m.group('currency') or m.group('unit')):
            continue
        parsed = read_amounts(m.group(0))
        if not parsed or parsed[0].value <= 0:
            continue
        val = parsed[0].value
        raw_before = norm[max(0, m.start() - 60):m.start()]
        clause_before = re.split(r'[,;.!?]', raw_before)[-1]
        raw_after = norm[m.end():min(len(norm), m.end() + 30)]
        clause_after = re.split(r'[,;.!?]', raw_after)[0]

        # The word next to the amount decides: English puts it before, Hindi after.
        meaning = _nearest_meaning(clause_before, before=True) or _nearest_meaning(clause_after, before=False)
        if meaning == 'pay' and pay is None:
            pay = val
            is_monthly = bool(_MONTHLY_RE.search(clause_before + ' ' + clause_after))
        elif meaning == 'get' and get is None:
            get = val

    if pay is None or get is None:
        return None

    years = years_matches[0]
    at_match = _AT_YEAR_RE.search(norm)
    end_year = int(at_match.group(1) or at_match.group(2)) if at_match else (
        years_matches[1] if len(years_matches) > 1 else years  # nothing said: at the end of the payments, and the slider shows it
    )
    if end_year >= years > 0:
        return pay, years, get, end_year, is_monthly
    return None


def _latest_register_date(db: Session) -> date | None:
    sebi = db.scalar(select(func.max(IntermediaryRegister.synced_at)))
    amfi = db.scalar(select(func.max(ArnDirectory.details_checked_at)))
    dates = [d.date() for d in (sebi, amfi) if d is not None]
    return max(dates) if dates else None


def _norm_firm_name(name: str) -> str:
    cleaned = _FIRM_SUFFIX_RE.sub('', name)
    cleaned = re.sub(r'[^A-Za-z0-9\s]', ' ', cleaned)
    return ' '.join(cleaned.casefold().split())


def _check_seller(claim: Claim, ctx: PitchContext) -> Check:
    lang = ctx.language
    reg_match = _REG_RE.search(claim.words)
    if reg_match:
        raw_reg = normalise_arn(reg_match.group(1))
        if raw_reg.startswith('ARN-'):
            db_row = ctx.db.scalar(select(ArnDirectory).where(ArnDirectory.arn_code == raw_reg))
            if db_row is not None:
                reg_date = db_row.details_checked_at.date() if db_row.details_checked_at else _latest_register_date(ctx.db)
                if reg_date is None:
                    return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))
                disp_name = (db_row.distributor_name or '').strip()
                expired = db_row.valid_till is not None and db_row.valid_till < ctx.today
                reg_text = f'{db_row.arn_code}, {db_row.status.value}'
                if db_row.status == ArnStatus.ACTIVE and disp_name and not expired:
                    msg = say('pitch.seller', lang, name=disp_name, date=format_day(reg_date, lang), text=reg_text)
                    return Check(mark='ok', title=claim.words, text=msg)
                msg = say('pitch.seller.not_active', lang, name=disp_name or raw_reg,
                          date=format_day(reg_date, lang), text=reg_text)
                return Check(mark='q', title=claim.words, text=msg)
        else:
            row = ctx.db.get(IntermediaryRegister, raw_reg)
            if row is not None:
                reg_date = row.synced_at.date() if row.synced_at else _latest_register_date(ctx.db)
                if reg_date is None:
                    return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))
                disp_name = (row.name or '').strip()
                expired = row.valid_to is not None and row.valid_to < ctx.today
                not_started = row.valid_from is not None and row.valid_from > ctx.today
                reg_text = f'{row.reg_no}, {row.kind}'
                if disp_name and not expired and not not_started:
                    msg = say('pitch.seller', lang, name=disp_name, date=format_day(reg_date, lang), text=reg_text)
                    return Check(mark='ok', title=claim.words, text=msg)
                msg = say('pitch.seller.not_active', lang, name=disp_name or raw_reg,
                          date=format_day(reg_date, lang), text=reg_text)
                return Check(mark='q', title=claim.words, text=msg)
        reg_date = _latest_register_date(ctx.db)
        if reg_date is None:
            return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))
        return Check(mark='q', title=claim.words,
                     text=say('pitch.seller.none', lang, name=raw_reg, date=format_day(reg_date, lang)))

    name = _SELLER_PREFIX_RE.sub('', claim.words).strip()
    norm_query = _norm_firm_name(name)
    matches = lookup_name(ctx.db, norm_query or name, limit=20) if (norm_query or name) else []
    exact_matches = [m for m in matches if _norm_firm_name(m.fields.get('name') or '') == norm_query and norm_query]
    if exact_matches:
        found = exact_matches[0]
        reg_date = found.register_as_of or _latest_register_date(ctx.db)
        if reg_date is None:
            return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))
        reg_id = found.fields.get('registration_id') or ''
        disp_name = (found.fields.get('name') or '').strip()
        active = found.valid is not False and bool(disp_name)
        if active and reg_id.startswith('ARN-'):
            arn_row = ctx.db.scalar(select(ArnDirectory).where(ArnDirectory.arn_code == reg_id))
            if arn_row is None or arn_row.status != ArnStatus.ACTIVE or (arn_row.valid_till is not None and arn_row.valid_till < ctx.today):
                active = False
        elif active and reg_id:
            sebi_row = ctx.db.get(IntermediaryRegister, reg_id)
            if sebi_row is None or (sebi_row.valid_to is not None and sebi_row.valid_to < ctx.today):
                active = False
        if active:
            msg = say('pitch.seller', lang, name=disp_name, date=format_day(reg_date, lang), text=reg_id)
            return Check(mark='ok', title=claim.words, text=msg)
        msg = say('pitch.seller.not_active', lang, name=disp_name or name, date=format_day(reg_date, lang), text=reg_id)
        return Check(mark='q', title=claim.words, text=msg)

    reg_date = _latest_register_date(ctx.db)
    if reg_date is None:
        return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))
    return Check(mark='q', title=claim.words,
                 text=say('pitch.seller.none', lang, name=name or claim.words, date=format_day(reg_date, lang)))


def _fund_in_text(db: Session, text: str) -> Scheme | None:
    """The fund a message names. Most messages are about a fund the person does not own, so all funds are looked at."""
    name = func.replace(Scheme.base_name, ' Fund', '')
    rows = db.scalars(select(Scheme).where(func.length(name) >= 8, literal(text).ilike('%' + name + '%'))
                      .order_by(func.length(name).desc()).limit(40)).all()
    if not rows:
        return None
    longest = [s for s in rows if s.base_name == rows[0].base_name and s.amc_name == rows[0].amc_name]
    plan = SchemePlanType.REGULAR if re.search(r'\bregular\b|रेगुलर', text, re.I) else SchemePlanType.DIRECT
    return min(longest, key=lambda s: (s.plan_type != plan, 'growth' not in s.name.lower(), s.name))


def _check_past_returns(claim: Claim, ctx: PitchContext) -> Check:
    lang = ctx.language
    scheme = _fund_in_text(ctx.db, ctx.full_text)
    if scheme is not None:
        ret = inception_returns(ctx.db, scheme, ctx.today)
        if not isinstance(ret, Unavailable):
            asked = re.search(r'\b(\d{1,2})\s*(?:years?|yrs?|साल|वर्ष)\b', claim.words.translate(_HINDI_DIGITS), re.I)
            if asked is None:
                asked = re.search(r'\b(\d{1,2})\s*(?:years?|yrs?|साल|वर्ष)\b', ctx.full_text.translate(_HINDI_DIGITS), re.I)
            years = asked.group(1) if asked else '1'
            if years in ('1', '3', '5'):
                period = (f'{years} साल' if lang == 'hi' else '1 year' if years == '1' else f'{years} years')
                val = (ret.rows.get('fund') or {}).get(f'{years}Y')  # never another period under this name
                if val is not None:
                    msg = say('pitch.past_returns', lang, value=percent(Decimal(val)), period=period)
                    return Check(mark='nn', title=claim.words, text=msg)
    return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))


def check(claim: Claim, ctx: PitchContext) -> Check:
    lang = ctx.language
    if claim.kind == 'double':
        parsed = _parse_double_inputs(ctx.full_text, ctx.sliders, lang)
        if parsed is not None:
            pay, years, get, end_year, is_monthly = parsed
            try:
                rate = work_out(pay, years, get, end_year, monthly=is_monthly)
                return Check(mark='nn', title=claim.words, text=say('pitch.double', lang, rate=percent(rate)))
            except ValueError:
                return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))
        return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))
    if claim.kind == 'guaranteed':
        return Check(mark='q', title=claim.words, text=say('pitch.guaranteed', lang))
    if claim.kind == 'tax_free':
        return Check(mark='q', title=claim.words, text=say('pitch.tax_free', lang))
    if claim.kind == 'deadline':
        return Check(mark='q', title=claim.words, text=say('pitch.deadline', lang))
    if claim.kind == 'seller':
        return _check_seller(claim, ctx)
    if claim.kind == 'past_returns':
        return _check_past_returns(claim, ctx)
    # payment_id or anything else: never called safe
    return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))


def _build_sheet(
    pitch_id: str,
    text: str,
    claims: list[Claim],
    checks: list[Check],
    language: Lang,
    sliders_in: dict[str, str] | None,
) -> WideSheet:
    title, save_label = _TITLES[language]
    subtitle = say('pitch.subtitle', language)
    left: list[Block] = [SentenceBlock(type='sentence', text=text, plain=text)]
    marks = [TextMark(start=c.start, end=c.end, number=i + 1) for i, c in enumerate(claims)]

    rows = [
        Row(label=chk.title, sub=chk.text, mark=chk.mark, mark_text=str(i + 1) if chk.mark == 'nn' else None)
        for i, chk in enumerate(checks)
    ]
    if not rows:
        rows = [Row(label=say('pitch.not_checked', language), mark='q')]

    right: list[Block] = [
        RowsBlock(type='rows', style='checks', rows=rows, plain='; '.join(r.sub or r.label for r in rows)),
        NextBlock(
            type='next',
            style='foot',
            plain=save_label,
            items=[Next(label=save_label, primary=True, do=SheetAction(kind='sheet', sheet='promises', id=pitch_id))],
        ),
    ]

    sliders: list[Slider] | None = None
    parsed = _parse_double_inputs(text, sliders_in, language)
    if parsed is not None:
        pay, years, get, end_year, is_monthly = parsed
        sliders = [
            Slider(key='pay', label=say('pitch.slider.pay_month' if is_monthly else 'pitch.slider.pay', language), min='1', max='1000000000', step='10000',
                   value=str(int(pay)), shown=rupees(pay), unit='inr'),
            Slider(key='years', label=say('pitch.slider.years', language), min='1', max='40', step='1',
                   value=str(years), shown=say('pitch.years', language, n=years), unit='years'),
            Slider(key='get', label=say('pitch.slider.get', language), min='1', max='1000000000', step='100000',
                   value=str(int(get)), shown=rupees(get), unit='inr'),
            Slider(key='end', label=say('pitch.slider.end', language), min=str(years), max='60', step='1',
                   value=str(end_year), shown=say('pitch.years', language, n=end_year), unit='years'),
        ]

    return WideSheet(
        sheet='pitch',
        id=pitch_id,
        title=title,
        subtitle=subtitle,
        left=left,
        right=right,
        sliders=sliders,
        marks=marks,
    )


def create_pitch(
    db: Session,
    user: User,
    *,
    text: str,
    source: str = 'paste',
    sliders: dict[str, str] | None = None,
    today: date | None = None,
) -> WideSheet:
    language = load_status(db, user).language
    if sliders is not None:
        _validate_sliders(sliders, language)
    today = today or today_ist()
    safe_text = _mask_pitch_text(text)
    claims = find_claims(safe_text)
    ctx = PitchContext(db=db, user=user, language=language, today=today, full_text=safe_text, sliders=sliders)
    checks = [check(c, ctx) for c in claims]

    row = MiraPitch(
        user_id=user.id,
        source_kind=source,
        text_encrypted=encrypt_bytes(safe_text.encode('utf-8')),
        claims=[{'kind': c.kind, 'start': c.start, 'end': c.end} for c in claims],
        checks=[{'mark': chk.mark, 'text': chk.text} for chk in checks],
        rule_version='1',
    )
    db.add(row)
    db.flush()
    return _build_sheet(str(row.id), safe_text, claims, checks, language, sliders)


def update_pitch(
    db: Session,
    user: User,
    pitch_id: str,
    *,
    text: str | None = None,
    source: str | None = None,
    sliders: dict[str, str] | None = None,
    today: date | None = None,
) -> WideSheet:
    language = load_status(db, user).language
    if sliders is not None:
        _validate_sliders(sliders, language)
    try:
        pid = UUID(str(pitch_id))
    except ValueError:
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraPitch).where(MiraPitch.id == pid, MiraPitch.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)

    current_text = _mask_pitch_text(text) if text is not None else decrypt_bytes(row.text_encrypted).decode('utf-8')
    if text is not None:
        row.text_encrypted = encrypt_bytes(current_text.encode('utf-8'))
    if source is not None:
        row.source_kind = source

    today = today or today_ist()
    claims = find_claims(current_text)
    ctx = PitchContext(db=db, user=user, language=language, today=today, full_text=current_text, sliders=sliders)
    checks = [check(c, ctx) for c in claims]
    row.claims = [{'kind': c.kind, 'start': c.start, 'end': c.end} for c in claims]
    row.checks = [{'mark': chk.mark, 'text': chk.text} for chk in checks]
    db.flush()
    return _build_sheet(str(row.id), current_text, claims, checks, language, sliders)


@sheet('pitch')
def pitch_sheet(db: Session, user: User, **params) -> WideSheet:
    language = load_status(db, user).language
    pitch_id = params.get('id')
    if not pitch_id:
        title, _ = _TITLES[language]
        return WideSheet(
            sheet='pitch',
            id='',
            title=title,
            subtitle=say('pitch.subtitle', language),
            left=[SentenceBlock(type='sentence', text='', plain='')],
            right=[],
            marks=[],
        )
    try:
        pid = UUID(str(pitch_id))
    except ValueError:
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraPitch).where(MiraPitch.id == pid, MiraPitch.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    text = decrypt_bytes(row.text_encrypted).decode('utf-8')
    claims = [Claim(c['kind'], _slice_utf16(text, c['start'], c['end']), c['start'], c['end']) for c in (row.claims or [])]
    checks = [Check(chk['mark'], claim.words, chk['text']) for chk, claim in zip(row.checks or [], claims)]
    return _build_sheet(str(row.id), text, claims, checks, language, None)
