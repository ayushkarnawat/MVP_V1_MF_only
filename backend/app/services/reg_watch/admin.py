from datetime import date, datetime, timezone
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.admin import AdminUser, JobExecution
from app.models.reg_items import RegItem
from app.services.admin.audit import _lock_writer, audit
from app.services.admin.cron import IST
from app.services.reg_watch.copy_text import copy_text
from app.services.reg_watch.deadlines import ahead, clear_deadline, set_deadline
from app.services.reg_watch.impact_map import AREAS
from app.services.reg_watch.sources import LABELS

Status = Literal['new', 'not_relevant', 'noted', 'action', 'done']
Tab = Literal['decision', 'action', 'ahead', 'all']


class RadarRow(BaseModel):
    id: int
    title: str
    source_label: str
    published: date | None
    matched: bool
    emailed: bool
    touches: str
    date_found: date | None
    status: Status
    deadline: date | None
    note: str | None


class RadarAhead(BaseModel):
    date: date
    what: str
    comes_from: str
    emails: list[date]


class NextDate(BaseModel):
    date: date
    label: str


class RadarTiles(BaseModel):
    waiting: int
    newest: date | None
    next: NextDate | None
    action: int
    published_this_month: int


class RadarList(BaseModel):
    today: date
    checked_at: datetime | None
    pages_ok: int
    pages_total: int
    tiles: RadarTiles
    rows: list[RadarRow]
    ahead: list[RadarAhead]
    total: int
    page: int
    page_size: Literal[50] = 50


class FoundDate(BaseModel):
    date: date
    quote: str


class AreaView(BaseModel):
    touches: str
    paths: list[str]
    needs: str


class RadarItem(RadarRow):
    pages: int | None
    page_url: str
    pdf_url: str | None
    words: list[str]
    dates: list[FoundDate]
    areas: list[AreaView]
    copy_text: str
    decided_by: str | None
    decided_at: datetime | None


def _waiting():
    return (RegItem.status == 'new', func.json_array_length(RegItem.words) > 0)


def waiting_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(RegItem).where(*_waiting())) or 0


def _areas(item: RegItem):
    keys = ['statements'] if item.source == 'package' else item.areas
    return [a for a in AREAS if a.key in keys]


def _row(item: RegItem) -> RadarRow:
    return RadarRow(id=item.id, title=item.title, source_label=LABELS[item.source], published=item.published,
                    matched=bool(item.words), emailed=item.emailed_at is not None,
                    touches=', '.join(a.short for a in _areas(item)),
                    date_found=item.dates_found[0]['date'] if item.dates_found else None,
                    status=item.status, deadline=item.deadline, note=item.note)


def _item(db: Session, item: RegItem) -> RadarItem:
    decider = db.get(AdminUser, item.decided_by) if item.decided_by else None
    return RadarItem(**_row(item).model_dump(), pages=item.pages,
                     page_url='https://pypi.org/project/casparser/' if item.source == 'package' else item.address,
                     pdf_url=item.pdf_url, words=item.words, dates=[FoundDate(**d) for d in item.dates_found],
                     areas=[AreaView(touches=a.touches, paths=list(a.path_labels), needs=a.needs) for a in _areas(item)],
                     copy_text=copy_text(item), decided_by=decider.name if decider else None, decided_at=item.decided_at)


def get_item(db: Session, item_id: int) -> RadarItem:
    item = db.get(RegItem, item_id)
    if item is None:
        raise LookupError('radar_item_not_found')
    return _item(db, item)


def list_items(db: Session, *, tab: Tab, page: int, now: datetime) -> RadarList:
    today = now.astimezone(IST).date()
    upcoming = ahead(db, today)
    # An overdue action stays in the list, but it is not the next date.
    coming = next((row for row in upcoming if row.date >= today), None)
    # A run that found another one still reading has no counts: show the one that read the pages.
    latest = next((run for run in db.scalars(select(JobExecution).where(
        JobExecution.job == 'reg-watch-poll', JobExecution.ended_at.is_not(None),
        JobExecution.status != 'missed', JobExecution.dry_run.is_(False)
    ).order_by(JobExecution.ended_at.desc(), JobExecution.id.desc()).limit(50)) if (run.counts or {}).get('pages_total')), None)
    query = select(RegItem)
    if tab == 'decision':
        query = query.where(*_waiting())
    elif tab == 'action':
        query = query.where(RegItem.status == 'action')
    elif tab == 'all':
        query = query.where(RegItem.source != 'package')
    total = 0 if tab == 'ahead' else db.scalar(select(func.count()).select_from(query.subquery())) or 0
    order = ((RegItem.deadline.asc().nullslast(), RegItem.id.desc()) if tab == 'action'
             else (RegItem.published.desc().nullslast(), RegItem.id.desc()))
    rows = [] if tab == 'ahead' else list(db.scalars(query.order_by(*order).offset((page-1)*50).limit(50)))
    month_start = today.replace(day=1)
    next_month = date(today.year + (today.month == 12), today.month % 12 + 1, 1)
    counts = latest.counts if latest else {}
    return RadarList(today=today,
                     checked_at=(latest.ended_at.replace(tzinfo=timezone.utc) if latest.ended_at.tzinfo is None
                                 else latest.ended_at) if latest else None,
                     pages_ok=counts.get('pages_ok', 0), pages_total=counts.get('pages_total', 0),
                     tiles=RadarTiles(waiting=waiting_count(db),
                         newest=db.scalar(select(func.max(RegItem.published)).where(*_waiting())),
                         next=NextDate(date=coming.date, label=coming.label) if coming else None,
                         action=db.scalar(select(func.count()).select_from(RegItem).where(RegItem.status == 'action')) or 0,
                         published_this_month=db.scalar(select(func.count()).select_from(RegItem).where(
                             RegItem.source == 'sebi_circulars', RegItem.published >= month_start,
                             RegItem.published < next_month)) or 0),
                     rows=[_row(r) for r in rows],
                     ahead=[RadarAhead(date=r.date, what=r.what, comes_from=r.comes_from, emails=r.emails) for r in upcoming],
                     total=total, page=page)


def decide(db: Session, actor: AdminUser, item_id: int, *, status: str, deadline: date | None,
           note: str, now: datetime) -> RadarItem:
    note = note.strip()
    if (status not in {'not_relevant', 'noted', 'action', 'done'} or not note or len(note) > 2000
            or (status == 'action' and (deadline is None or deadline < now.astimezone(IST).date()))
            or (status != 'action' and deadline is not None)):
        raise ValueError('invalid_radar_decision')
    try:
        _lock_writer(db)
        item = db.scalar(select(RegItem).where(RegItem.id == item_id).with_for_update()
                         .execution_options(populate_existing=True))
        if item is None:
            raise LookupError('radar_item_not_found')
        before = {'status': item.status, 'deadline': item.deadline.isoformat() if item.deadline else None, 'note': item.note}
        # The same deadline saved again keeps its reminders: one that is due today must still go out.
        if status != 'action' or item.deadline != deadline:
            clear_deadline(db, item)
        item.status, item.deadline, item.note = status, deadline, note
        item.decided_by, item.decided_at = actor.id, now
        set_deadline(db, item)
        audit(db, actor, 'radar.decision', str(item.id), before=before,
              after={'status': status, 'deadline': deadline.isoformat() if deadline else None, 'note': note}, reason=note)
        db.commit()
        return _item(db, item)
    except Exception:
        db.rollback()
        raise
