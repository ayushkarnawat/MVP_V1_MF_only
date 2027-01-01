"""Suggestion dataclasses, persistence (add + flush only), shared helpers, and monthly check_later."""
from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from statistics import median
from typing import Literal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.journal import JournalNote, JournalNoteLink
from app.models.mira import MiraGoalProfile, MiraSuggestion
from app.models.reference import ExploreFundMetrics, NavHistory, Scheme
from app.models.user import HouseholdMember, User
from app.services.admin.degraded import record_degraded
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.category_groups import group_for
from app.services.fund_classification import (
    AssetClass,
    LookThroughMix,
    classify_fund,
    legacy_bucket,
    look_through_mix,
)
from app.services.mira.goals import list_goals
from app.services.mira.money_text import day
from app.services.mira.schemas import Block, Goal, Lang, QuoteBlock
from app.services.mira.status import load_status

RULE_VERSION = 's1'
_ZERO = Decimal('0')
_MAX_PRICE_AGE_DAYS = 10
_CHECK_LATER_LIMIT = 200
_CLOSED_ELIGIBILITY = ('closed', 'matured', 'side_pocket', 'segregated')
_SHARE_HYBRID_KEYWORDS = (
    'aggressive hybrid',
    'balanced hybrid',
    'balanced advantage',
    'dynamic asset allocation',
    'multi asset',
    'equity savings',
    'retirement',
    'children',
)


@dataclass(frozen=True)
class Reason:
    key: str
    slots: dict[str, str]


@dataclass(frozen=True)
class Pick:
    kind: Literal['fund', 'repay_loan', 'none']
    scheme_id: UUID | None
    name: str
    reasons: tuple[Reason, ...]
    risks: tuple[Reason, ...]
    tax: Decimal | None
    exit_load: Decimal | None
    score: Decimal | None
    score_as_of: date | None


@dataclass(frozen=True)
class Suggestion:
    kind: Literal['buy', 'stop']
    picks: tuple[Pick, ...]
    chosen: int | None
    amount: Decimal | None
    rule_version: str
    note: QuoteBlock | None
    blocks: tuple[Block, ...]
    row_id: UUID | None = None      # the saved row of the chosen pick, for "Makes sense" and "Does not"


def is_fresh_ter_date(ter_date: date | None, today: date) -> bool:
    """Return True if `ter_date` is in `today`'s calendar month or the previous one."""
    if ter_date is None:
        return False
    prev = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
    return (ter_date.year, ter_date.month) in {(today.year, today.month), prev}


def goals_for_scope(db: Session, user: User, member_ids: Iterable[UUID]) -> list[Goal]:
    """Return account goals with no member or belonging to a member in `member_ids`."""
    goals = list_goals(db, user)
    if not goals:
        return []
    goal_uuids: list[UUID] = []
    for g in goals:
        try:
            goal_uuids.append(UUID(g.id))
        except ValueError:
            pass
    member_by_goal: dict[UUID, UUID | None] = {}
    if goal_uuids:
        for gid, mid in db.execute(
            select(MiraGoalProfile.id, MiraGoalProfile.member_id).where(MiraGoalProfile.id.in_(goal_uuids))
        ):
            member_by_goal[gid] = mid
    allowed = set(member_ids)
    result: list[Goal] = []
    for g in goals:
        try:
            gid = UUID(g.id)
        except ValueError:
            result.append(g)
            continue
        mid = member_by_goal.get(gid)
        if mid is None or mid in allowed:
            result.append(g)
    return result


def holds_shares(
    db: Session,
    scheme: Scheme | None,
    metrics: ExploreFundMetrics | None,
    *,
    mix: LookThroughMix | None = None,
    mix_loaded: bool = False,
) -> bool:
    """Return True if the fund is a share/hybrid-with-shares fund, >=35% shares in disclosures, or unknown."""
    cat_raw = (
        (metrics.category_raw if metrics and metrics.category_raw else None)
        or (scheme.sebi_category if scheme else None)
        or ''
    )
    name = (scheme.name if scheme else None) or (metrics.name if metrics else None) or ''
    bmark = metrics.benchmark_key if metrics else None
    scheme_id = (scheme.id if scheme else None) or (metrics.scheme_id if metrics else None)

    fc = classify_fund(cat_raw, name)
    grp = group_for(cat_raw, name, bmark)
    if legacy_bucket(fc) == 'Equity' or grp in ('equity', 'international'):
        return True

    cat_cf = canonical_category(cat_raw).casefold()
    raw_cf = cat_raw.casefold()
    if any(kw in cat_cf or kw in raw_cf for kw in _SHARE_HYBRID_KEYWORDS):
        return True

    resolved_mix = mix
    if not mix_loaded and db is not None and scheme_id is not None:
        resolved_mix = look_through_mix(db, scheme_id)
    if resolved_mix is not None:
        return resolved_mix.equity_pct >= Decimal('35')
    if metrics is not None and metrics.equity_pct is not None:
        return metrics.equity_pct >= Decimal('35')

    # Nothing known: answer yes (the careful side).
    if fc.asset_class == AssetClass.OTHER and grp == 'other':
        return True
    return False


def can_use_portfolio_fit(db: Session, user_id: UUID, member_ids: Sequence[UUID]) -> tuple[bool, str]:
    """`portfolio_fit` only knows one person or the whole family; otherwise treat overlap as unknown."""
    if len(member_ids) == 1:
        return True, str(member_ids[0])
    if len(member_ids) > 1:
        all_ids = set(db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == user_id)).all())
        if all_ids and set(member_ids) == all_ids:
            return True, 'family'
    return False, ''


def _serialize_reasons(items: Iterable[Reason | dict]) -> list[dict]:
    serialized: list[dict] = []
    for item in items:
        if isinstance(item, Reason):
            serialized.append({
                'key': item.key,
                'slots': {str(k): (None if v is None else str(v)) for k, v in item.slots.items()},
            })
        else:
            serialized.append({
                'key': str(item['key']),
                'slots': {str(k): (None if v is None else str(v)) for k, v in (item.get('slots') or {}).items()},
            })
    return serialized


def _loan_of(risks: list[dict] | None) -> str | None:
    return next((item['slots'].get('liability_id') for item in risks or [] if item.get('key') == 'loan'), None)


def record_suggestion(
    db: Session,
    user_id: UUID,
    *,
    kind: Literal['buy', 'stop'],
    scheme_id: UUID | None,
    amount: Decimal | None,
    reasons: Iterable[Reason | dict],
    risks: Iterable[Reason | dict],
    rule_version: str = RULE_VERSION,
    score_as_of: date | None = None,
    created_at: datetime | None = None,
) -> MiraSuggestion:
    """Persist a suggestion in the current transaction (add + flush, never commit), updating same-day matches."""
    ref_dt = created_at if created_at is not None else datetime.now(timezone.utc)
    if ref_dt.tzinfo is None:
        ref_dt = ref_dt.replace(tzinfo=timezone.utc)
    from app.services.mira.dates import IST, day_ist
    local_day = day_ist(ref_dt)
    day_start = datetime(local_day.year, local_day.month, local_day.day, tzinfo=IST).astimezone(timezone.utc)
    day_end = day_start + timedelta(days=1)

    ser_reasons = _serialize_reasons(reasons)
    ser_risks = _serialize_reasons(risks)
    same_day = db.scalars(
        select(MiraSuggestion).where(
            MiraSuggestion.user_id == user_id,
            MiraSuggestion.kind == kind,
            MiraSuggestion.scheme_id == scheme_id if scheme_id is not None else MiraSuggestion.scheme_id.is_(None),
            MiraSuggestion.amount == amount if amount is not None else MiraSuggestion.amount.is_(None),
            MiraSuggestion.created_at >= day_start,
            MiraSuggestion.created_at < day_end,
        ).order_by(MiraSuggestion.created_at.desc())
    ).all()
    # Two loans have no fund and may share the amount: the loan itself tells them apart.
    existing = next((row for row in same_day if _loan_of(row.risks_json) == _loan_of(ser_risks)), None)
    if existing is not None:
        existing.reasons_json = ser_reasons
        existing.risks_json = ser_risks
        existing.rule_version = rule_version
        existing.score_as_of = score_as_of
        db.flush()
        return existing

    row = MiraSuggestion(
        user_id=user_id,
        kind=kind,
        scheme_id=scheme_id,
        amount=amount,
        reasons_json=ser_reasons,
        risks_json=ser_risks,
        rule_version=rule_version,
        score_as_of=score_as_of,
        **({'created_at': created_at} if created_at is not None else {}),
    )
    db.add(row)
    db.flush()
    return row


def journal_note_for_scheme(
    db: Session,
    user: User,
    scheme_id: UUID,
    language: Lang,
) -> QuoteBlock | None:
    """Return the newest Journal note linked to `scheme_id` as a QuoteBlock, only with `mira_journal` consent."""
    status = load_status(db, user)
    if status.consent.get('mira_journal') is None:
        return None
    note = db.scalar(
        select(JournalNote)
        .join(JournalNoteLink, JournalNoteLink.note_id == JournalNote.id)
        .where(
            JournalNote.user_id == user.id,
            JournalNote.deleted_at.is_(None),
            JournalNoteLink.kind == 'scheme',
            JournalNoteLink.target_id == str(scheme_id),
        )
        .order_by(JournalNote.note_date.desc(), JournalNote.created_at.desc(), JournalNote.id.desc())
        .limit(1)
    )
    if note is None:
        return None
    text = note.body_text.strip() or note.title.strip()
    if not text:
        return None
    when = day(note.note_date, language, year=True)
    return QuoteBlock(
        type='quote',
        kind='note',
        text=text,
        small=when,
        plain=text,
    )


def _nav_on_or_before(db: Session, scheme_id: UUID, on: date) -> Decimal | None:
    min_date = on - timedelta(days=_MAX_PRICE_AGE_DAYS)
    return db.scalar(
        select(NavHistory.nav)
        .where(
            NavHistory.scheme_id == scheme_id,
            NavHistory.date >= min_date,
            NavHistory.date <= on,
        )
        .order_by(NavHistory.date.desc())
        .limit(1)
    )


def _latest_navs_in_window(
    db: Session,
    scheme_ids: Collection[UUID],
    target_date: date,
) -> dict[UUID, Decimal]:
    if not scheme_ids:
        return {}
    min_date = target_date - timedelta(days=_MAX_PRICE_AGE_DAYS)
    rows = db.execute(
        select(NavHistory.scheme_id, NavHistory.nav, NavHistory.date)
        .where(
            NavHistory.scheme_id.in_(scheme_ids),
            NavHistory.date >= min_date,
            NavHistory.date <= target_date,
        )
        .order_by(NavHistory.scheme_id, NavHistory.date.desc())
    ).all()
    result: dict[UUID, Decimal] = {}
    for sid, nav, _ in rows:
        if sid not in result:
            result[sid] = nav
    return result


def _simple_return_from_navs(v0: Decimal | None, v1: Decimal | None) -> Decimal | None:
    if v0 is None or v1 is None or v0 <= _ZERO or v1 <= _ZERO:
        return None
    return ((v1 / v0) - Decimal('1')) * Decimal('100')


def _simple_return_pct(db: Session, scheme_id: UUID, start: date, end: date) -> Decimal | None:
    return _simple_return_from_navs(
        _nav_on_or_before(db, scheme_id, start),
        _nav_on_or_before(db, scheme_id, end),
    )


def _peer_scheme_ids(db: Session, scheme: Scheme) -> list[UUID]:
    category = canonical_category(scheme.sebi_category)
    plan_type = scheme.plan_type
    closed_ids = set(
        db.scalars(
            select(ExploreFundMetrics.scheme_id).where(
                ExploreFundMetrics.eligibility.in_(_CLOSED_ELIGIBILITY)
            )
        ).all()
    )
    return [
        s.id for s in db.scalars(
            select(Scheme).where(
                Scheme.is_active.is_(True),
                Scheme.option_kind == 'growth',
                Scheme.id != scheme.id,
            )
        ).all()
        if s.id not in closed_ids
        and 'close ended' not in (s.sebi_category or '').lower()
        and canonical_category(s.sebi_category) == category
        and (plan_type is None or s.plan_type == plan_type)
    ]


def _category_middle_since(db: Session, scheme: Scheme, start: date, end: date) -> Decimal | None:
    peer_ids = _peer_scheme_ids(db, scheme)
    if not peer_ids:
        return None
    start_navs = _latest_navs_in_window(db, peer_ids, start)
    end_navs = _latest_navs_in_window(db, peer_ids, end)
    returns = [
        ret for pid in peer_ids
        if (ret := _simple_return_from_navs(start_navs.get(pid), end_navs.get(pid))) is not None
    ]
    if not returns:
        return None
    return Decimal(str(median(returns)))


def check_later(db: Session, now: datetime) -> int:
    """Update `later_result_json` once a month for up to 200 saved suggestions older than 30 days."""
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    cutoff = now - timedelta(days=30)
    from app.services.mira.dates import day_ist
    today = day_ist(now)
    rows = db.scalars(
        select(MiraSuggestion).where(
            MiraSuggestion.created_at <= cutoff,
            MiraSuggestion.scheme_id.is_not(None),
        )
    ).all()

    eligible: list[tuple[date, datetime, MiraSuggestion]] = []
    for row in rows:
        existing = row.later_result_json or {}
        checked_raw = existing.get('checked_on')
        checked_date: date | None = None
        if checked_raw:
            try:
                checked_date = date.fromisoformat(checked_raw)
                if (checked_date.year, checked_date.month) == (today.year, today.month):
                    continue
                if (today - checked_date).days < 28:
                    continue
            except ValueError:
                checked_date = None
        eligible.append((checked_date or date.min, row.created_at, row))

    if not eligible:
        return 0

    eligible.sort(key=lambda item: (item[0], item[1]))
    batch = [item[2] for item in eligible[:_CHECK_LATER_LIMIT]]

    scheme_ids = {r.scheme_id for r in batch if r.scheme_id is not None}
    schemes = {
        s.id: s for s in db.scalars(select(Scheme).where(Scheme.id.in_(scheme_ids))).all()
    }
    if not schemes:
        return 0

    from app.services.mira.growth import growth_twins
    twins = growth_twins(db, schemes.values())
    targets = {sid: twin for sid, twin in twins.items() if twin is not None}
    if len(targets) != len(schemes):
        record_degraded('mira', 'comparison_unavailable', 'suggest_record', 'Comparable Growth plan unavailable')

    # Pre-load active growth schemes once to find category peers without repeating per-row queries.
    closed_ids = set(
        db.scalars(
            select(ExploreFundMetrics.scheme_id).where(
                ExploreFundMetrics.eligibility.in_(_CLOSED_ELIGIBILITY)
            )
        ).all()
    )
    active_growth = db.scalars(
        select(Scheme).where(Scheme.is_active.is_(True), Scheme.option_kind == 'growth')
    ).all()
    peers_by_cat_plan: dict[tuple[str, object], list[UUID]] = {}
    for s in active_growth:
        if s.id in closed_ids or 'close ended' in (s.sebi_category or '').lower():
            continue
        peers_by_cat_plan.setdefault((canonical_category(s.sebi_category), s.plan_type), []).append(s.id)

    # Cache NAVs per (category, plan_type, date) and for target schemes on `today` / `start`.
    end_navs_by_cat: dict[tuple[str, object], dict[UUID, Decimal]] = {}
    start_navs_by_cat_day: dict[tuple[str, object, date], dict[UUID, Decimal]] = {}
    target_end_navs = _latest_navs_in_window(db, {s.id for s in targets.values()}, today)
    target_start_navs_by_day: dict[date, dict[UUID, Decimal]] = {}

    updated, stamped = 0, False
    for row in batch:
        scheme = targets.get(row.scheme_id)
        if scheme is None:
            # Stays open, but goes to the back of the queue.
            row.later_result_json = {**(row.later_result_json or {}), 'checked_on': today.isoformat()}
            stamped = True
            continue
        start = day_ist(row.created_at.replace(tzinfo=timezone.utc) if row.created_at.tzinfo is None else row.created_at)
        cat = canonical_category(scheme.sebi_category)
        cat_key = (cat, scheme.plan_type)

        if cat_key not in end_navs_by_cat:
            peer_ids = peers_by_cat_plan.get(cat_key, [])
            if scheme.plan_type is None:
                peer_ids = [
                    pid for (c, _), pids in peers_by_cat_plan.items() if c == cat for pid in pids
                ]
            end_navs_by_cat[cat_key] = _latest_navs_in_window(db, peer_ids, today)

        cat_day_key = (cat, scheme.plan_type, start)
        if cat_day_key not in start_navs_by_cat_day:
            peer_ids = peers_by_cat_plan.get(cat_key, [])
            if scheme.plan_type is None:
                peer_ids = [
                    pid for (c, _), pids in peers_by_cat_plan.items() if c == cat for pid in pids
                ]
            start_navs_by_cat_day[cat_day_key] = _latest_navs_in_window(db, peer_ids, start)

        if start not in target_start_navs_by_day:
            same_day_targets = {
                targets[r.scheme_id].id
                for r in batch
                if r.scheme_id in targets and day_ist(r.created_at.replace(tzinfo=timezone.utc)
                    if r.created_at.tzinfo is None else r.created_at) == start
            }
            target_start_navs_by_day[start] = _latest_navs_in_window(db, same_day_targets, start)

        v0 = target_start_navs_by_day[start].get(scheme.id)
        v1 = target_end_navs.get(scheme.id)
        fund_ret = _simple_return_from_navs(v0, v1)
        if fund_ret is None:
            # Looked at, no price: the date moves it to the end of the queue, so it never blocks the others.
            row.later_result_json = {**(row.later_result_json or {}), 'checked_on': today.isoformat()}
            stamped = True
            continue

        s_navs = start_navs_by_cat_day[cat_day_key]
        e_navs = end_navs_by_cat[cat_key]
        peer_returns = [
            ret for pid in s_navs.keys() | e_navs.keys()
            if pid != scheme.id
            and (ret := _simple_return_from_navs(s_navs.get(pid), e_navs.get(pid))) is not None
        ]
        cat_ret = Decimal(str(median(peer_returns))) if peer_returns else None

        row.later_result_json = {
            'checked_on': today.isoformat(),
            'fund_return_pct': str(fund_ret.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)),
            'category_middle_pct': (
                str(cat_ret.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))
                if cat_ret is not None else None
            ),
        }
        updated += 1
    if updated or stamped:
        db.flush()
    return updated
