"""Explain why Unifolio's total differs from another app's holdings table (screen j6)."""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID

from sqlalchemy import select

from app.models.enums import PlanType, Relationship, SchemePlanType
from app.models.journal import JournalNote
from app.models.mira import MiraJob, MiraJobStep, MiraPreference
from app.models.reference import NavHistory, Scheme
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import compute_holdings
from app.services.mira import sheet
from app.services.mira.errors import MiraError
from app.services.mira.jobs import store
from app.services.mira.jobs.recipe import Context as JobContext
from app.services.mira.money_text import day, rupees
from app.services.mira.picture_rows import _parse_amount
from app.services.mira.schemas import FigureBlock, MissingBlock, Row, RowsBlock, SentenceBlock, WideSheet
from app.services.mira.skills.shared import line
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.doing import TEXTS

_TWO_PLACES = Decimal('0.01')
_STRIP_PLAN_RE = re.compile(r'\b(?:direct|regular|plan|growth|idcw|dividend|option|fund)\b', re.IGNORECASE)
_NON_ALNUM_RE = re.compile(r'[^a-z0-9]+')


@dataclass(frozen=True)
class Line:
    fund: str
    value: Decimal
    units: Decimal | None = None
    nav: Decimal | None = None
    as_of: date | None = None
    plan_type: str | None = None


@dataclass(frozen=True)
class Cause:
    amount: Decimal
    why: str


def _norm_name(name: str) -> str:
    stripped = _STRIP_PLAN_RE.sub(' ', name.lower())
    return _NON_ALNUM_RE.sub(' ', stripped).strip()


def _q(value: Decimal) -> Decimal:
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def _stored_nav(db, scheme_id: UUID, on: date):
    """(date, price) from our own table. The dashboard's reader may ask a website, which Mira never does."""
    return db.execute(select(NavHistory.date, NavHistory.nav).where(NavHistory.scheme_id == scheme_id, NavHistory.date <= on)
                      .order_by(NavHistory.date.desc()).limit(1)).first()


def _sibling_regular_nav(db, scheme_id: UUID, target_date: date) -> Decimal | None:
    scheme = db.get(Scheme, scheme_id)
    if scheme is None:
        return None
    query = select(Scheme).where(Scheme.id != scheme.id, Scheme.plan_type == SchemePlanType.REGULAR)
    if scheme.family_key:
        query = query.where(Scheme.family_key == scheme.family_key)
    elif scheme.base_name:
        query = query.where(Scheme.amc_name == scheme.amc_name, Scheme.base_name == scheme.base_name)
    else:
        return None
    sibling = db.scalar(query.limit(1))
    if sibling is None:
        return None
    nav_row = _stored_nav(db, sibling.id, target_date)
    return Decimal(nav_row[1]) if nav_row is not None else None


def _member_ids_for(ctx) -> list[UUID]:
    adults = list(ctx.db.scalars(select(HouseholdMember.id).where(
        HouseholdMember.user_id == ctx.user.id, HouseholdMember.relationship.is_distinct_from(Relationship.CHILD))))
    asked = getattr(ctx, 'member_ids', None)
    if not asked:
        return adults
    chosen = [mid for mid in adults if mid in set(asked)]
    if not chosen:
        error = MiraError('not_found', ctx.language)
        error.reason = 'guard.child'
        raise error
    return chosen


def _plan_and_option(name: str, plan_type) -> str:
    lowered = name.lower()
    plan = 'regular' if 'regular' in lowered or plan_type == PlanType.REGULAR else 'direct'
    return f"{plan} {'idcw' if re.search(r'idcw|dividend', lowered) else 'growth'}"


def _key(name: str, plan_type, split: set[str]) -> str:
    norm = _norm_name(name)
    return f'{norm} {_plan_and_option(name, plan_type)}' if norm in split else norm


def _several_plans(active, other: list[Line]) -> tuple[set[str], set[str]]:
    """Names held in more than one plan: kept apart if the other app names the plan, else not explained."""
    schemes: dict[str, set[str]] = {}
    for h in active:
        schemes.setdefault(_norm_name(h.scheme_name), set()).add(str(h.scheme_id))
    several = {norm for norm, ids in schemes.items() if len(ids) > 1}
    unnamed = {_norm_name(ln.fund) for ln in other if not re.search(r'direct|regular', ln.fund, re.I)}
    return several - unnamed, several & unnamed


def _read_number(text: str) -> Decimal | None:
    # The saved table is an ordinary note, so the person may have typed "₹10,000" in it.
    value, _, unclear = _parse_amount(text)
    return None if unclear else value


def explain_gap(ctx, other: list[Line]) -> list[Cause]:
    """Decompose (Unifolio total - other total) into ordered causes that add up to the paisa."""
    member_ids = _member_ids_for(ctx)
    holdings = asyncio.run(compute_holdings(ctx.db, member_ids, allow_stale_today=True, stored_only=True))
    active = [h for h in holdings if not h.nav_unavailable and h.current_value is not None]

    unifolio_total = _q(sum((Decimal(h.current_value) for h in active), Decimal('0')))
    other_total = _q(sum((Decimal(ln.value) for ln in other), Decimal('0')))
    total_gap = _q(unifolio_total - other_total)

    split, mixed = _several_plans(active, other)
    other_by_norm: dict[str, Line] = {}
    for ln in other:
        key = _key(ln.fund, None, split)
        existing = other_by_norm.get(key)
        if existing is None:
            other_by_norm[key] = ln
        else:
            combined_units = (
                (existing.units + ln.units)
                if existing.units is not None and ln.units is not None
                else (existing.units if existing.units is not None else ln.units)
            )
            other_by_norm[key] = Line(
                fund=existing.fund,
                value=_q(existing.value + ln.value),
                units=combined_units,
                nav=existing.nav or ln.nav,
                as_of=existing.as_of or ln.as_of,
                plan_type=existing.plan_type or ln.plan_type,
            )

    grouped_active: dict[str, dict] = {}
    for h in active:
        key = _key(h.scheme_name, h.plan_type, split)
        entry = grouped_active.get(key)
        if entry is None:
            grouped_active[key] = {
                'scheme_id': h.scheme_id,
                'scheme_name': h.scheme_name,
                'plan_type': h.plan_type,
                'current_value': Decimal(h.current_value),
                'units_held': Decimal(h.units_held),
                'current_nav': Decimal(h.current_nav),
                'current_nav_date': h.current_nav_date,
            }
        else:
            entry['current_value'] += Decimal(h.current_value)
            entry['units_held'] += Decimal(h.units_held)

    missing_causes: list[Cause] = []
    plan_causes: list[Cause] = []
    date_causes: list[Cause] = []
    units_causes: list[Cause] = []

    for key, h in grouped_active.items():
        match = other_by_norm.get(key)
        u_val = _q(h['current_value'])
        if match is None:
            missing_causes.append(Cause(u_val, line(ctx, TEXTS, 'gap.fund_missing', fund=h['scheme_name'])))
            continue

        if key in mixed:
            continue  # two plans under one name on the other side: their difference stays unexplained, and is said

        u_units = h['units_held']
        u_nav = h['current_nav']
        u_date = h['current_nav_date']
        used_nav = u_nav

        # 2. Regular against direct price
        is_regular_other = (
            match.plan_type == 'regular'
            or ('regular' in match.fund.lower() and h['plan_type'] == PlanType.DIRECT)
        )
        if is_regular_other and h['plan_type'] == PlanType.DIRECT and u_date is not None:
            reg_nav = _sibling_regular_nav(ctx.db, UUID(h['scheme_id']), match.as_of or u_date)
            if reg_nav is None and match.nav is not None and match.as_of in (None, u_date):
                reg_nav = Decimal(match.nav)
            if reg_nav is not None and reg_nav != u_nav:
                # Compare against same-date direct NAV if date also differs, else u_nav
                base_direct_nav = u_nav
                if match.as_of is not None and match.as_of < u_date:
                    older_direct = _stored_nav(ctx.db, UUID(h['scheme_id']), match.as_of)
                    if older_direct is not None:
                        base_direct_nav = Decimal(older_direct[1])
                plan_amt = _q((base_direct_nav - reg_nav) * u_units)
                if plan_amt != Decimal('0.00'):
                    plan_causes.append(Cause(plan_amt, line(ctx, TEXTS, 'gap.plan', fund=h['scheme_name'])))
                    used_nav = reg_nav

        # 3. Older price date
        if match.as_of is not None and u_date is not None and match.as_of < u_date:
            older_direct = _stored_nav(ctx.db, UUID(h['scheme_id']), match.as_of)
            old_nav = Decimal(older_direct[1]) if older_direct is not None else (Decimal(match.nav) if match.nav is not None else None)
            if old_nav is not None and old_nav != u_nav:
                date_amt = _q((u_nav - old_nav) * u_units)
                if date_amt != Decimal('0.00'):
                    date_causes.append(Cause(date_amt, line(ctx, TEXTS, 'gap.date', date=day(match.as_of, ctx.language))))
                    if used_nav == u_nav:
                        used_nav = old_nav

        # 4. Units differ
        if match.units is not None:
            o_units = Decimal(match.units)
            if o_units != u_units:
                diff_units = u_units - o_units
                eff_nav = Decimal(match.nav) if match.nav is not None else used_nav
                units_amt = _q(diff_units * eff_nav)
                if units_amt != Decimal('0.00'):
                    units_causes.append(
                        Cause(units_amt, line(ctx, TEXTS, 'gap.units', fund=h['scheme_name'], units=str(abs(diff_units))))
                    )

    explained = _q(sum((c.amount for c in (missing_causes + plan_causes + date_causes + units_causes)), Decimal('0')))
    unexplained = _q(total_gap - explained)
    unknown_causes = [Cause(unexplained, line(ctx, TEXTS, 'gap.unknown'))] if unexplained != Decimal('0.00') else []
    return missing_causes + plan_causes + date_causes + units_causes + unknown_causes


def _cell_text(cell: dict) -> str:
    parts: list[str] = []
    for block in cell.get('content', []):
        for inline in block.get('content', []):
            if inline.get('type') == 'text' and inline.get('text'):
                parts.append(str(inline['text']))
    return ''.join(parts).strip()


def _lines_from_note(note: JournalNote) -> list[Line]:
    out: list[Line] = []
    for node in (note.body_json or {}).get('content', []):
        if node.get('type') != 'table':
            continue
        for row in node.get('content', []):
            cells = row.get('content', [])
            if not cells or all(c.get('type') == 'tableHeader' for c in cells):
                continue
            fund = _cell_text(cells[0]) if len(cells) > 0 else ''
            units_txt = _cell_text(cells[1]) if len(cells) > 1 else ''
            value_txt = _cell_text(cells[2]) if len(cells) > 2 else ''
            if fund.lower() in ('total', 'grand total', 'कुल') or fund.lower().startswith('total '):
                continue
            value = _read_number(value_txt) if value_txt else None
            if value is None:
                continue
            out.append(Line(
                fund=fund,
                value=value,
                units=_read_number(units_txt) if units_txt else None,
            ))
    return out


@sheet('compare')
def compare_sheet(db, user, id: str | None = None, month: str | None = None, member_id: str | None = None) -> WideSheet:
    pref = db.get(MiraPreference, user.id)
    lang = pref.language if pref else 'en'
    ctx = JobContext(db=db, user=user, language=lang)
    if member_id is not None:
        ctx.member_ids = [UUID(str(member_id))]  # type: ignore[attr-defined]

    other: list[Line] = []
    if id is None:
        # The button on the job card carries no number of its job: it means the newest picture.
        candidates = list(db.scalars(select(MiraJob.id).where(
            MiraJob.user_id == user.id, MiraJob.kind == 'holdings', MiraJob.status.in_(('needs', 'ready', 'done')),
        ).order_by(MiraJob.created_at.desc(), MiraJob.id)))
        for candidate in candidates:
            try:
                return compare_sheet(db, user, id=str(candidate), month=month, member_id=member_id)
            except MiraError as error:
                if error.code != 'not_found':
                    raise
        raise MiraError('not_found', lang)
    if id:
        job_row = store.owned(db, user, id)
        if job_row.status == 'done':
            step = db.scalar(select(MiraJobStep).where(
                MiraJobStep.job_id == job_row.id,
                MiraJobStep.target_kind == 'journal_note',
                MiraJobStep.undone_at.is_(None),
            ).order_by(MiraJobStep.step_no.desc()).limit(1))
            if step is not None:
                note_row = db.scalar(select(JournalNote).where(
                    JournalNote.id == UUID(step.target_id),
                    JournalNote.user_id == user.id,
                    JournalNote.deleted_at.is_(None),
                ))
                if note_row is not None:
                    other = _lines_from_note(note_row)
        elif job_row.status in ('needs', 'ready') and job_row.preview_encrypted:
            payload = store.unseal(job_row.preview_encrypted)
            for row in payload.get('preview', {}).get('draft', {}).get('rows', []):
                if row.get('is_total') or row.get('value') is None:
                    continue
                other.append(Line(
                    fund=str(row.get('fund') or ''),
                    value=Decimal(str(row['value'])),
                    units=Decimal(str(row['units'])) if row.get('units') else None,
                ))

    if not other:
        raise MiraError('not_found', lang)
    member_ids = _member_ids_for(ctx)
    holdings = asyncio.run(compute_holdings(ctx.db, member_ids, allow_stale_today=True, stored_only=True))
    active = [h for h in holdings if not h.nav_unavailable and h.current_value is not None]
    unifolio_total = _q(sum((Decimal(h.current_value) for h in active), Decimal('0')))
    other_total = _q(sum((Decimal(ln.value) for ln in other), Decimal('0')))
    total_gap = _q(unifolio_total - other_total)

    causes = explain_gap(ctx, other)
    unknown_label = line(ctx, TEXTS, 'gap.unknown')
    reason_rows = [
        Row(
            label=f'{rupees(c.amount)}: {c.why}',
            mark='q' if c.why == unknown_label else 'ok',
            mark_text=str(idx),
            tone='up' if c.amount > 0 else 'down' if c.amount < 0 else 'plain',
        )
        for idx, c in enumerate(causes, start=1)
    ]
    note = COMMON['check.likely'][lang][0]
    not_stored = line(ctx, TEXTS, 'picture.not_stored')
    title = line(ctx, TEXTS, 'compare.title')
    ours_label = line(ctx, TEXTS, 'compare.ours')
    theirs_label = line(ctx, TEXTS, 'compare.theirs')
    diff_label = line(ctx, TEXTS, 'compare.difference')
    left_totals = [
        Row(label=theirs_label, value=rupees(other_total)),
        Row(label=ours_label, value=rupees(unifolio_total)),
    ]
    gap_tone = 'up' if total_gap > 0 else 'down' if total_gap < 0 else 'plain'
    unexplained_causes = [c for c in causes if c.why == unknown_label]
    missing_title = f'{rupees(unexplained_causes[0].amount)}: {unknown_label}' if unexplained_causes else diff_label

    return WideSheet(
        sheet='compare',
        id=id or 'compare',
        title=title,
        subtitle=note,
        left=[
            RowsBlock(type='rows', style='cards', plain=f'{theirs_label} {rupees(other_total)}; {ours_label} {rupees(unifolio_total)}', rows=left_totals),
            SentenceBlock(type='sentence', plain=not_stored, text=not_stored, small=True),
        ],
        right=[
            FigureBlock(type='figure', value=rupees(abs(total_gap)), tone=gap_tone, caption=diff_label, plain=f'{diff_label} {rupees(total_gap)}'),
            RowsBlock(type='rows', style='checks', plain='; '.join(r.label for r in reason_rows), rows=reason_rows),
            MissingBlock(type='missing', title=missing_title, text=note, plain=f'{missing_title} {note}'),
        ],
    )
