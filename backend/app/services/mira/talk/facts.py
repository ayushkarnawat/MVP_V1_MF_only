"""Fact sheet builder and freshness check for Mira free conversation."""
import hashlib
import re
import threading
from collections import Counter, OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import Relationship
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraGoalProfile, MiraMemory, MiraWorldEvent
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.admin.degraded import record_degraded
from app.services.home.movers import load_sector_weights
from app.services.mira.compose import all_figures, result_sentences
from app.services.mira.dates import today_ist
from app.services.mira.goals import list_goals
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_text import show
from app.services.mira.redact import redact
from app.services.mira.registry import all_skills
from app.services.mira.ordinary_words import ORDINARY
from app.services.mira.resolve import name_spans
from app.services.mira.schemas import Lang
from app.services.mira.skills.base import Figure, SkillContext, SkillResult
from app.services.mira.status import load_status
from app.services.mira.templates.working import TEXTS as LABELS
from app.services.mira.world.events import events_since
from app.services.settings import get_setting

MAX_FACTS = 40
MAX_LINE_LENGTH = 160
MAX_GOALS = 6
MAX_LIMITS = 4
MAX_EVENTS = 4
MAX_SIPS = 5

_SUMMARY_SKILLS = (
    'portfolio.total_value',
    'portfolio.returns',
    'portfolio.change_explained',
    'portfolio.allocation',
    'overlap.sector',
    'tax.allowance_left',
)
_HOLDING_SKILLS = (
    'portfolio.holdings',
    'portfolio.movers',
)

_AMC_GENERIC = frozenset({
    'mutual', 'fund', 'funds', 'asset', 'management', 'company', 'india',
    'amc', 'private', 'limited', 'ltd', 'trustee', 'investment', 'managers',
})

_RELATION_ALIASES: dict[Relationship, tuple[str, ...]] = {
    Relationship.SPOUSE: ('spouse', 'wife', 'husband', 'patni', 'pati', 'पत्नी', 'पति'),
    Relationship.PARENT: ('parent', 'mother', 'father', 'mom', 'dad', 'mummy', 'papa', 'maa', 'मम्मी', 'पापा', 'माँ', 'पिता'),
    Relationship.SIBLING: ('sibling', 'brother', 'sister', 'bhai', 'behen', 'भाई', 'बहन'),
}


@dataclass(frozen=True)
class Fact:
    text: str
    owner: str
    period: str | None
    as_of: date | None
    figures: tuple[str, ...]
    key: str
    signs: tuple[int, ...] = ()
    kinds: tuple[str, ...] = ()


@dataclass(frozen=True)
class FactSheet:
    facts: tuple[Fact, ...]
    made_at: datetime
    version: str
    funds: tuple[str, ...] = ()
    members: tuple[str, ...] = ()
    events: tuple[str, ...] = ()
    houses: tuple[str, ...] = ()
    self_owner: str | None = None
    owner_aliases: tuple[tuple[str, str], ...] = ()
    child_names: tuple[str, ...] = ()
    surnames: tuple[str, ...] = ()
    fund_sectors: tuple[tuple[str, str], ...] = ()      # (held fund, a sector that is at least a tenth of it)


def _first_name(name: str) -> str:
    parts = name.strip().split()
    return parts[0] if parts else name.strip()


def _family_label(language: Lang) -> str:
    return 'आपका परिवार' if language == 'hi' else 'your family'


def _child_label(language: Lang) -> str:
    return 'बच्चा' if language == 'hi' else 'a child'


def _build_adult_display_names(adults: list[HouseholdMember]) -> dict[UUID, str]:
    firsts = [_first_name(m.name) for m in adults]
    first_counts = Counter(f.casefold() for f in firsts if f)

    base_labels: list[tuple[HouseholdMember, str]] = []
    for member in adults:
        first = _first_name(member.name)
        if first_counts[first.casefold()] > 1:
            if member.relationship == Relationship.OTHER and member.relationship_other_label:
                rel = member.relationship_other_label.strip()
            elif member.relationship is not None:
                rel = member.relationship.value
            else:
                rel = 'member'
            base = f'{first} ({rel})'
        else:
            base = first
        base_labels.append((member, base))

    base_counts = Counter(lbl.casefold() for _, lbl in base_labels)
    seen_counts: Counter[str] = Counter()
    display: dict[UUID, str] = {}
    for member, base in base_labels:
        key = base.casefold()
        if base_counts[key] > 1:
            seen_counts[key] += 1
            display[member.id] = f'{base} {seen_counts[key]}'
        else:
            display[member.id] = base
    return display


def _extract_child_and_surnames(
    all_members: Sequence[HouseholdMember],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    adult_firsts = {_first_name(m.name).casefold() for m in all_members if m.relationship != Relationship.CHILD and m.name}
    child_names: list[str] = []
    surnames: list[str] = []
    for member in all_members:
        parts = member.name.strip().split()
        if not parts:
            continue
        if member.relationship == Relationship.CHILD:
            if member.name.strip() not in child_names:
                child_names.append(member.name.strip())
            if parts[0].casefold() not in adult_firsts and parts[0] not in child_names:
                child_names.append(parts[0])
        for part in parts[1:]:
            if len(part) >= 2 and part.casefold() not in adult_firsts and part not in surnames:
                surnames.append(part)
    child_names.sort(key=len, reverse=True)
    surnames.sort(key=len, reverse=True)
    return tuple(child_names), tuple(surnames)


def scrub_names(
    text: str,
    child_names: Sequence[str],
    surnames: Sequence[str],
    language: Lang,
) -> str:
    result = text
    replacement = _child_label(language)
    for cname in child_names:
        if cname:
            for start, end in sorted(name_spans(result, cname), reverse=True):
                result = result[:start] + replacement + result[end:]
    for sname in surnames:
        if sname:
            for start, end in sorted(name_spans(result, sname), reverse=True):
                if result[start:end].casefold() not in ORDINARY:            # "दस लाख", "दर" are not Das and Dar
                    result = result[:start] + result[end:]
    return ' '.join(result.split())


def _anonymise_owner(
    text: str,
    adults: list[HouseholdMember],
    display_names: dict[UUID, str],
    child_names: Sequence[str],
    surnames: Sequence[str],
    language: Lang,
) -> str:
    result = text
    for member in adults:
        short = display_names[member.id]
        if member.name and short and member.name != short:
            result = result.replace(member.name, short)
    return scrub_names(result, child_names, surnames, language)


def _clean_line(
    text: str,
    adults: list[HouseholdMember],
    display_names: dict[UUID, str],
    child_names: Sequence[str],
    surnames: Sequence[str],
    language: Lang,
) -> str:
    cleaned = redact(_anonymise_owner(text.replace('**', ''), adults, display_names, child_names, surnames, language))
    if len(cleaned) <= MAX_LINE_LENGTH:
        return cleaned
    return cleaned[: MAX_LINE_LENGTH - 1].rstrip() + '…'


def _owner_display(owner: str, adults: list[HouseholdMember], display_names: dict[UUID, str]) -> str:
    for member in adults:
        if owner == member.name:
            return display_names[member.id]
    return owner


def _figure_kind(skill_key: str, fig_key: str, unit: str) -> str:
    if unit == 'date':
        return 'date'
    if unit == 'count' and not skill_key.startswith('sips.'):
        return 'count'
    if fig_key in ('total', 'holding_value', 'allocation_total', 'allocation_value', 'sector_amount', 'stock_amount', 'amount', 'size'):
        return 'value'
    if fig_key in ('put_in', 'lot_cost', 'sip_invested'):
        return 'invested'
    if fig_key in ('total_change', 'market', 'change_magnitude', 'mover_change', 'realised_lt', 'realised_st', 'gain'):
        return 'gain'
    if fig_key in ('lifetime_xirr', 'current_holdings_xirr', 'lifetime_since_purchase', 'current_holdings_since_purchase',
                   'ret_1y', 'ret_3y', 'ret_5y', 'portfolio_period_pct', 'benchmark_period_pct', 'gap'):
        return 'return'
    if fig_key in ('share', 'sector_share', 'stock_share', 'overlap_share', 'overlap_pct', 'portfolio_overlap_pct', 'weight'):
        return 'share'
    if fig_key in ('sip_amount', 'sip_monthly', 'sip_count'):
        return 'sip'
    if fig_key in ('allowance_left', 'allowance_limit', 'estimated_tax', 'tax'):
        return 'tax'
    if skill_key.startswith('tax.'):
        return 'tax'
    if skill_key.startswith('sips.'):
        return 'sip'
    if 'returns' in skill_key:
        return 'return'
    if skill_key.startswith('overlap.') and unit == 'pct':
        return 'share'
    if 'movers' in skill_key or 'change' in skill_key:
        return 'gain'
    return 'value'


# A figure said without its sign ("down ₹10,000") takes the direction of the figure it was made from.
_SIGNED_BY = {'change_magnitude': 'total_change', 'gap_magnitude': 'gap'}


def _figure_sign(fig: Figure, figures: Sequence[Figure] = ()) -> int:
    if fig.unit in ('date', 'text', 'count'):
        return 0
    if source := _SIGNED_BY.get(fig.key):
        fig = next((other for other in figures if other.key == source and other.owner == fig.owner), None)
        if fig is None:
            return 0
    if isinstance(fig.value, Decimal):
        if fig.value > 0:
            return 1
        if fig.value < 0:
            return -1
    return 0


def _collect_meta(
    figures: Sequence[Figure],
    text: str,
    skill_key: str,
    language: Lang,
) -> tuple[tuple[str, ...], tuple[int, ...], tuple[str, ...]]:
    figs: list[str] = []
    signs: list[int] = []
    kinds: list[str] = []
    for fig in figures:
        if fig.unit not in ('inr', 'pct', 'units', 'count', 'date'):
            continue
        rendered = show(fig.value, fig.unit, language)
        if rendered in text and rendered not in figs:
            figs.append(rendered)
            signs.append(_figure_sign(fig, figures))
            kinds.append(_figure_kind(skill_key, fig.key, fig.unit))
    return tuple(figs), tuple(signs), tuple(kinds)


def _facts_from_result(
    result: SkillResult,
    language: Lang,
    adults: list[HouseholdMember],
    display_names: dict[UUID, str],
    child_names: Sequence[str],
    surnames: Sequence[str],
    funds_seen: list[str],
) -> list[Fact]:
    facts: list[Fact] = []
    all_figs = all_figures(result)
    dates = sorted(result.data_dates.values())
    default_as_of = dates[-1] if dates else next((f.as_of for f in all_figs if f.as_of is not None), None)

    sentences = result_sentences(result, language)
    for sentence in sentences:
        owner = _owner_display(result.figures[0].owner, adults, display_names) if result.figures else _family_label(language)
        period = next((f.period for f in result.figures if f.period), None)
        as_of = next((f.as_of for f in result.figures if f.as_of), default_as_of)
        if not owner or as_of is None:
            continue
        date_str = show(as_of, 'date', language)
        raw_line = sentence
        if date_str not in raw_line:
            when_part = f'{period}; {date_str}' if period else date_str
            raw_line = f'{raw_line.rstrip()} ({when_part})'
        text = _clean_line(raw_line, adults, display_names, child_names, surnames, language)
        figs, signs, kinds = _collect_meta(result.figures, text, result.formula, language)
        if date_str in text and date_str not in figs:
            figs = (*figs, date_str)
            signs = (*signs, 0)
            kinds = (*kinds, 'date')
        facts.append(Fact(
            text=text, owner=owner, period=period, as_of=as_of,
            figures=figs, key=result.formula, signs=signs, kinds=kinds,
        ))

    if not sentences:
        for fig in result.figures:
            if fig.unit in ('text', 'date') or fig.key in ('change_magnitude', 'gap_magnitude'):
                continue
            label_entry = LABELS.get('figure.' + fig.key)
            if label_entry is None:
                continue
            owner = _owner_display(fig.owner, adults, display_names)
            as_of = fig.as_of or default_as_of
            if not owner or as_of is None:
                continue
            date_str = show(as_of, 'date', language)
            when_part = f'{fig.period}; {date_str}' if fig.period else date_str
            val_str = show(fig.value, fig.unit, language)
            what_label = label_entry[language][0]
            raw_line = f'{owner} · {what_label}: {val_str} ({when_part})'
            text = _clean_line(raw_line, adults, display_names, child_names, surnames, language)
            figs, signs, kinds = _collect_meta((fig,), text, result.formula, language)
            if date_str in text and date_str not in figs:
                figs = (*figs, date_str)
                signs = (*signs, 0)
                kinds = (*kinds, 'date')
            facts.append(Fact(
                text=text, owner=owner, period=fig.period, as_of=as_of,
                figures=figs, key=result.formula, signs=signs, kinds=kinds,
            ))

    for group in result.rows.values():
        for row in group:
            row_figs = tuple(row.values())
            name_fig = row.get('name')
            if name_fig is not None and isinstance(name_fig.value, str):
                if result.formula in ('portfolio.holdings', 'portfolio.movers', 'sips.list'):
                    if name_fig.value not in funds_seen:
                        funds_seen.append(name_fig.value)
            owner = _owner_display(row_figs[0].owner, adults, display_names) if row_figs else ''
            period = next((f.period for f in row_figs if f.period), None)
            as_of = next((f.as_of for f in row_figs if f.as_of), default_as_of)
            if not owner or as_of is None:
                continue
            val_figs = [f for k, f in row.items() if k != 'name' and f.unit != 'text']
            labeled_figs = [f for f in val_figs if ('figure.' + f.key) in LABELS]
            if not labeled_figs:
                continue
            val_strs = [show(f.value, f.unit, language) for f in labeled_figs]
            what_labels = list(dict.fromkeys(LABELS['figure.' + f.key][language][0] for f in labeled_figs))
            date_str = show(as_of, 'date', language)
            when_part = f'{period}; {date_str}' if period else date_str
            suffix = f': {", ".join(val_strs)} ({when_part})'
            what_suffix = f' ({", ".join(what_labels)})' if name_fig is not None else ''
            prefix = f'{owner} · '
            max_label = MAX_LINE_LENGTH - len(prefix) - len(what_suffix) - len(suffix)
            if max_label < 6:
                continue
            if name_fig is not None:
                label = _anonymise_owner(str(name_fig.value), adults, display_names, child_names, surnames, language)
                if len(label) > max_label:
                    label = label[: max_label - 1].rstrip() + '…'
                what_part = f'{label}{what_suffix}'
            else:
                what_part = ', '.join(what_labels)
            text = _clean_line(f'{prefix}{what_part}{suffix}', adults, display_names, child_names, surnames, language)
            figs, signs, kinds = _collect_meta(labeled_figs, text, result.formula, language)
            if date_str in text and date_str not in figs:
                figs = (*figs, date_str)
                signs = (*signs, 0)
                kinds = (*kinds, 'date')
            facts.append(Fact(
                text=text, owner=owner, period=period, as_of=as_of,
                figures=figs, key=result.formula, signs=signs, kinds=kinds,
            ))
    return facts


def _sheet_version(db: Session, user: User) -> str:
    today = today_ist()
    nav_rows = db.execute(
        select(Folio.scheme_id, func.max(NavHistory.date))
        .join(NavHistory, NavHistory.scheme_id == Folio.scheme_id)
        .join(HouseholdMember, HouseholdMember.id == Folio.household_member_id)
        .where(HouseholdMember.user_id == user.id, HouseholdMember.relationship.is_distinct_from(Relationship.CHILD))
        .group_by(Folio.scheme_id)
        .order_by(Folio.scheme_id)
    ).all()
    nav_sig = ','.join(f'{sid}:{dt}' for sid, dt in nav_rows)

    imp_row = db.execute(
        select(func.max(Import.confirmed_at), func.max(Import.uploaded_at), func.count(Import.id))
        .join(HouseholdMember, HouseholdMember.id == Import.household_member_id)
        .where(HouseholdMember.user_id == user.id)
    ).one()
    txn_row = db.execute(
        select(func.count(Transaction.id), func.max(Transaction.date))
        .join(Folio, Folio.id == Transaction.folio_id)
        .join(HouseholdMember, HouseholdMember.id == Folio.household_member_id)
        .where(HouseholdMember.user_id == user.id)
    ).one()
    folio_row = db.execute(
        select(func.count(Folio.id), func.max(Folio.last_seen_as_of))
        .join(HouseholdMember, HouseholdMember.id == Folio.household_member_id)
        .where(HouseholdMember.user_id == user.id)
    ).one()
    goal_row = db.execute(
        select(func.max(MiraGoalProfile.updated_at), func.count(MiraGoalProfile.id))
        .where(MiraGoalProfile.user_id == user.id)
    ).one()
    limit_row = db.execute(
        select(func.count(MiraMemory.id), func.max(MiraMemory.confirmed_at))
        .where(MiraMemory.user_id == user.id, MiraMemory.kind == 'limit', MiraMemory.confirmed_at.is_not(None))
    ).one()
    event_row = db.execute(
        select(func.count(MiraWorldEvent.id), func.max(MiraWorldEvent.starts_at))
    ).one()

    people = db.execute(select(HouseholdMember.id, HouseholdMember.name, HouseholdMember.relationship)
                        .where(HouseholdMember.user_id == user.id).order_by(HouseholdMember.id)).all()
    amounts = db.execute(select(func.sum(Transaction.amount), func.sum(Transaction.units))
                         .join(Folio, Folio.id == Transaction.folio_id)
                         .join(HouseholdMember, HouseholdMember.id == Folio.household_member_id)
                         .where(HouseholdMember.user_id == user.id)).one()

    status = load_status(db, user)
    consent_sig = ','.join(f'{k}:{bool(v)}' for k, v in sorted(status.consent.items()))
    packs_off = ','.join(sorted(str(p) for p in get_setting(db, 'mira.packs_off', [])))

    parts = (
        nav_sig,
        imp_row[0], imp_row[1], imp_row[2],
        txn_row[0], txn_row[1],
        folio_row[0], folio_row[1],
        goal_row[0], goal_row[1],
        limit_row[0], limit_row[1],
        event_row[0], event_row[1],
        status.language,
        status.enabled,
        consent_sig,
        packs_off,
        [tuple(row) for row in people],
        tuple(amounts),
        today.isoformat(),
    )
    raw = '|'.join(str(part or '') for part in parts)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def fresh(db: Session, user: User, sheet: FactSheet) -> bool:
    """Return True when no newer price, import, transaction, folio, goal, limit, event, setting or day has arrived."""
    return sheet.version == _sheet_version(db, user)


def _load_amc_houses(db: Session) -> tuple[str, ...]:
    amcs = db.scalars(select(Scheme.amc_name).distinct()).all()
    words: list[str] = []
    seen: set[str] = set()
    for amc in amcs:
        for tok in re.findall(r'[A-Za-z0-9]+', amc or ''):
            low = tok.casefold()
            if len(tok) >= 2 and low not in _AMC_GENERIC and low not in seen:
                seen.add(low)
                words.append(tok)
    return tuple(words)


def _fund_sectors(db: Session, member_ids: list[UUID], today: date) -> tuple[tuple[str, str], ...]:
    names = dict(db.execute(
        select(Scheme.id, Scheme.name).join(Folio, Folio.scheme_id == Scheme.id).where(Folio.household_member_id.in_(member_ids))
    ).all())
    weights = load_sector_weights(db, list(names), today)
    return tuple(sorted((names[sid], sector) for sid, parts in weights.items() for sector, share in parts.items() if share >= 10))


def facts_at_login(db: Session, user: User) -> FactSheet:
    """Build a bounded FactSheet (<= 40 lines, <= 160 chars each) from stored data only."""
    status = load_status(db, user)
    language: Lang = status.language
    today = today_ist()
    now = datetime.now(timezone.utc)

    all_members = list(db.scalars(
        select(HouseholdMember)
        .where(HouseholdMember.user_id == user.id)
        .order_by(HouseholdMember.created_at, HouseholdMember.id)
    ).all())
    adults = [m for m in all_members if m.relationship != Relationship.CHILD]
    display_names = _build_adult_display_names(adults)
    child_names, surnames = _extract_child_and_surnames(all_members)

    adult_ids = [member.id for member in adults]
    member_names = tuple(dict.fromkeys(display_names[m.id] for m in adults if m.name))
    self_member = next((m for m in adults if m.relationship == Relationship.SELF), adults[0] if len(adults) == 1 else None)
    self_owner = display_names[self_member.id] if self_member is not None else None

    owner_aliases: list[tuple[str, str]] = []
    rel_counts = Counter(m.relationship for m in adults if m.relationship in _RELATION_ALIASES)
    for member in adults:
        if member.relationship in _RELATION_ALIASES and rel_counts[member.relationship] == 1:
            dname = display_names[member.id]
            for alias in _RELATION_ALIASES[member.relationship]:
                owner_aliases.append((alias, dname))

    skills = {entry.key: entry for entry in all_skills()}
    packs_off = set(get_setting(db, 'mira.packs_off', []))

    scopes: list[tuple[list[UUID], str]] = []
    if len(adults) > 1:
        scopes.append((adult_ids, _family_label(language)))
    for member in adults:
        scopes.append(([member.id], display_names[member.id]))

    facts: list[Fact] = []
    funds_seen: list[str] = []
    seen_texts: set[str] = set()
    family = _family_label(language)

    def add_fact(item: Fact) -> bool:
        if len(facts) >= MAX_FACTS or not item.text or item.text in seen_texts:
            return False
        seen_texts.add(item.text)
        facts.append(item)
        return True

    # 1. Goals (up to 6)
    goals_added = 0
    for goal in list_goals(db, user):
        if not goal.on or goals_added >= MAX_GOALS:
            continue
        figs: list[str] = []
        signs: list[int] = []
        kinds: list[str] = []
        clean_goal_name = scrub_names(goal.name, child_names, surnames, language)
        parts: list[str] = [clean_goal_name]
        if goal.amount_today is not None:
            amt = show(Decimal(goal.amount_today), 'inr', language)
            parts.append(amt)
            figs.append(amt)
            signs.append(1 if Decimal(goal.amount_today) > 0 else 0)
            kinds.append('value')
        target_dt = date.fromisoformat(goal.target_date) if goal.target_date else today
        dt_str = show(target_dt, 'date', language)
        parts.append(dt_str)
        figs.append(dt_str)
        signs.append(0)
        kinds.append('date')
        text = _clean_line(f'{family} · Goal: {" · ".join(parts)}', adults, display_names, child_names, surnames, language)
        if add_fact(Fact(text=text, owner=family, period=None, as_of=target_dt,
                         figures=tuple(figs), key='goal', signs=tuple(signs), kinds=tuple(kinds))):
            goals_added += 1

    # 2. Confirmed limits (up to 4)
    limits_added = 0
    for kind, mem_text in confirmed_memory_texts(db, user):
        if kind != 'limit' or limits_added >= MAX_LIMITS:
            continue
        text = _clean_line(f'{family} · Limit ({show(today, "date", language)}): {mem_text}',
                           adults, display_names, child_names, surnames, language)
        if add_fact(Fact(text=text, owner=family, period=None, as_of=today,
                         figures=(show(today, 'date', language),), key='limit', signs=(0,), kinds=('date',))):
            limits_added += 1

    # 3. World events (up to 4)
    event_titles: list[str] = []
    events_added = 0
    for event in events_since(db, now - timedelta(days=5)):
        if events_added >= MAX_EVENTS:
            break
        event_date = event.starts_at.date()
        if event.title not in event_titles:
            event_titles.append(event.title)
        text = _clean_line(f'{family} · Event ({show(event_date, "date", language)}): {event.title}',
                           adults, display_names, child_names, surnames, language)
        if add_fact(Fact(text=text, owner=family, period=None, as_of=event_date,
                         figures=(show(event_date, 'date', language),), key='world.event', signs=(0,), kinds=('date',))):
            events_added += 1

    def run_skill_for_scopes(skill_key: str, limit: int | None = None) -> None:
        entry = skills.get(skill_key)
        if entry is None or entry.pack in packs_off:
            return
        added = 0
        for ids, label in scopes:
            if limit is not None and added >= limit:
                break
            ctx = SkillContext(db=db, user=user, member_ids=ids, member_label=label, today=today, language=language)
            try:
                result = entry.execute(ctx, entry.inputs())
            except Exception as exc:  # noqa: BLE001
                record_degraded('mira', 'facts_skill_failed', skill_key, type(exc).__name__)
                continue
            for item in _facts_from_result(result, language, adults, display_names, child_names, surnames, funds_seen):
                if limit is not None and added >= limit:
                    break
                if add_fact(item):
                    added += 1

    if adult_ids:
        # 4. Totals and returns (and summary skills) for family and each adult
        for skill_key in _SUMMARY_SKILLS:
            run_skill_for_scopes(skill_key)

        # 5. SIPs (up to 5)
        run_skill_for_scopes('sips.list', limit=MAX_SIPS)

        # 6. Holdings & movers by size, filling remaining room up to 40
        for skill_key in _HOLDING_SKILLS:
            run_skill_for_scopes(skill_key)

    return FactSheet(
        facts=tuple(facts[:MAX_FACTS]),
        made_at=now,
        version=_sheet_version(db, user),
        funds=tuple(funds_seen),
        members=member_names,
        events=tuple(event_titles),
        houses=_load_amc_houses(db),
        self_owner=self_owner,
        owner_aliases=tuple(owner_aliases),
        child_names=child_names,
        surnames=surnames,
        fund_sectors=_fund_sectors(db, adult_ids, today),
    )


def answer_sheet(db: Session, user: User, sheet: FactSheet, results: Sequence, member_id, language: Lang) -> tuple[FactSheet, tuple[str, ...]]:
    """The sheet for one answer: the figures just worked out come first, then what is known about the same person."""
    members = list(db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id)
                              .order_by(HouseholdMember.created_at, HouseholdMember.id)))
    adults = [m for m in members if m.relationship != Relationship.CHILD]
    display_names = _build_adult_display_names(adults)
    funds = list(sheet.funds)
    own = [fact for result in results for fact in
           _facts_from_result(result, language, adults, display_names, sheet.child_names, sheet.surnames, funds)][:MAX_FACTS]
    owner = display_names.get(UUID(str(member_id))) if member_id else None      # a child has none: nobody else's lines then
    rest = [fact for fact in sheet.facts if fact.text not in {f.text for f in own} and (
        member_id is None or (owner and fact.owner == owner) or fact.key in ('goal', 'limit', 'world.event'))]
    figures = tuple(dict.fromkeys(fig for fact in own for fig, kind in zip(fact.figures, fact.kinds) if kind != 'date'))
    return replace(sheet, facts=tuple([*own, *rest][:MAX_FACTS]), funds=tuple(funds)), figures


def warm_sheet(user_id: UUID) -> None:
    """Runs after the page got its answer, so that the first question does not wait for the sheet."""
    from app.db.session import SessionLocal
    from app.services.mira.skill_prompt import approved_model
    try:
        with SessionLocal() as db:
            user = db.get(User, user_id)
            if user is not None and all(approved_model(db, user_id)):
                sheet_for(db, user)
    except Exception as error:
        record_degraded('mira', 'talk_sheet_failed', 'facts', type(error).__name__)


_sheets: OrderedDict[UUID, FactSheet] = OrderedDict()
_sheets_lock = threading.Lock()


def sheet_for(db: Session, user: User) -> FactSheet:
    """The sheet of this person, made again only when something behind it changed. Kept in memory, never on disk."""
    with _sheets_lock:
        kept = _sheets.get(user.id)
    if kept is None or not fresh(db, user, kept):
        kept = facts_at_login(db, user)
    with _sheets_lock:
        _sheets[user.id] = kept
        _sheets.move_to_end(user.id)
        while len(_sheets) > 50:
            _sheets.popitem(last=False)
    return kept
