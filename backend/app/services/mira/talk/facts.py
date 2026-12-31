"""Fact sheet builder and freshness check for Mira free conversation."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import Relationship
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraGoalProfile
from app.models.reference import NavHistory
from app.models.user import HouseholdMember, User
from app.services.admin.degraded import record_degraded
from app.services.mira.compose import all_figures, result_sentences
from app.services.mira.dates import today_ist
from app.services.mira.goals import list_goals
from app.services.mira.memory import confirmed_memory_texts
from app.services.mira.money_text import show
from app.services.mira.redact import redact
from app.services.mira.registry import all_skills
from app.services.mira.schemas import Lang
from app.services.mira.skills.base import Figure, SkillContext, SkillResult
from app.services.mira.status import load_status
from app.services.mira.world.events import events_since
from app.services.settings import get_setting

MAX_FACTS = 40
MAX_LINE_LENGTH = 160

_SHEET_SKILLS = (
    'portfolio.total_value',
    'portfolio.change_explained',
    'portfolio.returns',
    'portfolio.allocation',
    'portfolio.holdings',
    'portfolio.movers',
    'overlap.sector',
    'sips.list',
    'tax.allowance_left',
)


@dataclass(frozen=True)
class Fact:
    text: str
    owner: str
    period: str | None
    as_of: date | None
    figures: tuple[str, ...]
    key: str


@dataclass(frozen=True)
class FactSheet:
    facts: tuple[Fact, ...]
    made_at: datetime
    version: str
    funds: tuple[str, ...] = ()
    members: tuple[str, ...] = ()
    events: tuple[str, ...] = ()


def _first_name(name: str) -> str:
    parts = name.strip().split()
    return parts[0] if parts else name.strip()


def _family_label(language: Lang) -> str:
    return 'आपका परिवार' if language == 'hi' else 'your family'


def _anonymise_owner(text: str, adults: list[HouseholdMember]) -> str:
    result = text
    for member in adults:
        first = _first_name(member.name)
        if member.name and first and member.name != first:
            result = result.replace(member.name, first)
    return result


def _clean_line(text: str, adults: list[HouseholdMember]) -> str:
    cleaned = redact(_anonymise_owner(text.replace('**', ''), adults))
    if len(cleaned) <= MAX_LINE_LENGTH:
        return cleaned
    return cleaned[: MAX_LINE_LENGTH - 1].rstrip() + '…'


def _owner_first(owner: str, adults: list[HouseholdMember]) -> str:
    for member in adults:
        if owner == member.name:
            return _first_name(member.name)
    return owner


def _figure_strings(figures: tuple[Figure, ...], language: Lang) -> tuple[str, ...]:
    items: list[str] = []
    for fig in figures:
        if fig.unit in ('inr', 'pct', 'units', 'count', 'date'):
            rendered = show(fig.value, fig.unit, language)
            if rendered not in items:
                items.append(rendered)
    return tuple(items)


def _facts_from_result(
    result: SkillResult,
    language: Lang,
    adults: list[HouseholdMember],
    funds_seen: list[str],
) -> list[Fact]:
    facts: list[Fact] = []
    all_figs = all_figures(result)
    dates = sorted(result.data_dates.values())
    default_as_of = dates[-1] if dates else next((f.as_of for f in all_figs if f.as_of is not None), None)

    for sentence in result_sentences(result, language):
        text = _clean_line(sentence, adults)
        matched_figs = tuple(
            s for s in _figure_strings(result.figures, language) if s in text
        )
        owner = _owner_first(result.figures[0].owner, adults) if result.figures else _family_label(language)
        period = next((f.period for f in result.figures if f.period), None)
        as_of = next((f.as_of for f in result.figures if f.as_of), default_as_of)
        facts.append(Fact(text=text, owner=owner, period=period, as_of=as_of, figures=matched_figs, key=result.formula))

    for group in result.rows.values():
        for row in group:
            row_figs = tuple(row.values())
            name_fig = row.get('name')
            if name_fig is not None and isinstance(name_fig.value, str):
                if result.formula in ('portfolio.holdings', 'portfolio.movers', 'sips.list'):
                    if name_fig.value not in funds_seen:
                        funds_seen.append(name_fig.value)
            owner = _owner_first(row_figs[0].owner, adults) if row_figs else _family_label(language)
            period = next((f.period for f in row_figs if f.period), None)
            as_of = next((f.as_of for f in row_figs if f.as_of), default_as_of)
            val_strs = [show(f.value, f.unit, language) for f in row_figs if f.unit != 'text']
            if not val_strs:
                continue
            label = str(name_fig.value) if name_fig is not None else owner
            if name_fig is not None:
                label = _anonymise_owner(label, adults)
            date_part = f' ({show(as_of, "date", language)})' if as_of else ''
            period_part = f' {period}' if period else ''
            suffix = f': {", ".join(val_strs)}{period_part}{date_part}'
            prefix = f'{owner} · '
            max_label = MAX_LINE_LENGTH - len(prefix) - len(suffix)
            if max_label < 8:
                continue
            if len(label) > max_label:
                label = label[: max_label - 1].rstrip() + '…'
            text = _clean_line(f'{prefix}{label}{suffix}', adults)
            matched_figs = tuple(s for s in _figure_strings(row_figs, language) if s in text)
            facts.append(Fact(text=text, owner=owner, period=period, as_of=as_of, figures=matched_figs, key=result.formula))
    return facts


def _sheet_version(db: Session, user: User) -> str:
    nav_max = db.scalar(
        select(func.max(NavHistory.date))
        .join(Folio, Folio.scheme_id == NavHistory.scheme_id)
        .join(HouseholdMember, HouseholdMember.id == Folio.household_member_id)
        .where(HouseholdMember.user_id == user.id, HouseholdMember.relationship != Relationship.CHILD)
    )
    imp_row = db.execute(
        select(func.max(Import.confirmed_at), func.max(Import.uploaded_at), func.count(Import.id))
        .join(HouseholdMember, HouseholdMember.id == Import.household_member_id)
        .where(HouseholdMember.user_id == user.id)
    ).one()
    goal_row = db.execute(
        select(func.max(MiraGoalProfile.updated_at), func.count(MiraGoalProfile.id))
        .where(MiraGoalProfile.user_id == user.id)
    ).one()
    return '|'.join(str(part or '') for part in (nav_max, imp_row[0], imp_row[1], imp_row[2], goal_row[0], goal_row[1]))


def fresh(db: Session, user: User, sheet: FactSheet) -> bool:
    """Return True when no newer price, import or goal change has arrived since `sheet` was built."""
    return sheet.version == _sheet_version(db, user)


def facts_at_login(db: Session, user: User) -> FactSheet:
    """Build a bounded FactSheet (<= 40 lines, <= 160 chars each) from stored data only."""
    status = load_status(db, user)
    language: Lang = status.language
    today = today_ist()
    now = datetime.now(timezone.utc)

    adults = [
        member
        for member in db.scalars(
            select(HouseholdMember)
            .where(HouseholdMember.user_id == user.id)
            .order_by(HouseholdMember.created_at, HouseholdMember.id)
        ).all()
        if member.relationship != Relationship.CHILD
    ]
    adult_ids = [member.id for member in adults]
    member_names = tuple(dict.fromkeys(_first_name(m.name) for m in adults if m.name))

    skills = {entry.key: entry for entry in all_skills()}
    packs_off = set(get_setting(db, 'mira.packs_off', []))

    scopes: list[tuple[list, str]] = []
    if len(adults) > 1:
        scopes.append((adult_ids, _family_label(language)))
    for member in adults:
        scopes.append(([member.id], _first_name(member.name)))

    facts: list[Fact] = []
    funds_seen: list[str] = []
    seen_texts: set[str] = set()

    def add_fact(item: Fact) -> None:
        if len(facts) >= MAX_FACTS or not item.text or item.text in seen_texts:
            return
        seen_texts.add(item.text)
        facts.append(item)

    if adult_ids:
        for skill_key in _SHEET_SKILLS:
            entry = skills.get(skill_key)
            if entry is None or entry.pack in packs_off:
                continue
            for ids, label in scopes:
                ctx = SkillContext(db=db, user=user, member_ids=ids, member_label=label, today=today, language=language)
                try:
                    result = entry.execute(ctx, entry.inputs())
                except Exception as exc:  # noqa: BLE001
                    record_degraded('mira', 'facts_skill_failed', skill_key, type(exc).__name__)
                    continue
                for item in _facts_from_result(result, language, adults, funds_seen):
                    add_fact(item)

    family = _family_label(language)
    for goal in list_goals(db, user):
        if not goal.on:
            continue
        figs: list[str] = []
        parts: list[str] = [_anonymise_owner(goal.name, adults)]
        if goal.amount_today is not None:
            amt = show(Decimal(goal.amount_today), 'inr', language)
            parts.append(amt)
            figs.append(amt)
        if goal.target_date is not None:
            dt_str = show(goal.target_date, 'date', language)
            parts.append(dt_str)
            figs.append(dt_str)
        text = _clean_line(f'{family} · Goal: {" · ".join(parts)}', adults)
        target_dt = date.fromisoformat(goal.target_date) if goal.target_date else None
        add_fact(Fact(text=text, owner=family, period=None, as_of=target_dt, figures=tuple(figs), key='goal'))

    for kind, mem_text in confirmed_memory_texts(db, user):
        if kind != 'limit':
            continue
        text = _clean_line(f'{family} · Limit: {mem_text}', adults)
        add_fact(Fact(text=text, owner=family, period=None, as_of=today, figures=(), key='limit'))

    event_titles: list[str] = []
    for event in events_since(db, now - timedelta(days=5)):
        event_date = event.starts_at.date()
        if event.title not in event_titles:
            event_titles.append(event.title)
        text = _clean_line(f'{family} · Event ({show(event_date, "date", language)}): {event.title}', adults)
        add_fact(Fact(text=text, owner=family, period=None, as_of=event_date,
                      figures=(show(event_date, 'date', language),), key='world.event'))

    return FactSheet(
        facts=tuple(facts[:MAX_FACTS]),
        made_at=now,
        version=_sheet_version(db, user),
        funds=tuple(funds_seen),
        members=member_names,
        events=tuple(event_titles),
    )
