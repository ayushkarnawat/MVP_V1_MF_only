"""Member-scoped what-if routes; mounted by the integration owner."""
import asyncio
import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.reference import Scheme
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.dashboard.member_details import require_member
from app.services.journal.notes import NoteLinkIn, create_note
from app.services.tax.whatif import run_whatif, whatif_note_doc, WhatIfInputError
from app.services.tax.whatif_schemas import InputModel, WhatIfRequest, WhatIfResult
from app.services.reports.registry import register_report_kind
from app.services.reports.what_if_doc import WhatIfReportRequest, build_what_if_document, report_member_ids, what_if_params

router = APIRouter(prefix='/what-if', tags=['what-if'])
register_report_kind('what_if', validate=what_if_params, build=build_what_if_document, member_ids=report_member_ids)


class SaveWhatIf(InputModel):
    request: WhatIfRequest
    as_: Literal['note'] = Field(alias='as')
    my_view: str | None = None


def _error(code: str):
    messages = {'member_required': 'Choose a family member first.',
                'nothing_to_save': 'Finish the comparison before saving.'}
    return HTTPException(422, detail={'code': code, 'message': messages.get(code, code.replace('_', ' ').capitalize() + '.')})


def _run(db: Session, user_id: UUID, request: WhatIfRequest) -> WhatIfResult:
    if request.member_id is None:
        raise _error('member_required')
    require_member(db, user_id, request.member_id)
    try:
        return run_whatif(db, request)
    except WhatIfInputError as exc:
        raise _error(exc.code) from exc


@router.post('', response_model=WhatIfResult)
async def calculate(request: WhatIfRequest, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return await asyncio.to_thread(_run, db, user.id, request)


def _search(db: Session, q: str, limit: int):
    q = q.strip()
    if len(q) < 2:
        return []
    query = select(Scheme).where(Scheme.is_active.is_(True))
    for word in q.split():
        query = query.where(Scheme.name.icontains(word, autoescape=True))
    rows = db.scalars(query.order_by(Scheme.name).limit(limit))
    def label(scheme):
        parts = [scheme.plan_type.value.title()] if scheme.plan_type else []
        if re.search(r'\b(growth|cumulative)\b', scheme.name, re.I):
            parts.append('Growth')
        elif re.search(r'\b(idcw|dividend)\b', scheme.name, re.I):
            parts.append('IDCW')
        return ' · '.join(parts)
    return [{'scheme_id': str(s.id), 'name': s.name, 'plan_label': label(s)} for s in rows]


@router.get('/funds')
async def funds(q: str = '', limit: int = Query(default=20, ge=1, le=100),
                user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return await asyncio.to_thread(_search, db, q, limit)


def _save(db: Session, user_id: UUID, payload: SaveWhatIf):
    request = payload.request
    result = _run(db, user_id, request)
    if result.stage != 'compare':
        raise _error('nothing_to_save')
    ids = {r.scheme_id for r in [*request.sells, *request.buys]}
    names = {s.id: s.base_name or s.name for s in db.scalars(select(Scheme).where(Scheme.id.in_(ids)))}
    sold = ' + '.join(names[r.scheme_id] for r in request.sells)
    bought = ' + '.join(names[r.scheme_id].split()[0] if len(request.buys) > 1 else names[r.scheme_id] for r in request.buys)
    try:
        note = create_note(db, user_id=user_id, member_id=request.member_id, type_key='fund_note',
                           title=f'What-If: {sold} → {bought}',
                           body_doc=whatif_note_doc(request, result, names, my_view=payload.my_view),
                           links=[NoteLinkIn('scheme', str(i)) for i in dict.fromkeys(r.scheme_id for r in request.sells)],
                           snapshot={'request': request.model_dump(mode='json'), 'result': result.model_dump(mode='json')})
        note_id = str(note.id)
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {'note_id': note_id, 'link': f'/portfolio/mutual-funds/journal?note={note_id}'}


@router.post('/save')
async def save(payload: SaveWhatIf, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    return await asyncio.to_thread(_save, db, user.id, payload)


@router.post('/report')
async def report(payload: WhatIfReportRequest, user: User = Depends(get_data_user), db: Session = Depends(get_db)):
    from app.api.reports import _start
    return await _start(db, user, 'what_if', payload.model_dump(mode='json'))
