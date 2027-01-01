from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.mira import MiraRoute
from app.api.mira.status import consented_user
from app.db.session import get_db
from app.models.mira import MiraBriefing, MiraFeedback, MiraMemory, MiraSuggestion, MiraTurn
from app.models.user import User
from app.services.mira.errors import MiraError
from app.services.mira.memory import confirm_memory
from app.services.mira.briefing import utc
from app.services.mira.dates import IST
from app.services.mira.schemas import Strict
from app.services.admin.degraded import record_degraded

router = APIRouter(route_class=MiraRoute)


class ReactionIn(Strict):
    target: Literal['briefing', 'suggestion', 'turn', 'memory']
    id: UUID
    value: Literal['useful', 'not_useful', 'right', 'both_right', 'undo', 'change', 'forget', 'yes', 'no', 'makes_sense', 'does_not']


def react(db, user, body: ReactionIn, now):
    cls = {'briefing': MiraBriefing, 'suggestion': MiraSuggestion, 'turn': MiraTurn, 'memory': MiraMemory}[body.target]
    row = db.scalar(select(cls).where(cls.id == body.id, cls.user_id == user.id).with_for_update())
    if row is None:
        raise MiraError('not_found')
    value = body.value
    if body.target == 'memory' and value in {'change', 'forget', 'no'}:
        if value in {'forget', 'no'}:
            db.delete(row)
            db.flush()
        return
    history = [r for r in db.scalars(select(MiraBriefing).where(MiraBriefing.user_id == user.id)
        .order_by(MiraBriefing.until.desc(), MiraBriefing.id.desc()))
        if r.facts_json.get('reaction_target') == body.target and r.facts_json.get('target_id') == str(body.id)]
    if value == 'undo':
        last = next((r for r in history if not r.facts_json.get('undone')), None)
        if last is None:
            return
        previous = last.facts_json.get('previous')
        if body.target in {'briefing', 'suggestion'}:
            row.reaction = previous
        elif body.target == 'memory':
            row.confirmed_at = datetime.fromisoformat(previous) if previous else None
        else:
            feedback = db.get(MiraFeedback, UUID(last.facts_json['feedback_id']))
            if feedback:
                db.delete(feedback)
        last.facts_json = {**last.facts_json, 'undone': True}
        db.flush()
        return
    last = next((r for r in history if not r.facts_json.get('undone')), None)
    if last is not None and last.facts_json.get('value') == value:
        return          # the same tap once more: a second record would make Undo bring back this same answer
    previous = None
    metadata = dict(reaction_target=body.target, target_id=str(body.id), value=value)
    if body.target in {'briefing', 'suggestion'}:
        if value == 'both_right' and (body.target != 'briefing' or not row.facts_json.get('clash')):
            raise MiraError('failed')
        previous = row.reaction
        row.reaction = {'makes_sense': 'useful', 'does_not': 'not_useful'}.get(value, value)
        if value == 'both_right':
            metadata['clash'] = row.facts_json['clash']
    elif body.target == 'memory':
        if value not in {'right', 'yes'}:
            raise MiraError('failed')
        previous = row.confirmed_at.isoformat() if row.confirmed_at else None
        confirm_memory(db, user, row.id, now=now)
    else:
        if value == 'both_right':
            from app.services.mira.family_clash import find_clashes
            # Match the copy-only draft actually stored in this turn to today's visible pair.
            drafts = {i['do'].get('text') for b in row.blocks if b.get('type') == 'next'
                for i in b.get('items', []) if i.get('do', {}).get('kind') == 'draft'}
            panels = {tuple((r.get('label'),r.get('value'),r.get('sub')) for r in b.get('rows', []))
                for b in row.blocks if b.get('type') == 'rows' and b.get('style') == 'opposite'}
            def displayed(clash):
                blocks = clash.blocks(row.language)
                return (any(i.do.kind == 'draft' and i.do.text in drafts for b in blocks if b.type == 'next' for i in b.items)
                    and any(tuple((r.label,r.value,r.sub) for r in b.rows) in panels for b in blocks
                        if b.type == 'rows' and b.style == 'opposite'))
            shown_on = min(utc(row.created_at), utc(now)).astimezone(IST).date()
            matches = [c for c in find_clashes(db,user,shown_on)
                if displayed(c)]
            if len({tuple(sorted(c.facts['clash']['members'])) + (c.facts['clash']['family_key'],) for c in matches}) != 1:
                record_degraded('mira','clash_reaction_unavailable','clash','Displayed clash cannot be matched to one visible pair')
                return
            metadata['clash'] = matches[0].facts['clash']
        elif value not in {'useful', 'not_useful', 'right', 'makes_sense', 'does_not'}:
            raise MiraError('failed')
        feedback = MiraFeedback(turn_id=row.id, helpful=value in {'useful', 'right', 'makes_sense'}, reason_code=value)
        db.add(feedback); db.flush()
        metadata['feedback_id'] = str(feedback.id)
    metadata['previous'] = previous
    stamp = max(now, utc(history[0].until) + timedelta(microseconds=1)) if history else now
    db.add(MiraBriefing(user_id=user.id, since=now, until=stamp, facts_json=metadata))
    db.flush()


@router.post('/reactions', status_code=204)
def reactions(body: ReactionIn, db: Session = Depends(get_db), user: User = Depends(consented_user)):
    react(db, user, body, datetime.now(timezone.utc))
    db.commit()
    return Response(status_code=204)
