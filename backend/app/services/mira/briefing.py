"""Stored, consented briefings. Reading never calculates an answer or fetches news."""
import asyncio
import json
from dataclasses import dataclass, replace
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from dateutil.relativedelta import relativedelta
from fastapi import HTTPException
from sqlalchemy import BigInteger, cast, func, or_, select, update

from app.models.enums import Relationship
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraBriefing, MiraGoalProfile, MiraInvestigation, MiraPreference
from app.models.transaction import Transaction
from app.models.reference import NavHistory
from app.models.user import HouseholdMember
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES
from app.services.home.context import ScopeContext, load_home_inputs
from app.services.home.units import build_units_timeline
from app.services.home.wealth import _period_flows, build_wealth_series
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.mira.dates import IST
from app.services.mira.detective.checks import event_after_move, event_precedes_move
from app.services.mira.detective.models import Investigation, Subject
from app.services.mira.detective.recipes import investigate
from app.services.mira.money_map import build_map, touches
from app.services.mira.money_text import day, percent, rupees
from app.services.mira.schemas import Briefing, Next, Row
from app.services.mira.skills.base import SkillContext
from app.services.mira.status import load_status
from app.services.mira.templates import say
from app.services.mira.world.events import events_since
from app.services.news.config import SECTOR_LABELS

ZERO = Decimal('0')


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def visible_members(db, user):
    return tuple(m for m in db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id)
        .order_by(HouseholdMember.created_at, HouseholdMember.id)) if m.relationship != Relationship.CHILD)


@dataclass(frozen=True)
class BriefingFacts:
    since: datetime
    until: datetime
    facts: dict
    sentences: dict[str, str]
    investigation: Investigation | None
    blocks: dict | None = None


def waved_away(db, user, kind):
    rows = [r for r in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id)
            .order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc())) if r.facts_json.get('event_kind') == kind][:2]
    return len(rows) == 2 and all(r.reaction == 'not_useful' for r in rows)


def _value(fund, on):
    units = next((u for d, u in reversed(fund.units_timeline) if d <= on), ZERO)
    if not units:
        return ZERO
    price = next((p for d, p in reversed(fund.navs) if d <= on), None)
    return units * price if price is not None else None


def _units(points, on):
    return next((u for d, u in reversed(points) if d <= on), ZERO)


def holdings_mark(db, user, ids):
    """One grouped query; scaled integer sums retain the stored monetary precision."""
    sums = [(name, scale) for name, scale in (
        ('amount', 100), ('units', 1000), ('nav', 10000), ('stamp_duty', 100), ('balance_units', 1000))]
    marks = {str(mid): {'count': 0, 'newest': None, **{name: '0' for name, _ in sums}} for mid in ids}
    if not ids:
        return marks
    rows = db.execute(select(Folio.household_member_id, func.count(), func.max(Import.uploaded_at),
        *(func.sum(cast(func.round(getattr(Transaction, name) * scale, 0), BigInteger)) for name, scale in sums))
        .join(Transaction, Transaction.folio_id == Folio.id).join(Import, Import.id == Transaction.import_id)
        .where(Folio.household_member_id.in_(ids), Folio.household_member_id.in_(
            select(HouseholdMember.id).where(HouseholdMember.user_id == user.id)))
        .group_by(Folio.household_member_id))
    for mid, count, uploaded, *values in rows:
        marks[str(mid)] = {'count': count, 'newest': utc(uploaded).isoformat(),
                          **{name: str(value or 0) for (name, _), value in zip(sums, values)}}
    return marks


def _drop_stale(db, user, now=None, *, marks=None):
    now = utc(now or datetime.now(timezone.utc))
    today = datetime.combine(now.astimezone(IST).date(), time.min, IST).astimezone(timezone.utc)
    rows = list(db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
        MiraBriefing.text_encrypted.is_not(None), MiraBriefing.until <= now,
        MiraBriefing.facts_json['stale'].as_boolean().is_not(True),
        or_(MiraBriefing.shown_at.is_(None), MiraBriefing.shown_at >= today))))
    ids = {UUID(mid) for row in rows for mid in row.facts_json.get('member_ids', [])}
    if marks is None:
        marks = holdings_mark(db, user, ids)
    by_members = {}
    for row in rows:
        members = tuple(sorted(row.facts_json.get('member_ids', [])))
        if members not in by_members:
            by_members[members] = {mid: marks.get(mid) for mid in members}
        if row.facts_json.get('holdings_mark') != by_members[members]:
            row.facts_json = {**row.facts_json, 'stale': True}
    db.flush()


def _known_prices(db, ids, on):
    held = {sid for sid, points in build_units_timeline(db, ids).items() if _units(points, on) > 0}
    return {str(sid): stamp.isoformat() for sid, stamp in db.execute(
        select(NavHistory.scheme_id, func.max(NavHistory.date)).where(
            NavHistory.scheme_id.in_(held), NavHistory.date <= on,
            NavHistory.date >= on-timedelta(days=10)).group_by(NavHistory.scheme_id))}


def _same_clash(one, two):
    """One sale between two people is told once, also when the buyer's next instalment comes."""
    return one.get('sale_id') == two.get('sale_id') and one.get('clash', {}).get('members') == two.get('clash', {}).get('members')


def clash_waits(db, user, facts):
    newest = db.scalar(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
        MiraBriefing.text_encrypted.is_not(None), MiraBriefing.facts_json['stale'].as_boolean().is_not(True)).order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc()).limit(1))
    return newest is not None and newest.shown_at is None and bool(newest.facts_json.get('clash')) and _same_clash(newest.facts_json, facts)


def _last_shown(db, user):
    """The last pop-up about prices. A clash tells nothing about them, so the move behind it is still to be told."""
    return next((row for row in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
        MiraBriefing.text_encrypted.is_not(None), MiraBriefing.shown_at.is_not(None))
        .order_by(MiraBriefing.until.desc())) if not row.facts_json.get('clash')), None)


def _clash_seen(db, user, facts):
    return any(row.facts_json.get('clash') and _same_clash(row.facts_json, facts)
        for row in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
            MiraBriefing.text_encrypted.is_not(None), MiraBriefing.shown_at.is_not(None))))


def _can_save(db, user, facts):
    if facts.get('clash') and _clash_seen(db, user, facts):
        return False
    if facts.get('pending'):
        return not any(row.facts_json.get('event_id') == facts['event_id'] for row in db.scalars(
            select(MiraBriefing).where(MiraBriefing.user_id == user.id, MiraBriefing.text_encrypted.is_not(None),
                or_(MiraBriefing.shown_at.is_not(None), MiraBriefing.facts_json['stale'].as_boolean().is_not(True)))))
    newest = next((row for row in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
        MiraBriefing.text_encrypted.is_not(None)).order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc()))
        # A shown but stale pop-up no longer dates the prices for a clash; _clash_seen stops the same one.
        if (row.shown_at is not None and not facts.get('clash') or not row.facts_json.get('stale'))
        and (facts.get('clash') or not row.facts_json.get('clash'))), None)
    if newest:
        old, new = newest.facts_json.get('price_dates'), facts.get('price_dates')
        if old and new:
            return any(stamp > old.get(sid, '') for sid, stamp in new.items())
        return newest.facts_json.get('nav_as_of', '') < facts.get('nav_as_of', '')
    return True


def _pending_briefing(db, user, since, until, ids, maps, inputs):
    total = sum((mapped.total_value for mapped in maps), ZERO)
    if total <= 0 or inputs.nav_as_of is None:
        return None
    candidates = []
    saved_events = {row.facts_json.get('event_id') for row in db.scalars(select(MiraBriefing).where(
        MiraBriefing.user_id == user.id, MiraBriefing.text_encrypted.is_not(None),
        or_(MiraBriefing.shown_at.is_not(None), MiraBriefing.facts_json['stale'].as_boolean().is_not(True))))}
    for event in events_since(db, until-timedelta(days=2)):
        if str(event.id) in saved_events:
            continue
        if utc(event.starts_at) > until or not event_after_move(event, inputs.nav_as_of):
            continue
        sector = next((t['key'] for t in event.main_tags if t['kind'] == 'sector'), None)
        if sector is None:
            continue
        # No market move is required or inferred for news that is not priced yet.
        sector_event = replace(event, tags=tuple(t for t in event.main_tags if t['kind'] == 'sector' and t['key'] == sector))
        affected = [t for mapped in maps if (t := touches(sector_event, mapped))]
        named = {name for t in affected for name in t.funds}
        priced = [f.navs[-1][0] for f in inputs.funds if f.name in named and f.navs]
        if not priced or not all(event_after_move(event, stamp) for stamp in priced):
            continue
        amount = sum((t.amount for t in affected), ZERO)
        score = amount / total / (2 if waved_away(db, user, event.kind) else 1)
        if score >= max(Decimal('0.001'), Decimal('2000') / total):
            candidates.append((score, str(event.id), event, sector, affected, amount, max(priced)))
    if not candidates:
        return None
    _, _, event, sector, affected, amount, price_day = max(candidates, key=lambda c: c[:2])
    named = {name for t in affected for name in t.funds}
    facts = dict(event_id=str(event.id), event_kind=event.kind, member_ids=[str(mid) for mid in ids],
        scheme_ids=[str(f.scheme_id) for f in inputs.funds if f.name in named], sector=sector,
        figures=dict(affected=str(amount), share_pct=str(amount / total * 100)),
        nav_as_of=price_day.isoformat(), news_as_of=until.isoformat(), pending=True,
        event_at=utc(event.starts_at).isoformat(),
        price_dates={str(f.scheme_id): max(d for d, _ in f.navs if d <= inputs.nav_as_of).isoformat()
                     for f in inputs.funds if f.navs and any(d <= inputs.nav_as_of for d, _ in f.navs)})
    return BriefingFacts(since, until, facts, {lang: f'“{event.title}”.' for lang in ('en', 'hi')}, None)


def make_briefing(db, user, since, until, *, include_clashes=True) -> BriefingFacts | None:
    mark = holdings_mark(db, user, [p.id for p in visible_members(db, user)])
    value = _make_briefing(db, user, since, until, include_clashes=include_clashes, marks=mark)
    if value is None:
        return None
    ids = value.facts.get('member_ids', [])
    return replace(value, facts={**value.facts, 'holdings_mark': {mid: mark[mid] for mid in ids if mid in mark}})


def _make_briefing(db, user, since, until, *, include_clashes=True, marks=None) -> BriefingFacts | None:
    status = load_status(db, user)
    if not status.enabled or not status.consent['mira'] or not status.popup:
        return None
    _drop_stale(db, user, until, marks=marks)
    since, until = max(utc(since), utc(until) - timedelta(days=30)), utc(until)
    if since >= until:
        return None
    people = visible_members(db, user)
    ids = tuple(p.id for p in people)
    if not ids:
        return None
    for mid in ids:
        require_member(db, user.id, mid)
    from app.services.mira.family_clash import find_clashes
    clashes = find_clashes(db, user, until.astimezone(IST).date()) if include_clashes else []
    if any(clash_waits(db, user, clash.facts) for clash in clashes):      # nobody has seen it yet: nothing may take its place
        return None
    for clash in clashes:
        if _clash_seen(db, user, clash.facts):
            continue
        pair = [UUID(mid) for mid in clash.facts['clash']['members']]
        sid = UUID(clash.facts['scheme_id'])
        stamp = db.scalar(select(func.max(NavHistory.date)).where(NavHistory.scheme_id == sid,
            NavHistory.date <= until.astimezone(IST).date()))
        if stamp is None:
            record_degraded('mira', 'clash_prices_missing', 'briefing', 'Stored clash fund price unavailable')
            continue
        facts = {**clash.facts, 'member_ids': [str(mid) for mid in pair],
            'scheme_ids': [str(sid)], 'nav_as_of': stamp.isoformat(),
            'price_dates': {str(sid): stamp.isoformat()}, 'news_as_of': until.isoformat()}
        if not _can_save(db, user, facts):
            continue
        blocks = {lang: [b.model_dump(mode='json') for b in clash.blocks(lang)] for lang in ('en', 'hi')}
        for lang, values in blocks.items():
            for block in values:
                if block['type'] == 'missing':
                    block['text'] = block['plain'] = say('error.figure_check', lang)
        sentences = {lang: ' '.join(b['text'] for b in values if b['type'] in {'sentence','missing'}) for lang, values in blocks.items()}
        return BriefingFacts(since, until, facts, sentences, None, blocks)
    scope = ScopeContext('aggregate', None, ids, (), None)
    on, start = until.astimezone(IST).date(), since.astimezone(IST).date()
    ctx = SkillContext(db, user, list(ids), '', on, status.language)
    inputs = asyncio.run(load_home_inputs(db, scope, on, nav_start=start-timedelta(days=10), view='fund'))
    local = since.astimezone(IST)
    known_day = local.date() - timedelta(days=local.time() < time(15, 30))
    marker = next((r for r in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id)
        .order_by(MiraBriefing.until.desc())) if r.facts_json.get('visit', {}).get('at') == since.isoformat()), None)
    snapshot = marker.facts_json['visit'].get('known_price_date') if marker else None
    floor = start-timedelta(days=10)
    known = [max((d for d, _ in f.navs if floor <= d <= known_day), default=None)
             for f in inputs.funds if _units(f.units_timeline, local.date()) > 0]
    if snapshot and floor <= datetime.fromisoformat(snapshot).date() <= known_day:
        start = datetime.fromisoformat(snapshot).date()
    elif known and all(d is not None for d in known):
        start = min(known)
    shown = _last_shown(db, user)
    if shown:
        since = max(since, utc(shown.until))
        start = max(start, datetime.fromisoformat(shown.facts_json['nav_as_of']).date())
    start = max(start, since.astimezone(IST).date()-timedelta(days=10))
    maps = [build_map(db, user, mid, on) for mid in ids]
    if not inputs.funds or inputs.nav_as_of is None or inputs.nav_as_of <= start:
        return _pending_briefing(db, user, since, until, ids, maps, inputs)
    wealth = build_wealth_series(db, scope, inputs, today=on, period='custom', custom=(start, inputs.nav_as_of))
    if wealth.empty or wealth.end_value <= 0:
        return None
    family_value = sum((mapped.total_value for mapped in maps), ZERO)
    if family_value <= 0:
        return None
    rows = db.execute(select(Transaction, Folio.scheme_id).join(Folio, Folio.id == Transaction.folio_id).where(
        Folio.household_member_id.in_(ids), Transaction.type.in_(_FUND_RELEVANT_TYPES),
        Transaction.date > start, Transaction.date <= wealth.end).order_by(Transaction.date, Transaction.id)).all()
    changes = {}
    for fund in inputs.funds:
        first, last = _value(fund, start), _value(fund, wealth.end)
        if first is None or last is None:
            record_degraded('mira', 'briefing_prices_missing', 'briefing', 'Comparable stored prices unavailable')
            continue
        flows = _period_flows([(t, sid) for t, sid in rows if sid == fund.scheme_id], {fund.scheme_id: fund.navs})
        changes[fund.name] = (fund.scheme_id, (last-first-sum((v for _, v in flows), ZERO)).quantize(Decimal('0.01')))
    candidates = []
    goal_due = db.scalar(select(MiraGoalProfile.id).where(MiraGoalProfile.user_id == user.id,
        MiraGoalProfile.included.is_(True), or_(MiraGoalProfile.member_id.in_(ids), MiraGoalProfile.member_id.is_(None)),
        MiraGoalProfile.target_date >= on, MiraGoalProfile.target_date <= on+relativedelta(years=2)).limit(1)) is not None
    window = datetime.combine(start, time(15,30), IST)
    for event in events_since(db, utc(window)):
        if utc(event.starts_at) > until or not event_precedes_move(event, wealth.end, since=start):
            continue
        affected = [t for mapped in maps if (t := touches(event, mapped)) and t.change_rupees is not None]
        if not affected:
            continue
        impact = sum((t.change_rupees for t in affected), ZERO)
        named = {name for t in affected for name in t.funds}
        options = [(abs(change), name, sid, change) for name, (sid, change) in changes.items() if name in named and change]
        options = [option for option in options if option[3] * impact > 0]
        if not options:
            continue
        score = abs(impact) / family_value * (2 if goal_due else 1) / (2 if waved_away(db, user, event.kind) else 1)
        if score < max(Decimal('0.001'), Decimal('2000') / family_value):
            continue
        candidates.append((score, str(event.id), event, affected, max(options)))
    if not candidates:
        return _pending_briefing(db, user, since, until, ids, maps, inputs)
    _, _, event, affected, (_, fund, sid, change) = max(candidates, key=lambda c: c[:2])
    amount = sum((t.amount for t in affected), ZERO)
    total = sum((m.total_value for m in maps), ZERO)
    share = amount / total * 100 if total else ZERO
    subject = Subject(kind='fund', scheme_id=sid)
    investigation = investigate(ctx, subject)
    sector = next((t['key'] for t in event.main_tags if t['kind'] == 'sector'), None)
    facts = dict(event_id=str(event.id), event_kind=event.kind, member_ids=[str(mid) for mid in ids],
        scheme_id=str(sid), scheme_ids=[str(f.scheme_id) for f in inputs.funds if f.name in {n for t in affected for n in t.funds}],
        subject=subject.model_dump(mode='json'), sector=sector,
        figures=dict(change=str(change), total_change=str(wealth.change_amount), affected=str(amount), share_pct=str(share)),
        nav_as_of=wealth.end.isoformat(), news_as_of=until.isoformat(),
        price_dates={str(f.scheme_id): max(d for d, _ in f.navs if d <= wealth.end).isoformat()
                     for f in inputs.funds if f.navs and any(d <= wealth.end for d, _ in f.navs)},
        pending=event_after_move(event, wealth.end), event_at=utc(event.starts_at).isoformat())
    sentences = {}
    for lang in ('en', 'hi'):
        text = say('briefing.touched.down' if change < 0 else 'briefing.touched.up', lang,
                   event=f'“{event.title}”.', fund=fund, change=rupees(abs(change)))
        if change < 0 and wealth.change_amount > 0:
            text += ' ' + say('briefing.more_than_made_up', lang, who='you', total_change=rupees(wealth.change_amount))
        elif wealth.change_amount < 0:
            text += ' ' + say('briefing.total_down', lang, who='you', total_change=rupees(abs(wealth.change_amount)))
        sentences[lang] = text
    return BriefingFacts(since, until, facts, sentences, investigation)


def save_briefing(db, user, value):
    if value is None:
        return None
    db.scalar(select(MiraPreference).where(MiraPreference.user_id == user.id).with_for_update())
    mark = holdings_mark(db, user, [UUID(mid) for mid in value.facts.get('member_ids', [])])
    if 'holdings_mark' in value.facts and value.facts['holdings_mark'] != mark:
        _drop_stale(db, user)
        return None
    if not _can_save(db, user, value.facts):
        return None
    payload = {**value.sentences, **({'clash_blocks': value.blocks} if value.blocks else {})}
    facts = {**value.facts, 'holdings_mark': mark}
    row = MiraBriefing(user_id=user.id, since=value.since, until=value.until, facts_json=facts,
        text_encrypted=encrypt_bytes(json.dumps(payload, ensure_ascii=False).encode()))
    db.add(row)
    db.flush()
    if value.investigation:
        db.add(MiraInvestigation(briefing_id=row.id, **value.investigation.storage()))
    db.flush()
    return row


def briefing_since(db, user, now):
    marker = next((r for r in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id)
        .order_by(MiraBriefing.until.desc())) if r.facts_json.get('visit')), None)
    pref = db.get(MiraPreference, user.id)
    previous = datetime.fromisoformat(marker.facts_json['visit']['since']) if marker else pref.last_seen_at if pref and pref.last_seen_at else now-timedelta(days=30)
    shown = _last_shown(db, user)
    return max(utc(previous), utc(shown.until) if shown else utc(previous), utc(now)-timedelta(days=30))


def _readable(db, user, row):
    visible = {str(m.id) for m in visible_members(db, user)}
    saved = row.facts_json.get('member_ids', [])
    try:
        for mid in saved:
            require_member(db, user.id, UUID(mid))
    except (HTTPException, ValueError):
        return False
    return bool(saved) and set(saved).issubset(visible)


def current(db, user, now) -> Briefing | None:
    status = load_status(db, user)
    if not status.enabled or not status.consent['mira'] or not status.popup:
        return None
    now = utc(now)
    pref = db.scalar(select(MiraPreference).where(MiraPreference.user_id == user.id)
        .with_for_update().execution_options(populate_existing=True))
    if pref is None:
        # Preferences are normally made by consent. Nothing unconsented is inserted here.
        return None
    _drop_stale(db, user, now)
    previous = utc(pref.last_seen_at) if pref.last_seen_at else now-timedelta(days=30)
    visit = db.execute(update(MiraPreference).where(MiraPreference.user_id == user.id,
        or_(MiraPreference.last_seen_at.is_(None), MiraPreference.last_seen_at <= now-timedelta(hours=4)))
        .values(last_seen_at=now).returning(MiraPreference.user_id).execution_options(synchronize_session='fetch')).first()
    if visit:
        prices = _known_prices(db, [m.id for m in visible_members(db,user)], now.astimezone(IST).date())
        db.add(MiraBriefing(user_id=user.id, since=previous, until=now,
            facts_json={'visit': {'since': previous.isoformat(), 'at': now.isoformat(),
                'known_price_date': min(prices.values()) if prices else None}}))
        db.flush()
    rows = list(db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
        MiraBriefing.text_encrypted.is_not(None), MiraBriefing.until <= now,
        MiraBriefing.facts_json['stale'].as_boolean().is_not(True)).order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc())))
    today = now.astimezone(IST).date()
    row = rows[0] if rows else None
    if row and row.shown_at and utc(row.shown_at).astimezone(IST).date() != today:
        return None
    if row and row.shown_at is None:
        if not visit:
            return None
        if row and _readable(db, user, row):
            claimed = db.execute(update(MiraBriefing).where(MiraBriefing.id == row.id,
                MiraBriefing.shown_at.is_(None)).values(shown_at=now).returning(MiraBriefing.id)).first()
            if not claimed:
                return None
    if row is None or not _readable(db, user, row):
        return None
    facts, lang = row.facts_json, status.language
    sentences = json.loads(decrypt_bytes(row.text_encrypted))
    if facts.get('clash'):
        from app.services.mira.family_clash import _pair, _silenced
        if _pair(facts) in _silenced(db, user, today):
            return None
        blocks = sentences['clash_blocks'][lang]
        rows = [Row.model_validate(r) for b in blocks if b['type'] == 'rows' for r in b['rows']]
        items = [Next.model_validate(i) for b in blocks if b['type'] == 'next' for i in b['items']]
        items.append(Next(label=say('clash.button.both_right', lang), do=dict(kind='react',target='briefing',id=str(row.id),value='both_right')))
        return Briefing(id=str(row.id),since=say('briefing.since',lang,since=day(utc(row.since).astimezone(IST).date(),lang)),
            sentence=sentences[lang], rows=rows, items=items, footer=say('check.prices',lang,date=day(datetime.fromisoformat(facts['nav_as_of']).date(),lang)))
    figures = facts['figures']
    rows = []
    if facts.get('sector'):
        rows.append(Row(label=say('briefing.own_money', lang, sector=SECTOR_LABELS.get(facts['sector'], facts['sector'])),
            value=f"{rupees(figures['affected'])}, {percent(figures['share_pct'])}"))
    if facts.get('pending'):
        rows.append(Row(label=say('briefing.not_in_prices', lang), value=day(datetime.fromisoformat(facts['event_at']).astimezone(IST).date(), lang)))
    items = [Next(label=say(f'briefing.button.{key}', lang), primary=True if key == 'what' else None, do=action)
        for key, action in (('what', dict(kind='ask', text=say('briefing.button.what', lang))),
            ('how', dict(kind='ask', text=say('briefing.button.how', lang))), ('talk', dict(kind='focus')),
            ('not_useful', dict(kind='react', target='briefing', id=str(row.id), value='not_useful')))]
    return Briefing(id=str(row.id), since=say('briefing.since', lang, since=day(utc(row.since).astimezone(IST).date(), lang)),
        sentence=sentences[lang], rows=rows, items=items, footer=say('briefing.footer', lang,
            price_date=day(datetime.fromisoformat(facts['nav_as_of']).date(), lang), news_time=utc(row.until).astimezone(IST).strftime('%H:%M')))


def families_for_refresh(db, scheme_ids):
    wanted = {str(sid) for sid in scheme_ids}
    return {r.user_id for r in db.scalars(select(MiraBriefing)) if wanted.intersection(r.facts_json.get('scheme_ids', []))}
