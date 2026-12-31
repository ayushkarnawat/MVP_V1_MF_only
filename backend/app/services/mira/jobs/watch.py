"""The watch recipe: preview and create a Mira watch via watches.create."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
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
    reject_pan,
    text_or_key,
    validate_member,
)
from app.services.mira.schemas import Field, Need, Option, Row

_WATCH_KINDS = ('family_value', 'fund_value', 'day_change', 'sector_share', 'exit_load')
_OPS = ('gt', 'gte', 'lt', 'lte', 'move', 'load_ends')


class WatchRecipe:
    kind = 'watch'

    def read(self, ctx: Context, source: Source) -> Draft:
        if source.text:
            reject_pan(ctx, source.text)
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'watch':
                return parsed
        return {
            'kind': 'watch',
            'member_id': None,
            'member_unsure': False,
            'watch_kind': None,
            'op': 'gt',
            'value': None,
            'scheme_id': None,
            'fund_options': [],
            'sector': None,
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
            elif key == 'watch_kind':
                if value not in _WATCH_KINDS:
                    raise MiraError('not_found', ctx.language)
                updated['watch_kind'] = value
                if value == 'day_change':
                    updated['op'] = 'move'
                elif value == 'exit_load':
                    updated['op'] = 'load_ends'
            elif key == 'op':
                if value not in _OPS:
                    raise MiraError('not_found', ctx.language)
                updated['op'] = value
            elif key in ('value', 'scheme_id', 'sector'):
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

        watch_kind = draft.get('watch_kind')
        op = draft.get('op') or ('load_ends' if watch_kind == 'exit_load' else 'move' if watch_kind == 'day_change' else 'gt')
        fund_options = [Option(key=o['key'], label=o['label']) for o in (draft.get('fund_options') or [])]

        fields = [
            Field(
                key='watch_kind',
                label=text_or_key(ctx, 'job.field.condition'),
                value=watch_kind,
                kind='choice',
                options=[Option(key=k, label=k) for k in _WATCH_KINDS],
                unsure=watch_kind not in _WATCH_KINDS,
            ),
            Field(
                key='op',
                label=text_or_key(ctx, 'job.field.condition'),
                value=op,
                kind='choice',
                options=[Option(key=o, label=o) for o in _OPS],
                unsure=op not in _OPS,
            ),
            Field(
                key='value',
                label=text_or_key(ctx, 'job.field.amount'),
                value=str(draft['value']) if draft.get('value') is not None else None,
                kind='money' if watch_kind in ('family_value', 'fund_value') else 'text',
                unsure=watch_kind != 'exit_load' and not draft.get('value'),
            ),
        ]
        if watch_kind in ('fund_value', 'exit_load') or draft.get('scheme_id') or fund_options:
            fields.append(
                Field(
                    key='scheme_id',
                    label=text_or_key(ctx, 'job.field.fund'),
                    value=draft.get('scheme_id'),
                    kind='choice',
                    options=fund_options or None,
                    unsure=watch_kind in ('fund_value', 'exit_load') and not draft.get('scheme_id'),
                )
            )
        if watch_kind == 'sector_share' or draft.get('sector'):
            fields.append(
                Field(
                    key='sector',
                    label=text_or_key(ctx, 'job.field.name'),
                    value=draft.get('sector'),
                    kind='text',
                    unsure=watch_kind == 'sector_share' and not draft.get('sector'),
                )
            )
        fields.append(
            Field(
                key='member_id',
                label=text_or_key(ctx, 'job.field.person'),
                value=member_id,
                kind='person',
                options=[Option(key=str(m.id), label=m.name) for m in members],
                unsure=bool(draft.get('member_unsure')),
            )
        )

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
        reject_pan(ctx, draft)
        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)
        watch_kind = draft.get('watch_kind')
        if watch_kind not in _WATCH_KINDS:
            raise MiraError('failed', ctx.language)

        op = draft.get('op') or ('load_ends' if watch_kind == 'exit_load' else 'move' if watch_kind == 'day_change' else 'gt')
        val_raw = draft.get('value')
        val: Decimal | None = None
        if watch_kind != 'exit_load':
            if val_raw is None or val_raw == '':
                raise MiraError('failed', ctx.language)
            try:
                val = Decimal(str(val_raw))
            except InvalidOperation:
                raise MiraError('failed', ctx.language) from None

        inputs: dict[str, str] = {}
        if watch_kind in ('fund_value', 'exit_load'):
            if not draft.get('scheme_id'):
                raise MiraError('failed', ctx.language)
            inputs['fund'] = str(draft['scheme_id'])
        elif watch_kind == 'day_change' and draft.get('scheme_id'):
            inputs['fund'] = str(draft['scheme_id'])
        elif watch_kind == 'sector_share':
            if not draft.get('sector'):
                raise MiraError('failed', ctx.language)
            inputs['sector'] = str(draft['sector'])

        with child_session(ctx.db) as work:
            try:
                created = create(
                    work,
                    user_id=ctx.user.id,
                    member_id=UUID(member_id) if member_id else None,
                    kind=watch_kind,
                    inputs=inputs,
                    value=val,
                    op=op,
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
