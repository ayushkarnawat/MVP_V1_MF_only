"""The note recipe: preview and save a free_note in the Journal (no mira_journal consent needed to write)."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.models.journal import JournalNote
from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs.say import fingerprint_hash, read_request, reject_pan, text_or_key, validate_member
from app.services.mira.schemas import Field, Need, Option, Row
from app.services.mira.picture_rows import mask_sensitive_digits


def _note_doc(text: str | None) -> dict:
    lines = [ln for ln in (text or '').splitlines() if ln.strip()]
    paragraphs = [{'type': 'paragraph', 'content': [{'type': 'text', 'text': ln}]} for ln in lines]
    return {'type': 'doc', 'content': paragraphs or [{'type': 'paragraph'}]}


class NoteRecipe:
    kind = 'note'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'note':
                return parsed
            return {'kind': 'note', 'title': mask_sensitive_digits(source.text[:200]), 'body': source.text, 'member_id': None, 'member_unsure': False}
        return {'kind': 'note', 'title': None, 'body': None, 'member_id': None, 'member_unsure': False}

    def select_person(self, ctx: Context, draft: Draft, member_id: str) -> Draft:
        valid = validate_member(ctx, member_id)
        return {**draft, 'member_id': valid, 'member_unsure': False}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        reject_pan(ctx, fields)
        updated = dict(draft)
        for key, value in fields.items():
            if key == 'member_id':
                updated['member_id'] = validate_member(ctx, value) if value is not None else None
                updated['member_unsure'] = False
            elif key in ('title', 'body'):
                updated[key] = mask_sensitive_digits(value) if key == 'title' and value else value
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
                key='title',
                label=text_or_key(ctx, 'job.field.title'),
                value=draft.get('title'),
                kind='text',
                unsure=not (draft.get('title') or draft.get('body')),
            ),
            Field(
                key='body',
                label=text_or_key(ctx, 'job.field.body'),
                value=draft.get('body'),
                kind='text',
                unsure=False,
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
            if f.unsure:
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
            select(JournalNote.__table__).where(JournalNote.user_id == ctx.user.id, JournalNote.deleted_at.is_(None)),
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
        from app.services.journal.notes import EmptyNote, NoteNotFound, create_note

        draft = preview.draft
        reject_pan(ctx, draft)
        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)
        try:
            note = create_note(
                ctx.db,
                user_id=ctx.user.id,
                member_id=UUID(member_id) if member_id else None,
                type_key='free_note',
                title=(draft.get('title') or '')[:200],
                body_doc=_note_doc(draft.get('body')),
                links=[],
                now=datetime.now(timezone.utc),
            )
        except (EmptyNote, NoteNotFound, HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None
        return [StepDone('journal_note', str(note.id), {'version': note.version})]

    def depends_on(self, ctx: Context, step: StepDone) -> str | None:
        note = ctx.db.scalar(select(JournalNote).where(JournalNote.id == UUID(step.target_id), JournalNote.user_id == ctx.user.id))
        if note is not None and note.deleted_at is None and note.version != (step.before or {}).get('version'):
            return note.title
        return None

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.journal.notes import NoteNotFound, soft_delete

        try:
            soft_delete(ctx.db, user_id=ctx.user.id, note_id=UUID(step.target_id))
        except (NoteNotFound, HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None


recipe = NoteRecipe()
