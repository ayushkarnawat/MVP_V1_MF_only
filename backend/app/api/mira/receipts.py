from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.api.reports import _start
from app.db.session import get_db
from app.models.user import User
from app.services.mira.errors import MiraError
from app.services.mira.receipts import open_receipt
from app.services.mira.schemas import Receipt

router = APIRouter(route_class=MiraRoute)


@router.get('/receipts/{id}', response_model=Receipt)
def receipt(id: str, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    return open_receipt(db, user, id)


@router.post('/receipts/{id}/pdf', status_code=202)
async def receipt_pdf(id: str, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    open_receipt(db, user, id)
    result = await _start(db, user, 'mira_receipt', {'id': id})
    if isinstance(result, JSONResponse):
        raise MiraError('busy', text='report_busy')
    return {'job_id': result['job_id']}
