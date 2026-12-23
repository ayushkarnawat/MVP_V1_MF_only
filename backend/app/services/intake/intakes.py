from calendar import monthrange
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.pipelines import PipelineIntake
from app.services.admin.audit import audit
from app.services.analytics import fund_manager_resolvers as fr
from app.services.analytics import portfolio_disclosure_resolvers as hr
from app.services.intake.files import IntakeError, _delete_object, _lock

_INDIA = timezone(timedelta(hours=5, minutes=30))
_ACTIVE = ('open', 'checking', 'ready', 'needs_look')


def start(db: Session, admin: AdminUser, *, kind: str, amc_name: str,
          period: date, source: str) -> tuple[PipelineIntake, bool]:
    today = datetime.now(_INDIA).date()
    age = (today.year - period.year) * 12 + today.month - period.month
    entry = (hr.AMC_DISCLOSURE_RESOLVERS.get(amc_name) if kind == 'holdings'
             else fr.AMC_RESOLVERS.get(amc_name) if kind == 'factsheet' else None)
    # Any registered house's holdings can be read; file_shape only helps to match sheets, and seven by-hand houses
    # have none. A factsheet needs a reader for its layout.
    readable = entry is not None and (kind == 'holdings' or entry.layout is not None)
    if (not readable or source not in {'extension', 'admin_collect', 'admin_drop'}
            or period.day != monthrange(period.year, period.month)[1]
            or period > today or age > 13):
        raise IntakeError('invalid_intake')
    query = select(PipelineIntake).where(
        PipelineIntake.kind == kind, PipelineIntake.amc_name == amc_name,
        PipelineIntake.period == period, PipelineIntake.status.in_(_ACTIVE),
    ).execution_options(populate_existing=True)
    existing = db.scalar(query)
    if existing is not None:
        return existing, False
    row = PipelineIntake(kind=kind, amc_name=amc_name, period=period, source=source, created_by=admin.id)
    try:
        db.add(row)
        db.flush()
        audit(db, admin, 'pipelines.intake_started', str(row.id),
              after={'kind': kind, 'amc_name': amc_name, 'period': period.isoformat(), 'source': source},
              reason='Intake started')
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(query)
        if existing is None:
            raise
        return existing, False
    except Exception:
        db.rollback()
        raise
    return row, True


def get(db: Session, id: int) -> PipelineIntake:
    row = db.get(PipelineIntake, id, populate_existing=True)
    if row is None:
        raise IntakeError('intake_not_found')
    return row


def cancel(db: Session, admin: AdminUser, intake: PipelineIntake) -> None:
    intake = _lock(db, intake)
    if intake.status == 'cancelled':
        return
    if intake.status not in {'open', 'ready', 'needs_look'}:
        raise IntakeError('intake_closed')
    keys = [file['key'] for file in intake.files]
    try:
        before = intake.status
        intake.status, intake.files, intake.result = 'cancelled', [], None
        audit(db, admin, 'pipelines.intake_cancelled', str(intake.id),
              before={'status': before}, after={'status': 'cancelled'}, reason='Intake cancelled')
        db.commit()
    except Exception:
        db.rollback()
        raise
    for key in keys:
        _delete_object(key)
