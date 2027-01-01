"""Goal parsing, storage, and 6% inflation projection (B5)."""
import calendar
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.mira import MiraGoalProfile
from app.models.user import User
from app.services.dashboard.member_details import require_member
from app.services.mira.dates import MONTHS, today_ist
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day, rupees
from app.services.mira.resolve import read_amounts, read_periods
from app.services.mira.schemas import Goal, GoalAsk, GoalDraft, GoalKind, Lang, Row
from app.services.mira.status import load_status
from app.services.mira.templates import say, sentences

NON_MOVABLE_KINDS: frozenset[str] = frozenset({'college', 'retirement', 'parents'})

_PRIMARY_GOAL_MAP: dict[str, GoalKind] = {
    'retirement': 'retirement',
    'childrens_education': 'college',
    'buy_home': 'home',
}
MAX_AMOUNT = Decimal('1000000000000')     # one lakh crore: beyond this it is a typing error
MAX_MONTHS = 600                           # the 1,000 lives are 50 years long

_KIND_KEYWORDS: tuple[tuple[GoalKind, tuple[str, ...]], ...] = (
    ('college', ('college', 'university', 'education', 'school', 'degree', 'study', 'studies', 'padhai', 'कॉलेज', 'पढ़ाई', 'स्कूल')),
    ('retirement', ('retirement', 'retire', 'pension', 'stop work', 'रिटायरमेंट', 'सेवानिवृत्ति')),
    ('home', ('house', 'home', 'flat', 'apartment', 'ghar', 'makaan', 'घर', 'मकान', 'फ्लैट')),
    ('car', ('car', 'vehicle', 'bike', 'gaadi', 'कार', 'गाड़ी')),
    ('wedding', ('wedding', 'marriage', 'shaadi', 'shadi', 'शादी', 'विवाह')),
    ('business', ('business', 'startup', 'shop', 'bakery', 'व्यापार', 'बिजनेस', 'बिज़नेस', 'कारोबार', 'दुकान', 'बेकरी')),
    ('career_break', ('career break', 'sabbatical')),
    ('job_loss', ('job loss', 'emergency')),
    ('trip', ('trip', 'travel', 'vacation', 'holiday', 'tour', 'यात्रा', 'घूमने')),
)

_HINDI_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_NUMBER_WORDS: dict[str, str] = {
    'ek': '1', 'one': '1', 'एक': '1',
    'do': '2', 'two': '2', 'दो': '2',
    'teen': '3', 'three': '3', 'तीन': '3',
    'char': '4', 'chaar': '4', 'four': '4', 'चार': '4',
    'paanch': '5', 'panch': '5', 'five': '5', 'पाँच': '5', 'पांच': '5',
    'chhe': '6', 'chhah': '6', 'six': '6', 'छह': '6',
    'saat': '7', 'seven': '7', 'सात': '7',
    'aath': '8', 'eight': '8', 'आठ': '8',
    'nau': '9', 'nine': '9', 'नौ': '9',
    'das': '10', 'ten': '10', 'दस': '10',
    'gyarah': '11', 'eleven': '11', 'ग्यारह': '11',
    'barah': '12', 'twelve': '12', 'बारह': '12',
    'pandrah': '15', 'fifteen': '15', 'पंद्रह': '15',
    'atharah': '18', 'eighteen': '18', 'अठारह': '18',
    'bees': '20', 'twenty': '20', 'बीस': '20',
    'pachchis': '25', 'पच्चीस': '25',
    'tees': '30', 'thirty': '30', 'तीस': '30',
    'dedh': '1.5', 'डेढ़': '1.5',
    'dhai': '2.5', 'ढाई': '2.5',
}
_YEARS = r'(?:years?|yrs?|saal|साल|वर्ष)'
_MONTHS = r'(?:months?|mos?|mahine|mahina|महीने|महीना)'
_MONTH_YEAR_RE = re.compile(
    r'(?:(?:by|in|before|till|until|on)\s+)?(?<!\w)(?:(\d{1,2})(?:st|nd|rd|th)?\s+)?(' + '|'.join(sorted(MONTHS, key=len, reverse=True))
    + r')\s+((?:19|20)\d{2})(?!\d)(?:\s*(?:mein|me|tak|में|तक))?', re.I)
_AGE_RE = re.compile(r'\s*(?:old\b|of\s+age|k[aie]\b|का|की|के)', re.I)
# "I save ₹2,000 per month" is what is put in, never the cost.
_EACH_MONTH_RE = re.compile(
    r'(?:(?:₹|rs\.?|रु\.?)\s*)?\d[\d,]*(?:\.\d+)?\s*(?:lakhs?|k|thousand|hazaa?r|लाख|हज़ार)?\s*(?:rupees|रुपये)?\s*'
    r'(?:(?:per|a|each|every|/)\s*month|monthly|har\s+mahine|mahine\s+k[ae]|हर\s+महीने|महीने\s+(?:का|के))', re.I)
_TIME_UNIT_LOOKAHEAD = r'(?=\s+(?:years?|yrs?|saal|साल|वर्ष|months?|mos?|mahine|mahina|महीने|महीना)(?!\w))'
_WORD_NUM_RE = re.compile(
    r'(?<!\w)(' + '|'.join(re.escape(w) for w in sorted(_NUMBER_WORDS, key=len, reverse=True)) + r')' + _TIME_UNIT_LOOKAHEAD,
    re.I,
)
_YEAR_RE = re.compile(
    r'(?:(?:by|in|before|till|until)\s+)?\b((?:19|20)\d{2})\b(?:\s*(?:mein|me|tak|में|तक))?',
    re.I,
)
_NEXT_YEAR_RE = re.compile(
    r'(?:next\s+year|agle\s+saal|अगले\s+साल)(?:\s*(?:mein|me|tak|में|तक))?',
    re.I,
)
_REL_YEARS_RE = re.compile(
    r'(?:(?:in|within|after)\s+)?(\d+(?:\.\d+)?)\s*(?:years?|yrs?|saal|साल|वर्ष)(?:\s*(?:mein|me|baad|में|बाद))?',
    re.I,
)
_REL_MONTHS_RE = re.compile(
    r'(?:(?:in|within|after)\s+)?(\d+(?:\.\d+)?)\s*(?:months?|mos?|mahine|mahina|महीने|महीना)(?:\s*(?:mein|me|baad|में|बाद))?',
    re.I,
)
_BARE_NUMBER_RE = re.compile(r'(?<![\w.])(\d{1,3}(?:,\d{2,3})+|\d+(?:\.\d+)?)(?![\w.])')
_AMOUNT_SPAN_RE = re.compile(
    r'(?:(?:around|about|roughly|for|worth)\s+)?'
    r'(?:[-−]?\s*(?:₹|rs\.?|inr|रु\.?|रुपये)?\s*'
    r'(?:\d+(?:,\d+)*(?:\.\d+)?|dedh|डेढ़|pachas|पचास)\s*'
    r'(?:lakhs?|lacs?|crores?|cr|thousand|haza?ar|k|लाख|करोड़|हज़ार|हजार)?)'
    r'(?:\s*(?:mein|me|ka|ki|ke|में|का|की|के))?',
    re.I,
)


def is_movable(kind: str) -> bool:
    return kind not in NON_MOVABLE_KINDS


def cost_by_then(amount: Decimal, years: Decimal | int | float) -> Decimal:
    """Project `amount` forward at 6% a year, rounded half-up to two decimal places."""
    exponent = Decimal(str(years))
    factor = Decimal('1.06') ** exponent
    return (Decimal(amount) * factor).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def _text(key: str, language: Lang, **slots) -> str:
    if key in sentences():
        return say(key, language, **slots)
    return key


def goal_label(kind: GoalKind, language: Lang) -> str:
    return _text(f'goal.kind.{kind}', language)


def add_months(base: date, months: int) -> date:
    total_months = base.month - 1 + months
    year = base.year + total_months // 12
    month = total_months % 12 + 1
    dom = min(base.day, calendar.monthrange(year, month)[1])
    return date(year, month, dom)


def _add_years(base: date, years_val: float) -> date:
    whole = int(years_val)
    extra_months = round((years_val - whole) * 12)
    return add_months(base, whole * 12 + extra_months)


def _normalize_goal_text(text: str) -> str:
    norm = unicodedata.normalize('NFC', text).translate(_HINDI_DIGITS)
    norm = _WORD_NUM_RE.sub(lambda m: _NUMBER_WORDS[m.group(1).casefold()], norm)
    norm = re.sub(r'(?<!\w)(?:saade|sadhe|saadhe|sade|साढ़े)\s+(\d+)(?=\s*' + _YEARS + r')', r'\1.5', norm, flags=re.I)
    # "2 years 6 months" is one length of time
    return re.sub(r'(\d+)\s*' + _YEARS + r'\s*(?:and|aur|और)?\s*(\d+)\s*' + _MONTHS,
                  lambda m: f'{int(m.group(1)) * 12 + int(m.group(2))} months', norm, flags=re.I)


def years_until(target: date, today: date) -> Decimal:
    """Real time, not whole years: the goal card, the setup and the lives must all name the same cost."""
    return max(Decimal('0'), Decimal((target - today).days) / Decimal('365.25'))


def months_until(target: date, today: date) -> int:
    return (target.year - today.year) * 12 + (target.month - today.month)


def _month_date(norm: str) -> tuple[date | None, str]:
    """"by June 2028" or "31 March 2029", and the text without it."""
    match = _MONTH_YEAR_RE.search(norm)
    if match is None:
        return None, norm
    year, month = int(match.group(3)), MONTHS[match.group(2).casefold()]
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(int(match.group(1) or last), last)), norm[:match.start()] + ' ' + norm[match.end():]


def _relative_months(norm: str) -> list[int]:
    """Every length of time that says when. An age ("3 years old", "3 saal ki hai") does not."""
    found = []
    for pattern, months in ((_REL_YEARS_RE, 12), (_REL_MONTHS_RE, 1)):
        for match in pattern.finditer(norm):
            if not _AGE_RE.match(norm[match.end():]):
                strong = bool(re.match(r'(?:in|within|after)\s', match.group(0), re.I) or re.search(r'(?:mein|me|baad|में|बाद)$', match.group(0), re.I))
                found.append((strong, round(float(match.group(1)) * months)))
    return sorted({value for strong, value in found if strong or not any(s for s, _ in found)})


def _classify_kind(text: str) -> GoalKind:
    lowered = text.casefold()
    for kind, keywords in _KIND_KEYWORDS:
        if any(re.search(r'(?<![\w\u0900-\u097f])' + re.escape(kw) + r'(?![\w\u0900-\u097f])', lowered) for kw in keywords):
            return kind
    if re.search(r'\bparents\b', lowered) and not re.search(r'\btake\b.*\bparents\b', lowered):
        return 'parents'
    return 'own'


def _clean_name(raw: str) -> str:
    cleaned = _EACH_MONTH_RE.sub(' ', _MONTH_YEAR_RE.sub(' ', raw))
    cleaned = _YEAR_RE.sub(' ', cleaned)
    cleaned = _NEXT_YEAR_RE.sub(' ', cleaned)
    cleaned = _REL_YEARS_RE.sub(' ', cleaned)
    cleaned = _REL_MONTHS_RE.sub(' ', cleaned)
    cleaned = _AMOUNT_SPAN_RE.sub(' ', cleaned)
    cleaned = re.sub(r'[,.;:!?₹।]+', ' ', cleaned)
    cleaned = re.sub(r'(?<![\w\u0900-\u097f])(?:rupees|rupaye|रुपये|रुपए|लगभग|करीब|क़रीब|lagbhag|kareeb|around|about|roughly)(?![\w\u0900-\u097f])', ' ', cleaned, flags=re.I)
    cleaned = re.sub(r'^\s*(?:i|we)?\s*(?:want|need|would like|plan|am saving|are saving|saving|save)?\s*(?:to|for)?\s+', ' ', cleaned, flags=re.I)
    cleaned = re.sub(r'\b(?:around|about|roughly|costs?|costing|by|in|for|worth|money|ke liye|ka|ki|ke|mein|me|के लिए|में)\s*$', ' ', cleaned, flags=re.I)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    cleaned = re.sub(r'(?:\s+(?:ke\s+liye|के\s+लिए|for|in|by|में|mein))+$', '', cleaned, flags=re.I)
    if not cleaned:
        return ''
    return cleaned[0].upper() + cleaned[1:48]


def _format_amount(value: Decimal) -> str:
    if value == value.to_integral_value():
        return str(value.quantize(Decimal('1')))
    return format(value.normalize(), 'f')


def _parse_amount(raw: str | None, language: Lang) -> Decimal | None:
    if raw is None:
        return None
    try:
        val = Decimal(raw)
    except (InvalidOperation, ValueError, TypeError):
        raise MiraError('failed', language) from None
    if not val.is_finite() or not 0 <= val <= MAX_AMOUNT:
        raise MiraError('failed', language)
    return val


def _parse_date(raw: str | None, language: Lang) -> date | None:
    if raw is None:
        return None
    try:
        return date.fromisoformat(raw)
    except (ValueError, TypeError):
        raise MiraError('failed', language) from None


def _bare_large_amount(norm: str, *, expecting_amount: bool) -> Decimal | None:
    stripped = _YEAR_RE.sub(' ', norm)
    stripped = _NEXT_YEAR_RE.sub(' ', stripped)
    stripped = _REL_YEARS_RE.sub(' ', stripped)
    stripped = _REL_MONTHS_RE.sub(' ', stripped)
    for match in _BARE_NUMBER_RE.finditer(stripped):
        token = match.group(1)
        has_comma = ',' in token
        val = Decimal(token.replace(',', ''))
        if val <= 0:
            continue
        if has_comma or val >= Decimal('10000') or (expecting_amount and not (1900 <= val <= 2100)):
            return val
    return None


def read_goal(text: str, today: date | None = None, *, draft: GoalDraft | None = None, language: Lang = 'en') -> GoalDraft:
    """Parse a goal description, merge with an optional draft, and ask for any missing piece."""
    today = today or today_ist()
    if draft is not None:
        _parse_amount(draft.amount_today, language)
        _parse_date(draft.target_date, language)
    name = draft.name if draft and draft.name else ''
    kind: GoalKind = draft.kind if draft and draft.name else 'own'
    amount_today: str | None = draft.amount_today if draft else None
    target_date: str | None = draft.target_date if draft else None
    past_year: int | None = None

    norm = _normalize_goal_text(text)
    said = _EACH_MONTH_RE.sub(' ', norm)
    amounts = sorted({a.value for a in read_amounts(said) if a.value > 0})
    if not amounts:
        bare = _bare_large_amount(_MONTH_YEAR_RE.sub(' ', said), expecting_amount=bool(draft and draft.amount_today is None))
        if bare is not None:
            amounts = [bare]
    if len(amounts) == 1 and amounts[0] <= MAX_AMOUNT:
        amount_today = _format_amount(amounts[0])      # "I have 2 lakh, need 10 lakh": two amounts are asked, not guessed

    max_date = _add_years(today, 50)
    year_text = re.sub(r'(?:₹|rs\.?|रु\.?)\s*\d[\d,.]*', ' ', said, flags=re.I)
    periods = read_periods(norm, today)
    iso = periods and re.search(r'\b\d{4}-\d{2}-\d{2}\b', norm)
    named, _ = _month_date(year_text)
    if iso or named:
        candidate = periods[0].end if iso else named
        if candidate < today:
            past_year = candidate.year
        elif candidate <= max_date:
            target_date = candidate.isoformat()
    else:
        year_match = _YEAR_RE.search(year_text)
        if year_match:
            year = int(year_match.group(1))
            if year < today.year:
                past_year = year
            elif date(year, 12, 31) <= max_date:
                target_date = date(year, 12, 31).isoformat()
        elif _NEXT_YEAR_RE.search(norm):
            target_date = _add_years(today, 1).isoformat()
        else:
            ahead = _relative_months(norm)
            if ahead and ahead[0] <= 0:
                past_year = today.year
            elif len(ahead) == 1 and ahead[0] <= MAX_MONTHS:
                target_date = add_months(today, ahead[0]).isoformat()

    if not name:
        extracted = _clean_name(norm)
        if extracted:
            kind = _classify_kind(norm)
            # A whole story makes a poor name: "my daughter is 3, save for her college" is her education.
            name = extracted if kind == 'own' or len(extracted.split()) <= 6 else goal_label(kind, language)

    if not name:
        return GoalDraft(kind='own', name='', amount_today=amount_today, target_date=target_date, rows=[],
                         ask=GoalAsk(text=say('goal.ask.what', language), options=[]))

    if amount_today is None:
        opts = ['5 लाख', '10 लाख', '25 लाख'] if language == 'hi' else ['5 lakh', '10 lakh', '25 lakh']
        return GoalDraft(kind=kind, name=name, amount_today=None, target_date=target_date, rows=[],
                         ask=GoalAsk(text=say('goal.ask.how_much', language), options=opts))

    if past_year is not None and target_date is None:
        return GoalDraft(kind=kind, name=name, amount_today=amount_today, target_date=None, rows=[],
                         ask=GoalAsk(text=say('goal.past_year', language, year=past_year), options=[]))

    if target_date is None:
        opts = ['2 साल में', '4 साल में', '7 साल में'] if language == 'hi' else ['in 2 years', 'in 4 years', 'in 7 years']
        return GoalDraft(kind=kind, name=name, amount_today=amount_today, target_date=None, rows=[],
                         ask=GoalAsk(text=say('goal.ask.by_when', language), options=opts))

    target_dt = date.fromisoformat(target_date)
    projected = cost_by_then(Decimal(amount_today), years_until(target_dt, today))
    rows = [
        Row(label=_text('goal.row.cost_today', language), value=rupees(amount_today)),
        Row(label=_text('goal.row.when', language), value=day(target_dt, language)),
        Row(label=_text('goal.row.cost_by_then', language), value=rupees(projected)),
    ]
    return GoalDraft(kind=kind, name=name, amount_today=amount_today, target_date=target_date, rows=rows, ask=None)


def _to_goal(row: MiraGoalProfile) -> Goal:
    return Goal(
        id=str(row.id),
        kind=row.goal,  # type: ignore[arg-type]
        name=row.name,
        amount_today=_format_amount(row.amount) if row.amount is not None else None,
        target_date=row.target_date.isoformat() if row.target_date is not None else None,
        movable=is_movable(row.goal),
        on=bool(row.included),
    )


def list_goals(db: Session, user: User, member_id: str | None = None) -> list[Goal]:
    language = load_status(db, user).language
    parsed_member: UUID | None = None
    if member_id is not None:
        try:
            parsed_member = UUID(str(member_id))
            require_member(db, user.id, parsed_member)
        except (ValueError, HTTPException):
            raise MiraError('not_found', language) from None

    stmt = select(MiraGoalProfile).where(
        MiraGoalProfile.user_id == user.id,
        MiraGoalProfile.goal.notin_(('about_me', 'list_saved')),
    )
    if parsed_member is not None:
        stmt = stmt.where(MiraGoalProfile.member_id == parsed_member)
    rows = list(db.scalars(stmt.order_by(MiraGoalProfile.updated_at, MiraGoalProfile.id)))

    if not rows and parsed_member is None and user.primary_goals:
        # First offers come from users.primary_goals only while the person has never saved a list.
        has_saved = db.scalar(
            select(MiraGoalProfile.id).where(MiraGoalProfile.user_id == user.id, MiraGoalProfile.goal != 'about_me')
        )
        if has_saved is None:
            offers: list[Goal] = []
            for pg in user.primary_goals:
                kind = _PRIMARY_GOAL_MAP.get(pg)
                if kind is None:
                    continue
                offers.append(Goal(
                    id=f'new-{kind}',
                    kind=kind,
                    name=goal_label(kind, language),
                    amount_today=None,
                    target_date=None,
                    movable=is_movable(kind),
                    on=True,
                ))
            return offers

    return [_to_goal(r) for r in rows]


def save_goals(db: Session, user: User, goals: list[Goal]) -> list[Goal]:
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    language = load_status(db, user).language
    existing = {
        row.id: row
        for row in db.scalars(
            select(MiraGoalProfile).where(
                MiraGoalProfile.user_id == user.id,
                MiraGoalProfile.goal.notin_(('about_me', 'list_saved')),
            )
        )
    }
    now = datetime.now(timezone.utc)
    kept_ids: set[UUID] = set()
    result_rows: list[MiraGoalProfile] = []

    for position, item in enumerate(goals):
        amount = _parse_amount(item.amount_today, language)
        target_dt = _parse_date(item.target_date, language)
        if target_dt is not None and months_until(target_dt, today_ist()) > MAX_MONTHS:
            raise MiraError('failed', language)
        saved_at = now + timedelta(microseconds=position)      # the list is read back in this order
        movable = is_movable(item.kind)

        if item.id.startswith('new-'):
            matching = next((row for row in existing.values() if row.id not in kept_ids
                and row.member_id is None and row.goal == item.kind and row.name == item.name
                and row.amount == amount and row.target_date == target_dt and row.included == item.on), None)
            if matching is not None:
                matching.updated_at = saved_at
                result_rows.append(matching)
                kept_ids.add(matching.id)
                continue
            row = MiraGoalProfile(
                id=uuid4(),
                user_id=user.id,
                goal=item.kind,
                name=item.name,
                amount=amount,
                target_date=target_dt,
                movable=movable,
                included=item.on,
                updated_at=saved_at,
            )
            db.add(row)
            result_rows.append(row)
            kept_ids.add(row.id)
            continue

        try:
            gid = UUID(item.id)
        except ValueError:
            raise MiraError('not_found', language) from None

        row = existing.get(gid)
        if row is None:
            # Either unknown or belongs to another household: refuse with not_found.
            raise MiraError('not_found', language)
        row.goal = item.kind
        row.name = item.name
        row.amount = amount
        row.target_date = target_dt
        row.movable = movable
        row.included = item.on
        row.updated_at = saved_at
        result_rows.append(row)
        kept_ids.add(gid)

    for gid in list(existing):
        if gid not in kept_ids:
            db.execute(delete(MiraGoalProfile).where(MiraGoalProfile.id == gid, MiraGoalProfile.user_id == user.id))

    marker = db.scalar(
        select(MiraGoalProfile).where(MiraGoalProfile.user_id == user.id, MiraGoalProfile.goal == 'list_saved')
    )
    if marker is None:
        db.add(MiraGoalProfile(
            user_id=user.id,
            goal='list_saved',
            name='list_saved',
            movable=False,
            included=False,
            updated_at=now,
        ))

    db.flush()
    return [_to_goal(r) for r in result_rows]
