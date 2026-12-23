"""Monthly AMC collection work and saved intake history, read in bulk."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta, timezone
from typing import get_args
from urllib.parse import unquote, urlsplit
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import AdminUser
from app.models.degraded import DegradedPart
from app.models.enums import DisclosureBatchStatus
from app.models.pipelines import PipelineIntake
from app.models.reference import DisclosureBatch, Scheme, SchemeFundManager
from app.schemas.pipelines import AlertKind, DueItem, DueList, Intake
from app.services.admin.degraded import OPEN_WINDOW, _utc
from app.services.analytics import fund_manager_resolvers as fr
from app.services.analytics import portfolio_disclosure_resolvers as hr
from app.services.analytics.amfi_factsheet_client import factsheet_reference_period
from app.services.analytics.house_alerts import FEATURES, held_by_users, only_part_loaded
from app.services.intake.files import _public, file_label
from app.services.intake.hints import hint_for

_ACTIVE = {'open', 'checking', 'ready', 'needs_look'}
_BAD_FILES = {'wrong_month', 'wrong_house', 'no_table', 'unreadable'}
_EARLIEST = datetime.min.replace(tzinfo=timezone.utc)
_Key = tuple[str, str, date]


def default_period(today: date) -> date:
    return today.replace(day=1) - timedelta(days=1)


def _saved_order(row: PipelineIntake) -> tuple[datetime, int]:
    return (_utc(row.saved_at) if row.saved_at else _EARLIEST, row.id)


def _saved_intakes(rows: list[PipelineIntake]) -> dict[_Key, PipelineIntake]:
    saved = {}
    for row in sorted(rows, key=_saved_order):
        if row.status == 'saved':
            saved[row.kind, row.amc_name, row.period] = row
    return saved


def _file_name(source_url: str) -> str:
    # A by-hand source is 'manual:<file name>': the name is used as it is, so '#', '?' and '%' survive.
    if source_url.startswith('manual:'):
        return source_url.removeprefix('manual:')
    return unquote(urlsplit(source_url).path).rsplit('/', 1)[-1]


def _month_files(db: Session, month: date) -> list[tuple[str, str]]:
    """(house, source address) of one month's saved holdings files. Distinct: a house has hundreds of rows per file."""
    return [tuple(row) for row in db.execute(select(DisclosureBatch.amc_name, DisclosureBatch.source_url).where(
        DisclosureBatch.as_of_date == month, DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
        DisclosureBatch.source_url.is_not(None)).distinct())]


def _labels(rows: list[PipelineIntake], files: Iterable[tuple[str, str]], month: date) -> dict[_Key, list[str]]:
    labels: dict[_Key, list[str]] = defaultdict(list)
    for house, name in sorted((house, _file_name(url)) for house, url in files):
        label = file_label(name)
        key = ('holdings', house, month)
        if label and label not in labels[key]:
            labels[key].append(label)
    for key, row in _saved_intakes(rows).items():
        labels[key] = list(dict.fromkeys(f['label'] for f in row.files))
    return labels


def due_list(db: Session, period: date, today: date) -> DueList:
    # Every query below is grouped or limited to one month: the panel asks for this list again and again, and the
    # tables hold hundreds of thousands of rows.
    houses = set(db.scalars(select(Scheme.amc_name).where(Scheme.is_active.is_(True)).distinct()))
    holders = held_by_users(db)
    intakes = list(db.scalars(select(PipelineIntake).where(PipelineIntake.period <= period)))
    batches = db.execute(select(
        DisclosureBatch.amc_name, DisclosureBatch.as_of_date, DisclosureBatch.status, func.count(),
        func.count(func.distinct(DisclosureBatch.source_url)),
        func.max(DisclosureBatch.written_at)).where(
        DisclosureBatch.as_of_date <= period,
        DisclosureBatch.status.in_([DisclosureBatchStatus.WRITTEN, DisclosureBatchStatus.FAILED]),
    ).group_by(DisclosureBatch.amc_name, DisclosureBatch.as_of_date, DisclosureBatch.status)).all()
    managers = db.execute(select(Scheme.amc_name, SchemeFundManager.reference_period).join(
        Scheme, Scheme.id == SchemeFundManager.scheme_id).where(
        SchemeFundManager.reference_period <= factsheet_reference_period(period)).distinct()).all()
    now = datetime.combine(today, time.min, tzinfo=timezone.utc)
    alerts = db.scalars(select(DegradedPart).where(
        DegradedPart.feature.in_(FEATURES.values()), DegradedPart.kind.in_(get_args(AlertKind)),
        DegradedPart.last_seen >= now - OPEN_WINDOW).order_by(DegradedPart.last_seen, DegradedPart.id)).all()
    failures = {(row.feature, row.scope_key): row.kind for row in alerts} if period == default_period(today) else {}
    active = {(row.kind, row.amc_name): row for row in intakes
              if row.period == period and row.status in _ACTIVE}
    listed = {(row.kind, row.amc_name) for row in intakes
              if row.period == period and row.status != 'cancelled'}
    saved = _saved_intakes(intakes)
    previous = default_period(period)
    labels = _labels(intakes, _month_files(db, previous), previous)
    written: dict[_Key, datetime | None] = {}
    failed: dict[_Key, int] = {}
    periods: dict[tuple[str, str], set[date]] = defaultdict(set)
    file_counts: dict[_Key, int] = {}
    for house, as_of, batch_status, count, file_count, written_at in batches:
        key = ('holdings', house, as_of)
        if batch_status == DisclosureBatchStatus.WRITTEN:
            written[key] = written_at
            file_counts[key] = file_count
            periods['holdings', house].add(as_of)
        else:
            failed[key] = count
    # Same existence rule as house_has_factsheet, without a query for every house.
    for house, reference_period in managers:
        periods['factsheet', house].add(reference_period.replace(day=1) - timedelta(days=1))
    deadline = factsheet_reference_period(period).replace(day=10)
    items = []
    registries = (('holdings', hr.AMC_DISCLOSURE_RESOLVERS), ('factsheet', fr.AMC_RESOLVERS))
    for kind, registry in registries:
        for house, entry in registry.items():
            if house not in houses:
                continue
            by_hand = (entry.kind == hr.DisclosureResolverKind.MANUAL if kind == 'holdings'
                       else entry.kind == fr.ResolverKind.MANUAL and entry.layout is not None)
            failure = failures.get((FEATURES[kind], house))
            if not by_hand and failure is None and (kind, house) not in listed:
                continue
            key = (kind, house, period)
            current = active.get((kind, house))
            selected = current or saved.get(key)
            available = periods[kind, house]
            newest = max(available, default=None)
            has_month = period in available
            part = (kind == 'holdings' and entry.server_browser is not None
                    and only_part_loaded(file_counts.get(key, 0), file_counts.get((kind, house, previous), 0)))
            problems = 0
            if current and current.status == 'needs_look':
                status = 'needs_look'
                problems = sum(f['result'] in _BAD_FILES for f in current.files)
                problems += len((current.result or {}).get('weight_failures', []))
            elif has_month and not current and failed.get(key):
                status, problems = 'needs_look', failed[key]
            elif has_month and not part:
                status = 'saved'
            elif not by_hand and failure:
                status = 'auto_failed'
            else:
                status = 'late' if today >= deadline else 'due'
            saved_at = selected.saved_at if selected else None
            if saved_at is None:
                saved_key = key if has_month else (kind, house, newest)
                previous_intake = saved.get(saved_key)
                if not has_month and previous_intake:
                    saved_at = previous_intake.saved_at
                if saved_at is None:
                    saved_at = written.get(saved_key)
            info = hint_for(kind, house, period)
            items.append(DueItem(
                kind=kind, amc_name=house, short_name=info.short_name, by_hand=by_hand,
                status=status, problem_count=problems, newest_period=newest,
                last_month_files=labels.get((kind, house, previous), []),
                page_url=info.page_url, allowed_hosts=info.allowed_hosts, hint=info.hint,
                held_by_users=holders.get(house, 0),
                failure=None if by_hand and failure == 'due_by_hand' else failure,
                intake_id=selected.id if selected else None, saved_at=_utc(saved_at) if saved_at else None))
    items.sort(key=lambda i: (i.status == 'saved', -i.held_by_users, i.short_name, i.kind != 'holdings'))
    done = sum(i.status == 'saved' for i in items)
    needs_look = sum(i.status == 'needs_look' for i in items)
    return DueList(period=period, environment='production' if settings.environment == 'production' else 'staging',
                   auto_save=settings.intake_auto_save, total=len(items), done=done, needs_look=needs_look,
                   to_do=len(items) - done - needs_look, items=items)


def _names(db: Session, rows: list[PipelineIntake]) -> dict[UUID, str]:
    ids = {value for row in rows for value in (row.created_by, row.saved_by) if value is not None}
    return {row.id: row.name.strip() or row.email for row in db.scalars(select(AdminUser).where(AdminUser.id.in_(ids)))}


def _contract(row: PipelineIntake, labels: list[str], names: dict[UUID, str]) -> Intake:
    received = {f['label'].casefold() for f in row.files}
    return Intake(
        id=row.id, kind=row.kind, amc_name=row.amc_name,
        short_name=hint_for(row.kind, row.amc_name, row.period).short_name,
        period=row.period, source=row.source, status=row.status, waiting=False, error=None,
        files=[_public(f) for f in row.files], expected_labels=labels,
        missing_labels=[label for label in labels if label.casefold() not in received], result=row.result,
        created_by_name=names.get(row.created_by, 'Admin'), created_at=_utc(row.created_at),
        saved_at=_utc(row.saved_at) if row.saved_at else None,
        saved_by_name=names.get(row.saved_by) if row.saved_by else None,
        saved_count=(row.result or {}).get('matched') if row.status == 'saved' else None,
        removed_at=_utc(row.removed_at) if row.removed_at else None, removed_reason=row.removed_reason)


def _previous_labels(db: Session, period: date) -> dict[_Key, list[str]]:
    previous = default_period(period)
    rows = list(db.scalars(select(PipelineIntake).where(
        PipelineIntake.period == previous, PipelineIntake.status == 'saved')))
    return _labels(rows, _month_files(db, previous), previous)


def to_contract(db: Session, intake: PipelineIntake, *, due_labels: list[str] | None = None) -> Intake:
    from app.services.intake.run import run_state
    waiting, error = run_state(db, intake)
    if error:
        db.commit()
    if due_labels is None:
        due_labels = _previous_labels(db, intake.period).get(
            (intake.kind, intake.amc_name, default_period(intake.period)), [])
    return _contract(intake, due_labels, _names(db, [intake])).model_copy(update={'waiting': waiting, 'error': error})


def history(db: Session, period: date) -> list[Intake]:
    previous = default_period(period)
    rows = list(db.scalars(select(PipelineIntake).where(
        PipelineIntake.period.in_([period, previous]), PipelineIntake.status.in_(['saved', 'removed']))))
    history_rows = sorted((row for row in rows if row.period == period), key=_saved_order, reverse=True)
    names = _names(db, history_rows)
    labels = _labels(rows, _month_files(db, previous), previous)
    return [_contract(row, labels.get((row.kind, row.amc_name, previous), []), names) for row in history_rows]
