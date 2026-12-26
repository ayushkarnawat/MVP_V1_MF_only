"""One morning email for fund house files newly saved by the AMC jobs."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import JobExecution
from app.models.enums import DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeFundManager
from app.schemas.pipelines import DueItem, DueList, Kind
from app.services.admin.recipients import alert_recipients
from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS
from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS
from app.services.auth.email_provider import get_email_provider
from app.services.intake.due import default_period, due_list
from app.services.intake.hints import hint_for

IST = timezone(timedelta(hours=5, minutes=30))
_JOBS: dict[Kind, str] = {
    'holdings': 'portfolio-disclosures-daily', 'factsheet': 'fund-managers-monthly',
}
_HOUSES = {'holdings': AMC_DISCLOSURE_RESOLVERS, 'factsheet': AMC_RESOLVERS}
_FOOTER = 'Admin, Data pipelines has the full list.'


def newest_months(db: Session, kind: Kind) -> dict[str, date]:
    if kind == 'holdings':
        return dict(db.execute(select(DisclosureBatch.amc_name, func.max(DisclosureBatch.as_of_date)).where(
            DisclosureBatch.status == DisclosureBatchStatus.WRITTEN).group_by(DisclosureBatch.amc_name)).all())
    rows = db.execute(select(Scheme.amc_name, func.max(SchemeFundManager.reference_period)).join(
        Scheme, Scheme.id == SchemeFundManager.scheme_id).group_by(Scheme.amc_name))
    return {house: month.replace(day=1) - timedelta(days=1) for house, month in rows}


def arrived(before: dict[str, date], after: dict[str, date]) -> list[str]:
    return sorted(house for house, month in after.items() if house not in before or month > before[house])


def progress(db: Session, due: DueList, newest: dict[Kind, dict[str, date]]) -> dict[Kind, tuple[int, int]]:
    """Houses with the month saved, of all our houses. The due list alone leaves out the automatic ones that arrived."""
    active = set(db.scalars(select(Scheme.amc_name).where(Scheme.is_active.is_(True)).distinct()))
    counts = {}
    for kind, registry in _HOUSES.items():
        houses = active & registry.keys()
        # The due list knows better when a month is saved only in part, or needs a look.
        open_houses = {item.amc_name for item in due.items if item.kind == kind and item.status != 'saved'}
        saved = {house for house in houses - open_houses if newest[kind].get(house, date.min) >= due.period}
        counts[kind] = (len(saved), len(houses))
    return counts


def arrivals_mail(holdings: list[str], factsheets: list[str], due: DueList, counts: dict[Kind, tuple[int, int]],
                  newest: dict[Kind, dict[str, date]]) -> tuple[str, str] | None:
    count = len(holdings) + len(factsheets)
    if not count:
        return None
    blocks = []
    for kind, label, houses in [('holdings', 'holdings', holdings), ('factsheet', 'factsheets', factsheets)]:
        if houses:
            saved, total = counts[kind]
            names = []
            for house in houses:
                name, month = hint_for(kind, house, due.period).short_name, newest[kind].get(house, due.period)
                # A late file for an older month must not read as this month's.
                names.append(name if month >= due.period else f'{name} (only {month:%B})')
            blocks.append(f'{due.period:%B} {label} ({saved} of {total})\n' + ', '.join(names))
    manual: dict[str, list[DueItem]] = {}
    for item in due.items:
        if item.by_hand and item.status in {'due', 'late'}:
            manual.setdefault(item.amc_name, []).append(item)
    lines = []
    for items in sorted(manual.values(), key=lambda rows: rows[0].short_name):
        items.sort(key=lambda item: item.kind != 'holdings')
        labels = ' and '.join(item.kind for item in items)
        lines.append(f'{items[0].short_name} {labels}: {items[0].page_url}')
    if lines:
        blocks.append('Still due by hand\n' + '\n'.join(lines))
    blocks.append(_FOOTER)
    return f'Fund house files: {count} arrived today', '\n\n'.join(blocks)


def send_arrivals(db: Session, today: date) -> int:
    start = datetime.combine(today, time.min, tzinfo=IST).astimezone(timezone.utc)
    runs = db.scalars(select(JobExecution).where(
        JobExecution.job.in_(_JOBS.values()), JobExecution.started_at >= start,
        JobExecution.started_at < start + timedelta(days=1), JobExecution.ended_at.is_not(None),
        JobExecution.status.in_(['ok', 'attention', 'failed']), JobExecution.dry_run.is_(False),
    ).order_by(JobExecution.started_at, JobExecution.id)).all()
    houses = {kind: sorted({house for run in runs if run.job == job
                            for house in (run.counts or {}).get('arrived', [])})
              for kind, job in _JOBS.items()}
    if not any(houses.values()):
        return 0
    due = due_list(db, default_period(today), today)
    newest = {kind: newest_months(db, kind) for kind in _JOBS}
    subject, body = arrivals_mail(houses['holdings'], houses['factsheet'], due, progress(db, due, newest), newest)
    failures = []
    for kind, job in _JOBS.items():
        latest = next((run for run in reversed(runs) if run.job == job), None)
        if latest is not None and latest.status == 'failed':
            failures.append(f'The {kind} job failed this morning.')
    if failures:
        body = body.removesuffix(_FOOTER) + '\n'.join(failures) + '\n\n' + _FOOTER
    recipients = alert_recipients(db)
    if not recipients:
        return 0
    get_email_provider().send_email(to=','.join(recipients), subject=subject, body=body)
    return 1
