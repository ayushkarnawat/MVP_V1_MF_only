from pydantic import ValidationError

from app.services.mira.errors import MiraError
from app.services.mira.registry import all_skills
from app.services.mira.skills.base import MemberIn, SkillContext, SkillResult, scope_for
from app.services.mira.status import load_status
from app.services.settings import get_setting


def run_plan(ctx: SkillContext, steps: list[tuple[str, dict]]) -> list[SkillResult]:
    """Blocking: skills start their own event loop. From an async route call it with asyncio.to_thread."""
    if len(steps) > 3:
        raise MiraError('too_long', ctx.language if ctx else 'en', text='too_many_steps')
    status = load_status(ctx.db, ctx.user)
    if not status.enabled:
        raise MiraError('not_enabled', ctx.language)
    if not status.consent['mira']:
        raise MiraError('consent_needed', ctx.language)
    scope_for(ctx, MemberIn())
    skills = {entry.key: entry for entry in all_skills()}
    off = get_setting(ctx.db, 'mira.packs_off', [])      # Admin's switch per pack
    validated = []
    for key, params in steps:
        entry = skills.get(key)
        if entry is None:
            raise MiraError('not_found', ctx.language)
        if entry.pack in off:
            raise MiraError('not_enabled', ctx.language, text='pack_off')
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
