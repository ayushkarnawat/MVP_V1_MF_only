"""Read-only input diagnostics and monthly scorer run reports."""
from calendar import monthrange
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal
from statistics import median
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeHolding, SchemeHoldingHistory
from app.services.analytics.scorer_v2.inputs import SeriesBundle
from app.services.analytics.scorer_v2.persist import WriteSummary
from app.services.analytics.scorer_v2.pipeline import FundResult
from app.services.analytics.scorer_v2.universe import PeerGroup, SchemeRef

# Owner's Phase 0 counts, decisions section 13.1, before history repair/deduplication.
PHASE_ZERO = {
    'Large Cap Fund': (24, 24), 'Large & Mid Cap Fund': (23, 23),
    'Mid Cap Fund': (19, 19), 'Small Cap Fund': (18, 17), 'Multi Cap Fund': (7, 8),
    'Flexi Cap Fund': (23, 23), 'Focused Fund': (16, 16), 'ELSS': (30, 30),
    'Value Fund': (12, 13), 'Contra Fund': (3, 3), 'Dividend Yield Fund': (4, 4),
}


def default_as_of(now: datetime) -> date:
    return now.astimezone(ZoneInfo('Asia/Kolkata')).date().replace(day=1) - timedelta(days=1)


def month_end(value: str) -> date:
    day = date.fromisoformat(value)
    if day.day != monthrange(day.year, day.month)[1]:
        raise ValueError('as-of must be a month-end')
    return day


def last_three(as_of: date) -> list[date]:
    months = []
    for _ in range(3):
        months.append(as_of)
        as_of = as_of.replace(day=1) - timedelta(days=1)
    return months


def diagnostic_group(group: PeerGroup) -> PeerGroup:
    """The universe clears small pools; recover their IDs for input counts only."""
    known = {ref.scheme_id for ref in group.full + group.provisional}
    extra = [SchemeRef(identity, None, group.plan_type, 0) for identity, reason in group.not_scored.items()
             if identity not in known and reason.removeprefix('not_scored.') != 'plan_unknown']
    return replace(group, full=group.full + extra)


def no_holdings(db: Session, group: PeerGroup, as_of: date) -> set[UUID]:
    identities = {ref.scheme_id for ref in group.full + group.provisional}
    month = as_of.replace(day=1)
    present = set(db.scalars(select(SchemeHoldingHistory.scheme_id).where(
        SchemeHoldingHistory.scheme_id.in_(identities), SchemeHoldingHistory.month == month)))
    present.update(db.scalars(select(DisclosureBatch.scheme_id).where(
        DisclosureBatch.scheme_id.in_(identities), DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.as_of_date >= month, DisclosureBatch.as_of_date <= as_of,
        select(SchemeHolding.id).where(SchemeHolding.batch_id == DisclosureBatch.id).exists())))
    return identities - present


def _positive(value: Decimal | None) -> bool:
    return value is not None and value > 0


def full_nav_count(group: PeerGroup, bundle: SeriesBundle) -> int:
    return sum(len(bundle.nav.get(ref.scheme_id, [])) >= 85 and
               all(_positive(value) for value in bundle.nav[ref.scheme_id][-85:])
               for ref in group.full + group.provisional)


def input_status(group: PeerGroup, bundle: SeriesBundle, missing_holdings: set[UUID]) -> dict:
    refs = group.full + group.provisional
    total = len(refs)
    def status(present: int, expected: int) -> dict:
        return dict(status='PASS' if expected > 0 and present == expected else 'FAIL',
                    present=present, expected=expected)
    return dict(category=group.category_key, plan=group.plan_type, funds=total,
                no_holdings=len(missing_holdings), inputs={
        'nav_85': status(full_nav_count(group, bundle), total),
        'tri': status(sum(_positive(value) for value in bundle.bench), len(bundle.month_ends)),
        'risk_free': status(int(bundle.rf_annual is not None and
                               (not group.provisional or bundle.rf_annual_provisional is not None)), 1),
        'fund_pe': status(sum(_positive(bundle.pe_fund_3m.get(ref.scheme_id)) for ref in refs), total),
        'index_pe': status(int(_positive(bundle.pe_bench_3m)), 1),
        'ter': status(sum(bundle.ter.get(ref.scheme_id) is not None for ref in refs), total),
    })


def flag_counts(results: list[FundResult]) -> dict[str, int]:
    return dict(sorted(Counter(flag for row in results for flag in row.flags).items()))


def sanity_report(groups: list[PeerGroup], results: list[FundResult], summary: WriteSummary,
                  *, peer_counts: dict[tuple[str, str], int] | None = None) -> dict:
    by_group = {(group.category_key, group.plan_type): group for group in groups}
    counts = []
    for short, expected in PHASE_ZERO.items():
        category = 'Equity Scheme - ' + short
        for plan, baseline in zip(('DIRECT', 'REGULAR'), expected):
            key = category, plan
            group = by_group.get(key)
            actual = (peer_counts[key] if peer_counts is not None and key in peer_counts else
                      len(group.full) if group is not None else 0)
            counts.append(dict(category=category, plan=plan, actual=actual, expected=baseline,
                               difference=actual - baseline))
    identities = {ref.scheme_id: (group.category_key, group.plan_type)
                  for group in groups for ref in group.full + group.provisional}
    bands: dict[tuple[str, str], Counter] = defaultdict(Counter)
    relpe = []
    for row in results:
        if row.band is not None and row.scheme_id in identities:
            bands[identities[row.scheme_id]][row.band] += 1
        value = row.raw.get('relpe')
        if value is not None:
            relpe.append(value)
    return dict(band_spread=[dict(category=group.category_key, plan=group.plan_type,
                                  bands=dict(bands[(group.category_key, group.plan_type)])) for group in groups],
                flags_by_component=flag_counts(results),
                RelPE=dict(min=str(min(relpe)), median=str(median(relpe)), max=str(max(relpe))) if relpe else
                      dict(min=None, median=None, max=None),
                peer_counts=counts, differences_over_1=[row for row in counts if abs(row['difference']) > 1],
                unexpectedly_empty=[row for row in counts if row['actual'] == 0], rows_held=summary.held)


def run_summary(as_of: date, groups: list[PeerGroup], results: list[FundResult], summary: WriteSummary,
                failed: list[str], seconds: Decimal) -> dict:
    categories = {ref.scheme_id: group.category_key for group in groups for ref in group.full + group.provisional}
    categories.update({identity: group.category_key for group in groups for identity in group.not_scored})
    gaps = [f'{gap[0]}:{gap[1].isoformat()}' if isinstance(gap, tuple) else
            f'{categories.get(gap, "unknown")}:{as_of.isoformat()}' for gap in summary.gaps[:10]]
    return dict(as_of=as_of.isoformat(), groups_total=len(groups),
                scored=sum(row.score is not None for row in results), held=summary.held,
                not_scored_by_reason=summary.not_scored, flags_by_component=flag_counts(results),
                gaps=gaps, gaps_total=len(summary.gaps), failed_groups=failed, seconds=str(seconds))


def renamed_short_history(db: Session, groups: list[PeerGroup], as_of: date) -> list[dict[str, str]]:
    identities = {ref.scheme_id for group in groups for ref in group.full + group.provisional}
    identities.update(identity for group in groups for identity in group.not_scored)
    cutoff = date(as_of.year - 7, as_of.month, monthrange(as_of.year - 7, as_of.month)[1])
    first = func.min(NavHistory.date)
    rows = db.execute(select(Scheme.id, Scheme.name, first.label('first_nav')).join(
        NavHistory, NavHistory.scheme_id == Scheme.id).where(
        Scheme.id.in_(identities), Scheme.name.ilike('%formerly%'), NavHistory.date <= as_of,
    ).group_by(Scheme.id, Scheme.name).having(first > cutoff).order_by(Scheme.id))
    return [dict(scheme_id=str(row.id), name=row.name, first_nav=row.first_nav.isoformat()) for row in rows]
