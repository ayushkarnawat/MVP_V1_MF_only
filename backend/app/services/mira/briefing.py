"""Stored, consented briefings. Reading never calculates an answer or fetches news."""
import asyncio
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from dateutil.relativedelta import relativedelta
from fastapi import HTTPException
from sqlalchemy import or_, select, update

from app.models.enums import Relationship
from app.models.folio import Folio
from app.models.mira import MiraBriefing, MiraGoalProfile, MiraInvestigation, MiraPreference
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES
from app.services.home.context import ScopeContext, load_home_inputs
from app.services.home.wealth import _period_flows, build_wealth_series
from app.services.import_.crypto import decrypt_bytes, encrypt_bytes
from app.services.mira.dates import IST
from app.services.mira.detective.checks import event_after_move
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
    investigation: Investigation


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


def make_briefing(db, user, since, until) -> BriefingFacts | None:
    status = load_status(db, user)
    if not status.enabled or not status.consent['mira'] or not status.popup:
        return None
    since, until = max(utc(since), utc(until) - timedelta(days=30)), utc(until)
    if since >= until:
        return None
    people = visible_members(db, user)
    ids = tuple(p.id for p in people)
    if not ids:
        return None
    for mid in ids:
        require_member(db, user.id, mid)
    scope = ScopeContext('aggregate', None, ids, (), None)
    on, start = until.astimezone(IST).date(), since.astimezone(IST).date()
    ctx = SkillContext(db, user, list(ids), '', on, status.language)
    inputs = asyncio.run(load_home_inputs(db, scope, on, nav_start=start-timedelta(days=10), view='fund'))
    if not inputs.funds or inputs.nav_as_of is None or inputs.nav_as_of <= start:
        return None
    wealth = build_wealth_series(db, scope, inputs, today=on, period='custom', custom=(start, inputs.nav_as_of))
    if wealth.empty or wealth.end_value <= 0:
        return None
    maps = [build_map(db, user, mid, on) for mid in ids]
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
    for event in events_since(db, since):
        if utc(event.starts_at) > until:
            continue
        affected = [t for mapped in maps if (t := touches(event, mapped)) and t.change_rupees is not None]
        if not affected:
            continue
        impact = sum((t.change_rupees for t in affected), ZERO)
        named = {name for t in affected for name in t.funds}
        options = [(abs(change), name, sid, change) for name, (sid, change) in changes.items() if name in named and change]
        if not options:
            continue
        score = abs(impact) / family_value * (2 if goal_due else 1) / (2 if waved_away(db, user, event.kind) else 1)
        if score < max(Decimal('0.001'), Decimal('2000') / family_value):
            continue
        candidates.append((score, str(event.id), event, affected, max(options)))
    if not candidates:
        return None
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
    row = MiraBriefing(user_id=user.id, since=value.since, until=value.until, facts_json=value.facts,
        text_encrypted=encrypt_bytes(json.dumps(value.sentences, ensure_ascii=False).encode()))
    db.add(row)
    db.flush()
    db.add(MiraInvestigation(briefing_id=row.id, **value.investigation.storage()))
    db.flush()
    return row


def briefing_since(db, user, now):
    marker = next((r for r in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id)
        .order_by(MiraBriefing.until.desc())) if r.facts_json.get('visit')), None)
    pref = db.get(MiraPreference, user.id)
    previous = datetime.fromisoformat(marker.facts_json['visit']['since']) if marker else pref.last_seen_at if pref and pref.last_seen_at else now-timedelta(days=30)
    return max(utc(previous), utc(now)-timedelta(days=30))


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
    anchor = db.scalar(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
        MiraBriefing.until <= now).order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc()).limit(1).with_for_update())
    if anchor is None:
        record_degraded('mira', 'visit_history_unavailable', 'briefing', 'A prior visit cannot be retained without a stored briefing')
        return None
    pref = db.get(MiraPreference, user.id)
    if pref is None:
        # Preferences are normally made by consent. Nothing unconsented is inserted here.
        return None
    previous = utc(pref.last_seen_at) if pref.last_seen_at else now-timedelta(days=30)
    visit = db.execute(update(MiraPreference).where(MiraPreference.user_id == user.id,
        or_(MiraPreference.last_seen_at.is_(None), MiraPreference.last_seen_at <= now-timedelta(hours=4)))
        .values(last_seen_at=now).returning(MiraPreference.user_id).execution_options(synchronize_session='fetch')).first()
    if visit:
        anchor.facts_json = {**anchor.facts_json, 'visit': {'since': previous.isoformat(), 'at': now.isoformat()}}
        db.flush()
    rows = list(db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id,
        MiraBriefing.text_encrypted.is_not(None), MiraBriefing.until <= now).order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc())))
    today = now.astimezone(IST).date()
    row = next((r for r in rows if r.shown_at and utc(r.shown_at).astimezone(IST).date() == today), None)
    if row is None and visit:
        row = next((r for r in rows if r.shown_at is None), None)
        if row and _readable(db, user, row):
            claimed = db.execute(update(MiraBriefing).where(MiraBriefing.id == row.id,
                MiraBriefing.shown_at.is_(None)).values(shown_at=now).returning(MiraBriefing.id)).first()
            if not claimed:
                return None
    if row is None or not _readable(db, user, row):
        return None
    facts, lang = row.facts_json, status.language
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
    sentences = json.loads(decrypt_bytes(row.text_encrypted))
    return Briefing(id=str(row.id), since=say('briefing.since', lang, since=day(utc(row.since).astimezone(IST).date(), lang)),
        sentence=sentences[lang], rows=rows, items=items, footer=say('briefing.footer', lang,
            price_date=day(datetime.fromisoformat(facts['nav_as_of']).date(), lang), news_time=utc(row.until).astimezone(IST).strftime('%H:%M')))


def families_for_refresh(db, scheme_ids):
    wanted = {str(sid) for sid in scheme_ids}
    return {r.user_id for r in db.scalars(select(MiraBriefing)) if wanted.intersection(r.facts_json.get('scheme_ids', []))}
