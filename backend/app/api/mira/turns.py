"""Plain JSON and the event stream consumed by miraApi.ts."""
import asyncio
import json
from contextlib import suppress
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import Field
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.user import User
from app.services.auth.session import get_data_user
from app.services.admin.degraded import record_degraded
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Strict, TurnIn
from app.services.mira.turns import answer, feedback

router = APIRouter(route_class=MiraRoute)


class FeedbackIn(Strict):
    helpful: bool
    reason: str | None = Field(default=None, max_length=200)


def _event(kind, body):
    return 'event: ' + kind + '\ndata: ' + json.dumps(body, ensure_ascii=False) + '\n\n'


async def events(user_id, body):
    queue = asyncio.Queue()
    loop = asyncio.get_running_loop()
    def step(text):
        loop.call_soon_threadsafe(queue.put_nowait, ('step', {'text': text}))
    async def work():
        try:
            turn = await answer(user_id, body, step)
            await asyncio.sleep(0)      # the last step was queued with call_soon: let it go out before the answer
            await queue.put(('turn', turn.model_dump(mode='json')))
        except MiraError as error:
            await queue.put(('failed', {'code': error.code, 'message': error.message}))
        except Exception:
            record_degraded('mira', 'turn_failed', 'turns', 'failed')
            error = MiraError('failed', body.language)
            await queue.put(('failed', {'code': error.code, 'message': error.message}))
    task = asyncio.create_task(work())
    try:
        while True:
            try:
                kind, value = await asyncio.wait_for(queue.get(), timeout=10)
            except TimeoutError:
                yield ': keepalive\n\n'
                continue
            yield _event(kind, value)
            if kind in ('turn', 'failed'):
                return
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


@router.post('/turns')
async def turn(body: TurnIn, request: Request, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    user_id = user.id
    request.state.mira_language = body.language
    db.close()
    if 'text/event-stream' in request.headers.get('accept', ''):
        return StreamingResponse(events(user_id, body), media_type='text/event-stream',
                                 headers={'Cache-Control': 'no-cache, no-transform', 'X-Accel-Buffering': 'no'})
    return await answer(user_id, body, lambda text: None)


@router.post('/turns/{id}/feedback', status_code=204)
def turn_feedback(id: UUID, body: FeedbackIn, db: Session = Depends(get_db), user: User = Depends(get_data_user)):
    feedback(db, user, id, body.helpful, body.reason)
    return Response(status_code=204)
