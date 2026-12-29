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
_YEARS_RE = re.compile(r'\bfor\s+(\d{1,2})\s+years?\b|\b(\d{1,2})\s+years?\b', re.I)
_AT_YEAR_RE = re.compile(r'\b(?:at|in)\s+year\s+(\d{1,2})\b', re.I)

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


def _parse_double_inputs(text: str, sliders: dict[str, str] | None) -> tuple[Decimal, int, Decimal, int] | None:
    if sliders and all(k in sliders for k in ('pay', 'years', 'get', 'end')):
        try:
            return (
                Decimal(sliders['pay']),
                int(sliders['years']),
                Decimal(sliders['get']),
                int(sliders['end']),
            )
        except (InvalidOperation, ValueError):
            pass

    norm = text.translate(_HINDI_DIGITS)
    amounts = [a.value for a in read_amounts(norm) if a.value > 0]
    years_matches = [int(m.group(1) or m.group(2)) for m in _YEARS_RE.finditer(norm)]
    at_match = _AT_YEAR_RE.search(norm)
    if len(amounts) >= 2 and years_matches:
        pay = amounts[0]
        get = amounts[1]
        years = years_matches[0]
        end_year = int(at_match.group(1)) if at_match else (years_matches[1] if len(years_matches) > 1 else years * 2)
        if end_year >= years > 0:
            return pay, years, get, end_year
    return None


def _latest_register_date(db: Session, fallback: date) -> date:
    sebi = db.scalar(select(func.max(IntermediaryRegister.synced_at)))
    amfi = db.scalar(select(func.max(ArnDirectory.details_checked_at)))
    dates = [d.date() for d in (sebi, amfi) if d is not None]
    return max(dates) if dates else fallback


def _check_seller(claim: Claim, ctx: PitchContext) -> Check:
    lang = ctx.language
    reg_match = _REG_RE.search(claim.words)
    if reg_match:
        raw_reg = normalise_arn(reg_match.group(1))
        if raw_reg.startswith('ARN-'):
            row = db_row = ctx.db.scalar(select(ArnDirectory).where(ArnDirectory.arn_code == raw_reg))
            if db_row is not None and db_row.status != ArnStatus.INVALID:
                reg_date = db_row.details_checked_at.date() if db_row.details_checked_at else ctx.today
                reg_text = f'{db_row.arn_code}, {db_row.status.value}'
                msg = say('pitch.seller', lang, name=db_row.distributor_name,
                          date=format_day(reg_date, lang), text=reg_text)
                return Check(mark='ok', title=claim.words, text=msg)
        else:
            row = ctx.db.get(IntermediaryRegister, raw_reg)
            if row is not None:
                reg_date = row.synced_at.date()
                reg_text = f'{row.reg_no}, {row.kind}'
                msg = say('pitch.seller', lang, name=row.name, date=format_day(reg_date, lang), text=reg_text)
                return Check(mark='ok', title=claim.words, text=msg)
        reg_date = _latest_register_date(ctx.db, ctx.today)
        return Check(mark='q', title=claim.words,
                     text=say('pitch.seller.none', lang, name=raw_reg, date=format_day(reg_date, lang)))

    name = _SELLER_PREFIX_RE.sub('', claim.words).strip()
    matches = lookup_name(ctx.db, name, limit=1) if name else []
    if matches:
        found = matches[0]
        reg_date = found.register_as_of or _latest_register_date(ctx.db, ctx.today)
        reg_id = found.fields.get('registration_id') or ''
        disp_name = found.fields.get('name') or name
        msg = say('pitch.seller', lang, name=disp_name, date=format_day(reg_date, lang), text=reg_id)
        return Check(mark='ok', title=claim.words, text=msg)

    reg_date = _latest_register_date(ctx.db, ctx.today)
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
            asked = re.search(r'\b([135])\s*(?:years?|yrs?|साल)', claim.words.translate(_HINDI_DIGITS), re.I)
            years = asked.group(1) if asked else '1'
            period = (f'{years} साल' if lang == 'hi' else '1 year' if years == '1' else f'{years} years')
            val = (ret.rows.get('fund') or {}).get(f'{years}Y')  # never another period under this name
            if val is not None:
                msg = say('pitch.past_returns', lang, value=percent(Decimal(val)), period=period)
                return Check(mark='nn', title=claim.words, text=msg)
    return Check(mark='q', title=claim.words, text=say('pitch.not_checked', lang))


def check(claim: Claim, ctx: PitchContext) -> Check:
    lang = ctx.language
    if claim.kind == 'double':
        parsed = _parse_double_inputs(ctx.full_text, ctx.sliders)
        if parsed is not None:
            rate = work_out(*parsed)
            return Check(mark='nn', title=claim.words, text=say('pitch.double', lang, rate=percent(rate)))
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
    parsed = _parse_double_inputs(text, sliders_in)
    if parsed is not None:
        pay, years, get, end_year = parsed
        sliders = [
            Slider(key='pay', label='Pay yearly', min='10000', max='1000000', step='10000',
                   value=str(int(pay)), shown=rupees(pay), unit='inr'),
            Slider(key='years', label='For years', min='1', max='30', step='1',
                   value=str(years), shown=f'{years}y', unit='years'),
            Slider(key='get', label='Get back', min='100000', max='50000000', step='100000',
                   value=str(int(get)), shown=rupees(get), unit='inr'),
            Slider(key='end', label='In year', min=str(years), max='40', step='1',
                   value=str(end_year), shown=f'{end_year}y', unit='years'),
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
    today = today or today_ist()
    claims = find_claims(text)
    ctx = PitchContext(db=db, user=user, language=language, today=today, full_text=text, sliders=sliders)
    checks = [check(c, ctx) for c in claims]

    row = MiraPitch(
        user_id=user.id,
        source_kind=source,
        text_encrypted=encrypt_bytes(text.encode('utf-8')),
        claims=[{'kind': c.kind, 'words': c.words, 'start': c.start, 'end': c.end} for c in claims],
        checks=[{'mark': chk.mark, 'title': chk.title, 'text': chk.text} for chk in checks],
        rule_version='1',
    )
    db.add(row)
    db.flush()
    return _build_sheet(str(row.id), text, claims, checks, language, sliders)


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
    try:
        pid = UUID(str(pitch_id))
    except ValueError:
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraPitch).where(MiraPitch.id == pid, MiraPitch.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)

    current_text = text if text is not None else decrypt_bytes(row.text_encrypted).decode('utf-8')
    if text is not None:
        row.text_encrypted = encrypt_bytes(current_text.encode('utf-8'))
    if source is not None:
        row.source_kind = source

    today = today or today_ist()
    claims = find_claims(current_text)
    ctx = PitchContext(db=db, user=user, language=language, today=today, full_text=current_text, sliders=sliders)
    checks = [check(c, ctx) for c in claims]
    row.claims = [{'kind': c.kind, 'words': c.words, 'start': c.start, 'end': c.end} for c in claims]
    row.checks = [{'mark': chk.mark, 'title': chk.title, 'text': chk.text} for chk in checks]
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
    claims = [Claim(c['kind'], c['words'], c['start'], c['end']) for c in (row.claims or [])]
    checks = [Check(chk['mark'], chk['title'], chk['text']) for chk in (row.checks or [])]
    return _build_sheet(str(row.id), text, claims, checks, language, None)
