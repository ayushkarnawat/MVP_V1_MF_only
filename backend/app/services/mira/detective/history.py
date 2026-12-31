"""B3 owns storing and acknowledging investigations; this job only scores stored snapshots."""
from datetime import date
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import select

from app.models.mira import MiraBriefing, MiraInvestigation
from app.models.user import User
from app.services.admin.degraded import record_degraded
from app.services.mira.detective.models import Correction, Subject
from app.services.mira.errors import MiraError
from app.services.mira.skills.base import SkillContext


def corrections(ctx, subject, member_ids):
    rows = ctx.db.scalars(select(MiraInvestigation).join(MiraBriefing).where(
        MiraBriefing.user_id == ctx.user.id, MiraInvestigation.recipe == subject.kind)
        .order_by(MiraBriefing.until.desc(), MiraInvestigation.id.desc()))
    for row in rows:
        check = row.checks_json[0] if row.checks_json else {}
        if (check.get('subject') != subject.model_dump(mode='json')
                or set(check.get('member_ids', [])) != {str(mid) for mid in member_ids}):
            continue
        later = row.later_result or {}
        if later.get('supported') is False:
            return (Correction('guess.was_wrong', later['guess'], date.fromisoformat(check['as_of']), later.get('evidence', {})),)
        return ()  # B3's next saved snapshot acknowledges the previous correction.
    return ()


def _chosen(guesses):
    for key in ('guess.sector', 'guess.fund', 'guess.market'):
        found = next((g for g in guesses if g['text'] == key and g['verdict'] == 'ok'), None)
        if found:
            return found
    return None


def score_yesterday(db, on: date, *, user=None) -> int:
    from app.services.mira.detective.recipes import investigate
    scored = 0
    statement = select(MiraInvestigation, MiraBriefing.user_id).join(MiraBriefing).where(MiraInvestigation.later_result.is_(None))
    if user is not None:
        statement = statement.where(MiraBriefing.user_id == user.id)
    rows = db.execute(statement).all()
    for row, user_id in rows:
        try:
            check = row.checks_json[0] if row.checks_json else {}
            if not check.get('as_of') or date.fromisoformat(check['as_of']) >= on:
                continue
            chosen = _chosen(row.guesses_json)
            if chosen is None:
                continue
            subject = Subject.model_validate(check['subject'])
            ids = [UUID(mid) for mid in check['member_ids']]
            ctx = SkillContext(db, db.get(User, user_id), ids, '', on, 'en')
            if not check.get('since'):
                record_degraded('mira', 'investigation_unscorable', 'detective', 'Stored investigation has no start date')
                continue
            result = investigate(ctx, subject, since=date.fromisoformat(check['since']), as_of=date.fromisoformat(check['as_of']))
            if result.as_of != date.fromisoformat(check['as_of']):
                continue
            evidence = chosen.get('evidence', {})
            found = next((g for g in result.guesses if g.text == chosen['text']
                          and (g.text != 'guess.sector' or (g.evidence.get('sector'), g.evidence.get('proxy'))
                               == (evidence.get('sector'), evidence.get('proxy')))), None)
            if found is None or found.verdict == 'q':
                continue
            row.later_result = dict(on=result.as_of.isoformat(), supported=found.verdict == 'ok',
                                    guess=chosen['text'], evidence=evidence)
            scored += 1
        except (KeyError, ValueError, ValidationError, MiraError):
            record_degraded('mira', 'investigation_unscorable', 'detective', 'Stored investigation cannot be scored')
    return scored
