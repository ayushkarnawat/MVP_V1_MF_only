"""The watch recipe: preview and create a Mira watch via watches.create."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs.say import (
    child_session,
    fingerprint_hash,
    read_request,
    text_or_key,
    validate_member,
)
from app.services.mira.schemas import Field, Need, Option, Row


class WatchRecipe:
    kind = 'watch'

    def read(self, ctx: Context, source: Source) -> Draft:
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'watch':
                return parsed
        return {
            'kind': 'watch',
            'member_id': None,
            'member_unsure': False,
            'skill_key': 'custom',
            'inputs': {},
            'condition': None,
        }

    def select_person(self, ctx: Context, draft: Draft, member_id: str) -> Draft:
        valid = validate_member(ctx, member_id)
        return {**draft, 'member_id': valid, 'member_unsure': False}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        updated = dict(draft)
        for key, value in fields.items():
            if key == 'member_id':
                updated['member_id'] = validate_member(ctx, value) if value is not None else None
                updated['member_unsure'] = False
            elif key in ('condition', 'skill_key', 'inputs'):
                updated[key] = value
            else:
                raise MiraError('not_found', ctx.language)
        return updated

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        members = list(ctx.db.scalars(
            select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id).order_by(HouseholdMember.created_at)
        ))
        member_names = {str(m.id): m.name for m in members}
        member_id = draft.get('member_id')
        if member_id and member_id not in member_names:
            raise MiraError('not_found', ctx.language)

        fields = [
            Field(
                key='condition',
                label=text_or_key(ctx, 'job.field.condition'),
                value=draft.get('condition'),
                kind='text',
                unsure=not draft.get('condition'),
            ),
            Field(
                key='member_id',
                label=text_or_key(ctx, 'job.field.person'),
                value=member_id,
                kind='person',
                options=[Option(key=str(m.id), label=m.name) for m in members],
                unsure=bool(draft.get('member_unsure')),
            ),
        ]
        needs = None
        for f in fields:
            if f.unsure or (f.key == 'condition' and not f.value):
                needs = Need(
                    kind='person' if f.kind == 'person' else 'field',
                    key=f.key,
                    text=text_or_key(ctx, 'say.one_thing', field=f.label),
                    options=f.options,
                )
                break

        fp = fingerprint_hash(
            ctx,
            draft,
            select(HouseholdMember.__table__).where(HouseholdMember.user_id == ctx.user.id),
        )
        return Preview(
            draft=dict(draft),
            fingerprint=fp,
            person=member_names.get(member_id) if member_id else None,
            steps=[Row(label=text_or_key(ctx, 'say.understood'), mark='ok')],
            fields=fields,
            needs=needs,
        )

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        from app.services.mira.watches import create

        draft = preview.draft
        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)
        if not draft.get('condition'):
            raise MiraError('failed', ctx.language)

        with child_session(ctx.db) as work:
            try:
                created = create(
                    work,
                    user_id=ctx.user.id,
                    member_id=UUID(member_id) if member_id else None,
                    skill_key=draft.get('skill_key') or 'custom',
                    inputs=draft.get('inputs') or {},
                    condition=str(draft['condition']),
                    now=datetime.now(timezone.utc),
                )
                work.commit()
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None
            wid = getattr(created, 'id', created.get('id') if isinstance(created, dict) else created)
            return [StepDone('watch', str(wid), None)]

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.mira.watches import remove

        try:
            wid = UUID(step.target_id)
        except ValueError:
            wid = step.target_id
        with child_session(ctx.db) as work:
            try:
                remove(work, user_id=ctx.user.id, watch_id=wid)
                work.commit()
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None


recipe = WatchRecipe()
