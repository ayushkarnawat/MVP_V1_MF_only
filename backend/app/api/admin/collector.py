from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Response, UploadFile

from app.api.admin.collector_deps import require_collector
from app.api.admin.pipelines import CollectorStartIntake, Database, IntakeRoute, get_due, upload
from app.models.admin import AdminUser
from app.models.pipelines import CollectorDevice
from app.schemas.pipelines import DueList, Intake, Sha256, UploadResult
from app.services.intake import due, files, intakes, run

router = APIRouter(prefix='/admin/api/collector', tags=['collector'], route_class=IntakeRoute)
Identity = Annotated[tuple[AdminUser, CollectorDevice], Depends(require_collector)]


@router.get('/due', response_model=DueList)
def get_due_list(db: Database, identity: Identity, period: date | None = None) -> DueList:
    return get_due(db, identity[0], period)


@router.post('/intakes', response_model=Intake, status_code=201)
def start_intake(body: CollectorStartIntake, response: Response, db: Database, identity: Identity) -> Intake:
    row, created = intakes.start(db, identity[0], kind=body.kind, amc_name=body.amc_name,
                                 period=body.period, source='extension')
    response.status_code = 201 if created else 200
    return due.to_contract(db, row)


@router.get('/intakes/{id}', response_model=Intake)
def get_intake(id: int, db: Database, identity: Identity) -> Intake:
    return due.to_contract(db, intakes.get(db, id))


@router.post('/intakes/{id}/files', response_model=UploadResult)
def upload_file(id: int, file: UploadFile, db: Database, identity: Identity,
                page_url: Annotated[str | None, Form()] = None) -> UploadResult:
    return upload(db, id, file, page_url, identity[1].id)


@router.delete('/intakes/{id}/files/{sha}', response_model=Intake)
def remove_file(id: int, sha: Sha256, db: Database, identity: Identity) -> Intake:
    row = intakes.get(db, id)
    files.remove_file(db, row, sha)
    return due.to_contract(db, row)


@router.post('/intakes/{id}/cancel', response_model=Intake)
def cancel_intake(id: int, db: Database, identity: Identity) -> Intake:
    row = intakes.get(db, id)
    intakes.cancel(db, identity[0], row)
    return due.to_contract(db, row)


@router.post('/intakes/{id}/check', response_model=Intake, status_code=202)
def check_intake(id: int, db: Database, identity: Identity) -> Intake:
    run.queue_action(db, identity[0], id, 'check')
    return due.to_contract(db, intakes.get(db, id))


@router.post('/intakes/{id}/save', response_model=Intake, status_code=202)
def save_intake(id: int, db: Database, identity: Identity) -> Intake:
    run.queue_action(db, identity[0], id, 'save')
    return due.to_contract(db, intakes.get(db, id))
