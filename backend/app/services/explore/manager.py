"""Fund manager tenure and track records from stored reference data."""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import BenchmarkReturnType
from app.models.reference import BenchmarkIndexHistory, NavHistory, Scheme, SchemeFacts, SchemeFundManager
from app.services.analytics.scheme_universe import canonical_category
from app.services.explore.benchmarks import benchmark_for
from app.services.fund_page.returns import _index_return, _return_pct
from app.services.fund_page.schemas import FundModel, Unavailable, plain
from app.services.fund_page.summary import _latest_cached_on_or_before, _scheme_variants

MANAGER_STALE_DAYS = 95
NAV_TOLERANCE_DAYS = 7


class Benchmark(FundModel):
    key: str | None


class TrackRecord(FundModel):
    scheme_id: UUID
    name: str
    category: str
    category_label: str
    is_this_fund: bool
    managing_since: date | None
    tenure_years: str | None
    window_start: date | None = None
    window_end: date | None = None
    window_clipped: bool = False
    fund_return_pct: str | None = None
    benchmark_return_pct: str | None = None
    excess_pts: str | None = None
    benchmark: Benchmark
    reason: str | None = None


class Manager(FundModel):
    name: str
    role: str | None
    managing_since: date | None
    tenure_years: str | None
    total_experience: None = None
    total_experience_reason: Literal['not_in_factsheets'] = 'not_in_factsheets'
    qualifications: str | None
    qualifications_reason: Literal['not_in_factsheet', 'no_source'] | None
    qualifications_as_of: date | None
    other_funds_count: int
    track_record: list[TrackRecord]


class ManagerSection(FundModel):
    status: Literal['ready'] = 'ready'
    scheme_id: UUID
    as_of: date
    computed_at: datetime
    reference_period: date
    source: Literal['factsheet'] = 'factsheet'
    managers: list[Manager]


def normalise_manager_name(name: str) -> str:
    tokens = ''.join(c if c.isalnum() else ' ' for c in name.casefold()).split()
    if tokens and tokens[0] in {'mr', 'mrs', 'ms', 'dr', 'shri', 'smt'}:
        tokens = tokens[1:]
    return ' '.join(tokens)


def _tenure(since: date | None, today: date) -> str | None:
    if since is None:
        return None
    return plain(
        max(Decimal((today - since).days), Decimal('0')) / Decimal('365.25'), 1,
    )


def _family(scheme: Scheme) -> str | UUID:
    return scheme.family_key if scheme.family_key is not None else scheme.id


def _variants(db: Session, scheme: Scheme) -> list[Scheme]:
    return [db.get(Scheme, UUID(v.scheme_id)) for v in _scheme_variants(db, scheme)]


def _periods(db: Session, ids: list[UUID]) -> dict[UUID, date]:
    if not ids:
        return {}
    return dict(db.execute(select(SchemeFundManager.scheme_id, func.max(SchemeFundManager.reference_period))
                           .where(SchemeFundManager.scheme_id.in_(ids))
                           .group_by(SchemeFundManager.scheme_id)).all())


def _nav_choice(db: Session, variants: list[Scheme], today: date) -> Scheme | None:
    return next((s for s in variants if s.option_kind == 'growth'
                 and _latest_cached_on_or_before(db, s.id, today) is not None), None)


def _facts(db: Session, scheme: Scheme) -> SchemeFacts | None:
    own = db.get(SchemeFacts, scheme.id)
    if own is not None:
        return own
    ids = [s.id for s in _variants(db, scheme)]
    return db.scalars(select(SchemeFacts).where(SchemeFacts.scheme_id.in_(ids),
                     SchemeFacts.extraction_status == 'extracted').order_by(SchemeFacts.scheme_id).limit(1)).first()


def _track(db: Session, scheme: Scheme, nav: Scheme | None, since: date | None,
           today: date, *, is_this_fund: bool) -> TrackRecord:
    category = canonical_category(scheme.sebi_category)
    benchmark = benchmark_for(category)
    key = benchmark.index_name if benchmark else None
    row = TrackRecord(scheme_id=scheme.id, name=scheme.base_name or scheme.name,
                      category=category, category_label=category.rsplit(' - ', 1)[-1].removesuffix(' Fund'),
                      is_this_fund=is_this_fund, managing_since=since, tenure_years=_tenure(since, today),
                      benchmark=Benchmark(key=key))
    if since is None:
        row.reason = 'since_unknown'
        return row
    if since > today:
        row.reason = 'tenure_not_started'
        return row
    end = _latest_cached_on_or_before(db, nav.id, today) if nav is not None else None
    if end is None:
        row.reason = 'no_price_history'
        return row
    start = _latest_cached_on_or_before(db, nav.id, since)
    # a window never starts before the manager's appointment (FIX-BE B5).
    if start is None or (since - start.date).days > NAV_TOLERANCE_DAYS:
        start = db.scalars(select(NavHistory).where(NavHistory.scheme_id == nav.id,
                           NavHistory.date >= since,
                           NavHistory.date <= today).order_by(NavHistory.date).limit(1)).first()
        row.window_clipped = True
    if start is None:
        row.reason = 'no_price_history'
        return row
    row.window_start, row.window_end = start.date, end.date
    if (end.date - start.date).days < 365:
        row.reason = 'tenure_under_1_year'
        return row
    row.fund_return_pct = _return_pct((start.date, start.nav), (end.date, end.nav), annualised=True)
    if key is None:
        row.reason = 'no_category_benchmark'
        return row
    value = _index_return(db, key, start.date, end.date, annualised=True)
    if value is None:
        row.reason = 'benchmark_history_short'
        return row
    latest = db.scalar(select(func.max(BenchmarkIndexHistory.date)).where(
        BenchmarkIndexHistory.index_name == key, BenchmarkIndexHistory.return_type == BenchmarkReturnType.TRI,
        BenchmarkIndexHistory.date <= end.date))
    if latest is not None and (end.date - latest).days > NAV_TOLERANCE_DAYS:
        row.reason = 'benchmark_stale'
        return row
    row.benchmark_return_pct = value
    if row.fund_return_pct is not None:
        row.excess_pts = plain(Decimal(row.fund_return_pct) - Decimal(value), 4)
    return row


def _others(db: Session, manager: SchemeFundManager, page: Scheme, period: date,
            today: date, limit: int) -> tuple[list[TrackRecord], int]:
    name = normalise_manager_name(manager.manager_name)
    tokens = name.split()
    token = ''.join(c for c in tokens[-1] if c.isalpha()) if tokens else ''
    if not token:
        return [], 0
    candidates = db.execute(select(SchemeFundManager, Scheme).join(Scheme, Scheme.id == SchemeFundManager.scheme_id)
                            .where(Scheme.is_active.is_(True), SchemeFundManager.manager_name.ilike(f'%{token}%'))).all()
    latest = _periods(db, list({s.id for _, s in candidates}))
    families: dict[str | UUID, list[tuple[SchemeFundManager, Scheme]]] = {}
    for row, scheme in candidates:
        newest = latest[scheme.id]
        if (normalise_manager_name(row.manager_name) == name and row.reference_period == newest
                and (period - newest).days <= MANAGER_STALE_DAYS and _family(scheme) != _family(page)):
            families.setdefault(_family(scheme), []).append((row, scheme))
    result = []
    for rows in families.values():
        variants = _variants(db, rows[0][1])
        nav = _nav_choice(db, variants, today)
        representative = nav or variants[0]
        starts = [row.managing_since for row, _ in rows if row.managing_since is not None]
        result.append((representative, nav, min(starts) if starts else None))
    result.sort(key=lambda r: (r[2] is None, r[2] or date.max, r[0].base_name or r[0].name, str(r[0].id)))
    return ([_track(db, representative, nav, since, today, is_this_fund=False)
             for representative, nav, since in result[:limit]], len(result))


def manager_section(db: Session, scheme_id: UUID, *, now: datetime | None = None) -> ManagerSection | Unavailable:
    now = now if now is not None else datetime.now(timezone.utc)
    page = db.get(Scheme, scheme_id)
    if page is None:
        raise HTTPException(404, 'Scheme not found.')
    variants = _variants(db, page)
    periods = _periods(db, list({page.id, *(s.id for s in variants)}))
    source = page
    if page.id not in periods:
        choices = [s for s in variants if s.id in periods]
        if not choices:
            return Unavailable(reason='no_manager_data')
        source = min(choices, key=lambda s: (-periods[s.id].toordinal(), str(s.id)))
    period = periods[source.id]
    rows = db.scalars(select(SchemeFundManager).where(SchemeFundManager.scheme_id == source.id,
                      SchemeFundManager.reference_period == period)
                      .order_by(SchemeFundManager.sequence_order, SchemeFundManager.manager_name)).all()
    facts = _facts(db, source)
    nav = page if page.option_kind == 'growth' else _nav_choice(
        db, [s for s in variants if s.plan_type == page.plan_type], now.date())
    managers = []
    for row in rows:
        qualification = None
        reason = 'no_source'
        if facts is not None and facts.extraction_status == 'extracted':
            reason = 'not_in_factsheet'
            for entry in facts.manager_quals or []:
                if normalise_manager_name(entry['name']) == normalise_manager_name(row.manager_name):
                    qualification = entry.get('qualifications')
                    reason = None if qualification is not None else 'not_in_factsheet'
                    break
        others, count = _others(db, row, page, period, now.date(), limit=7)
        managers.append(Manager(
            name=row.manager_name, role=row.role, managing_since=row.managing_since,
            tenure_years=_tenure(row.managing_since, now.date()), qualifications=qualification,
            qualifications_reason=reason, qualifications_as_of=facts.as_of if qualification is not None else None,
            other_funds_count=count, track_record=[
                _track(db, page, nav, row.managing_since, now.date(), is_this_fund=True), *others],
        ))
    return ManagerSection(scheme_id=scheme_id, as_of=now.date(), computed_at=now,
                          reference_period=period, managers=managers)
