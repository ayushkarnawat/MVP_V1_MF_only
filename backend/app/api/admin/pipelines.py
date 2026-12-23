from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, UploadFile
from fastapi.routing import APIRoute
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy.orm import Session

from app.api.admin.deps import require_admin
from app.db.session import get_db
from app.models.admin import AdminUser
from app.schemas.pipelines import CollectorDevice, DueList, Intake, Kind, Sha256, Source, UploadResult
from app.services.admin.session import ADMIN_COOKIE
from app.services.intake import devices, due, files, intakes, run


def intake_http_error(error: files.IntakeError) -> HTTPException:
    status = {'invalid_intake': 422, 'intake_not_found': 404, 'file_too_large': 413,
              'file_type_not_allowed': 415, 'intake_closed': 409, 'check_out_of_date': 409,
              'storage_unavailable': 503, 'worker_unavailable': 503,
              'permission_denied': 403, 'reason_required': 422, 'invalid_action': 422}.get(error.code, 500)
    return HTTPException(status_code=status, detail='intake_error' if status == 500 else error.code)


class IntakeRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        async def handle(request: Request) -> Response:
            if request.method == 'POST' and self.path.endswith('/files'):
                length = request.headers.get('content-length')
                if length is not None:
                    try:
                        size = int(length)
                    except ValueError:
                        raise HTTPException(status_code=400, detail='invalid_content_length') from None
                    if size > 61 * 1024 * 1024:
                        raise intake_http_error(files.IntakeError('file_too_large'))
                # The form is read before the sign-in is checked: without this anyone could make us store 61 MB.
                if not (request.cookies.get(ADMIN_COOKIE) or request.headers.get('authorization', '').startswith('Collector ')):
                    raise HTTPException(status_code=401, detail='unauthorized')
            try:
                return await handler(request)
            except files.IntakeError as error:
                raise intake_http_error(error) from error
        return handle


router = APIRouter(prefix='/admin/api/pipelines', tags=['admin-pipelines'], route_class=IntakeRoute)
Database = Annotated[Session, Depends(get_db)]
Admin = Annotated[AdminUser, Depends(require_admin('pipelines.run'))]


class StartIntake(BaseModel):
    kind: Kind
    amc_name: str
    period: date
    source: Literal['admin_collect', 'admin_drop']


class CollectorStartIntake(BaseModel):
    kind: Kind
    amc_name: str
    period: date
    source: Source = 'extension'


class RemoveIntake(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500, strict=True)]


class ConnectCollector(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class ConnectedCollector(BaseModel):
    device: CollectorDevice
    key: str


def selected_period(period: date | None) -> date:
    return period if period is not None else due.default_period(datetime.now(timezone(timedelta(hours=5, minutes=30))).date())


def upload(db: Session, id: int, file: UploadFile, page_url: str | None, device_id: UUID | None) -> UploadResult:
    row = intakes.get(db, id)
    received, duplicate = files.add_file(db, row, name=file.filename or 'file', stream=file.file,
                                        page_url=page_url, device_id=device_id)
    return UploadResult(duplicate=duplicate, file=received, intake=due.to_contract(db, row))


@router.get('/due', response_model=DueList)
def get_due(db: Database, admin: Admin, period: date | None = None) -> DueList:
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
    return due.due_list(db, period if period is not None else due.default_period(today), today)


@router.post('/intakes', response_model=Intake, status_code=201)
def start_intake(body: StartIntake, response: Response, db: Database, admin: Admin) -> Intake:
    row, created = intakes.start(db, admin, **body.model_dump())
    response.status_code = 201 if created else 200
    return due.to_contract(db, row)


@router.get('/intakes', response_model=list[Intake])
def intake_history(db: Database, admin: Admin, period: date | None = None) -> list[Intake]:
    return due.history(db, selected_period(period))


@router.get('/intakes/{id}', response_model=Intake)
def get_intake(id: int, db: Database, admin: Admin) -> Intake:
    return due.to_contract(db, intakes.get(db, id))


@router.post('/intakes/{id}/files', response_model=UploadResult)
def upload_file(id: int, file: UploadFile, db: Database, admin: Admin,
                page_url: Annotated[str | None, Form()] = None) -> UploadResult:
    return upload(db, id, file, page_url, None)


@router.delete('/intakes/{id}/files/{sha}', response_model=Intake)
def remove_file(id: int, sha: Sha256, db: Database, admin: Admin) -> Intake:
    row = intakes.get(db, id)
    files.remove_file(db, row, sha)
    return due.to_contract(db, row)


@router.post('/intakes/{id}/cancel', response_model=Intake)
def cancel_intake(id: int, db: Database, admin: Admin) -> Intake:
    row = intakes.get(db, id)
    intakes.cancel(db, admin, row)
    return due.to_contract(db, row)


@router.post('/intakes/{id}/check', response_model=Intake, status_code=202)
def check_intake(id: int, db: Database, admin: Admin) -> Intake:
    run.queue_action(db, admin, id, 'check')
    return due.to_contract(db, intakes.get(db, id))


@router.post('/intakes/{id}/save', response_model=Intake, status_code=202)
def save_intake(id: int, db: Database, admin: Admin) -> Intake:
    run.queue_action(db, admin, id, 'save')
    return due.to_contract(db, intakes.get(db, id))


@router.post('/intakes/{id}/remove', response_model=Intake, status_code=200)
def remove_intake(id: int, body: RemoveIntake, db: Database, admin: Admin) -> Intake:
    run.remove(db, admin, id, body.reason)
    return due.to_contract(db, intakes.get(db, id))


@router.get('/collectors', response_model=list[CollectorDevice])
def list_collectors(db: Database, admin: Admin) -> list[CollectorDevice]:
    return devices.list_devices(db)


@router.post('/collectors', response_model=ConnectedCollector, status_code=201)
def connect_collector(body: ConnectCollector, db: Database, admin: Admin) -> ConnectedCollector:
    device, key = devices.create_device(db, admin, body.name)
    shape = CollectorDevice(id=device.id, name=device.name, connected_at=devices._utc(device.created_at),
                            last_used_at=None, files_this_month=0, expires_at=devices._utc(device.expires_at), revoked_at=None)
    return ConnectedCollector(device=shape, key=key)


@router.delete('/collectors/{id}', status_code=204)
def revoke_collector(id: UUID, db: Database, admin: Admin) -> Response:
    try:
        devices.revoke(db, admin, id)
    except LookupError:
        raise HTTPException(status_code=404, detail='collector_not_found') from None
    return Response(status_code=204)
