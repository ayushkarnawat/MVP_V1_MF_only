from pydantic import ValidationError

from app.services.mira.errors import MiraError
from app.services.mira.registry import all_skills
from app.services.mira.skills.base import MemberIn, SkillContext, SkillResult, scope_for
from app.services.mira.status import load_status


def run_plan(ctx: SkillContext, steps: list[tuple[str, dict]]) -> list[SkillResult]:
    if len(steps) > 3:
        raise MiraError('too_long', ctx.language if ctx else 'en')
    status = load_status(ctx.db, ctx.user)
    if not status.enabled:
        raise MiraError('not_enabled', ctx.language)
    if not status.consent['mira']:
        raise MiraError('consent_needed', ctx.language)
    scope_for(ctx, MemberIn())
    skills = {entry.key: entry for entry in all_skills()}
    validated = []
    for key, params in steps:
        entry = skills.get(key)
        if entry is None:
            raise MiraError('not_found', ctx.language)
        if not status.consent.get(entry.consent):
            raise MiraError('consent_needed', ctx.language)
        try:
            q = entry.inputs.model_validate(params)
        except ValidationError:
            raise MiraError('not_found', ctx.language) from None
        if isinstance(q, MemberIn):
            scope_for(ctx, q)
        validated.append((entry, q))
    return [entry.execute(ctx, q) for entry, q in validated]
