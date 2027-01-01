"""The reminder recipe: preview and create a personal reminder via reminders_personal."""
from __future__ import annotations

from datetime import date, datetime, timezone
from copy import deepcopy
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.models.user import HouseholdMember
from app.models.mira import UserReminder
from app.services.mira.errors import MiraError
from app.services.mira.picture_rows import mask_sensitive_digits
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs.say import (
    child_session,
    fingerprint_hash,
    read_request,
    reject_pan,
    text_or_key,
    today_ist,
    validate_member,
)
from app.services.mira.schemas import Field, Need, Option, Row

_REPEATS = ('none', 'weekly', 'monthly', 'yearly')


def _saved_fields(row):
    return {key: deepcopy(getattr(row, key, None)) for key in ('member_id', 'title', 'link', 'next_on', 'repeat', 'channels', 'active')}


def _is_ahead(value, today) -> bool:
    """Reminders go out at night, so the first day that can still be reached is tomorrow."""
    try:
        return date.fromisoformat(str(value)) > today
    except ValueError:
        return False


class ReminderRecipe:
    kind = 'reminder'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'reminder':
                return parsed
        return {
            'kind': 'reminder',
            'member_id': None,
            'member_unsure': False,
            'title': None,
            'next_on': None,
            'date_unsure': False,
            'repeat': 'none',
        }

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
            elif key == 'repeat':
                rep = 'none' if value is None else value
                if rep not in _REPEATS:
                    raise MiraError('not_found', ctx.language)
                updated['repeat'], updated['repeat_unsure'] = rep, False
            elif key in ('title', 'next_on', 'link'):
                updated[key] = mask_sensitive_digits(value) if key == 'title' and value else value
                if key == 'next_on':
                    updated['date_unsure'] = False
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
                unsure=not draft.get('title'),
            ),
            Field(
                key='next_on',
                label=text_or_key(ctx, 'job.field.date'),
                value=draft.get('next_on'),
                kind='date',
                unsure=bool(draft.get('date_unsure')) or not _is_ahead(draft.get('next_on'), today_ist(ctx)),
            ),
            Field(
                key='repeat',
                label=text_or_key(ctx, 'job.field.repeat'),
                value=draft.get('repeat') or 'none',
                kind='choice',
                options=[Option(key=r, label=text_or_key(ctx, f'reminder.option.{r}')) for r in _REPEATS],
                unsure=bool(draft.get('repeat_unsure')),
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
            if f.unsure or (f.key in ('title', 'next_on') and not f.value):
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
        from app.services.reminders_personal import create

        draft = preview.draft
        reject_pan(ctx, draft)
        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)
        if not draft.get('title') or not draft.get('next_on'):
            raise MiraError('failed', ctx.language)
        try:
            next_on = date.fromisoformat(str(draft['next_on']))
        except ValueError:
            raise MiraError('failed', ctx.language) from None

        with child_session(ctx.db) as work:
            try:
                created = create(
                    work,
                    user_id=ctx.user.id,
                    member_id=UUID(member_id) if member_id else None,
                    title=str(draft['title']),
                    next_on=next_on,
                    repeat=None if draft.get('repeat') in (None, 'none') else draft.get('repeat'),
                    link=draft.get('link'),
                    now=datetime.now(timezone.utc),
                )
                work.commit()
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None
            rid = getattr(created, 'id', created.get('id') if isinstance(created, dict) else created)
            return [StepDone('reminder', str(rid), _saved_fields(created))]

    def depends_on(self, ctx: Context, step: StepDone) -> str | None:
        row = ctx.db.scalar(select(UserReminder).where(UserReminder.id == UUID(step.target_id), UserReminder.user_id == ctx.user.id))
        if row is None:
            return None
        now, then = _saved_fields(row), dict(step.before or {})
        # After its day has come the nightly sender moves the date or switches it off. That is no edit by a person.
        if str(then.get('next_on') or '9999') <= today_ist().isoformat():
            for key in ('next_on', 'active'):
                now.pop(key, None), then.pop(key, None)
        if now != then:
            return row.title
        return None

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.reminders_personal import remove

        try:
            rid = UUID(step.target_id)
        except ValueError:
            rid = step.target_id
        with child_session(ctx.db) as work:
            try:
                remove(work, user_id=ctx.user.id, reminder_id=rid)
                work.commit()
            except MiraError as error:
                if error.code != 'not_found':     # deleted in Settings meanwhile: nothing left to take back
                    raise
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None


recipe = ReminderRecipe()
