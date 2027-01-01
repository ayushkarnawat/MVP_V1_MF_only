"""The watch recipe: preview and create a Mira watch via watches.create."""
from __future__ import annotations

from datetime import datetime, timezone
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.models.user import HouseholdMember
from app.models.mira import MiraWatch
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs.say import (
    child_session,
    fingerprint_hash,
    read_request,
    reject_pan,
    sector_names,
    text_or_key,
    validate_member,
)
from app.services.mira.schemas import Field, Need, Option, Row, SentenceBlock
from app.services.mira.numbers import field_number

_WATCH_KINDS = ('family_value', 'fund_value', 'day_change', 'sector_share', 'exit_load')
_OPS = ('gt', 'gte', 'lt', 'lte', 'move', 'load_ends')


def _saved_fields(row):
    saved = {key: deepcopy(getattr(row, key, None)) for key in ('member_id', 'skill_key', 'inputs', 'condition', 'active')}
    # The nightly run keeps its own notes in keys with an underscore.
    saved['inputs'] = {key: value for key, value in (saved['inputs'] or {}).items() if not key.startswith('_')}
    return saved


class WatchRecipe:
    kind = 'watch'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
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
                elif updated.get('op') in (None, 'move', 'load_ends'):
                    updated['op'] = 'gt'
                if value not in ('fund_value', 'exit_load'):
                    updated['scheme_id'], updated['fund_options'] = None, []
            elif key == 'op':
                if value not in _OPS:
                    raise MiraError('not_found', ctx.language)
                updated['op'] = value
            elif key in ('value', 'scheme_id', 'sector'):
                updated[key] = value
                if key == 'value':
                    parsed = field_number(value)
                    updated[key], updated['value_unsure'] = parsed or value, parsed is None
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
        ops = {'day_change': ('move',), 'exit_load': ('load_ends',)}.get(watch_kind, ('gt', 'gte', 'lt', 'lte'))
        fund_options = [Option(key=o['key'], label=o['label']) for o in (draft.get('fund_options') or [])]

        fields = [
            Field(
                key='watch_kind',
                label=text_or_key(ctx, 'job.field.condition'),
                value=watch_kind,
                kind='choice',
                options=[Option(key=k, label=text_or_key(ctx, f'watch.option.{k}')) for k in _WATCH_KINDS],
                unsure=watch_kind not in _WATCH_KINDS,
            ),
            Field(
                key='op',
                label=text_or_key(ctx, 'job.field.condition'),
                value=op,
                kind='choice',
                options=[Option(key=o, label=text_or_key(ctx, f'watch.option.{o}')) for o in ops],
                unsure=op not in ops,
            ),
            Field(
                key='value',
                label=text_or_key(ctx, 'job.field.amount'),
                value=str(draft['value']) if draft.get('value') is not None else None,
                kind='money' if watch_kind in ('family_value', 'fund_value') else 'text',
                unsure=watch_kind != 'exit_load' and (bool(draft.get('value_unsure')) or not draft.get('value')),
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
        if watch_kind == 'sector_share':
            sectors = sector_names(ctx.db)
            fields.append(
                Field(
                    key='sector',
                    label=text_or_key(ctx, 'job.field.name'),
                    value=draft.get('sector'),
                    kind='choice',
                    options=[Option(key=name, label=name) for name in sectors],
                    unsure=watch_kind == 'sector_share' and draft.get('sector') not in sectors,
                )
            )
        fields.append(
            Field(
                key='member_id',
                label=text_or_key(ctx, 'job.field.person'),
                value=member_id,
                kind='person',
                options=[Option(key=str(m.id), label=m.name) for m in members],
                unsure=bool(draft.get('member_unsure')) or watch_kind == 'exit_load' and not member_id,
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

        blocks = []
        if needs is None and not self._possible(ctx, draft):
            # The same check the save makes. Better said now than after a Yes that can only fail.
            text = text_or_key(ctx, 'job.watch.cannot')
            needs = Need(kind='field', key='watch_kind', text=text, options=fields[0].options)
            blocks.append(SentenceBlock(type='sentence', plain=text, text=text))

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
            blocks=blocks,
        )

    def _possible(self, ctx: Context, draft: Draft) -> bool:
        with child_session(ctx.db) as work:
            try:
                self._create(ctx, work, draft)
                return True
            except (MiraError, HTTPException, ValueError):
                return False
            finally:
                work.rollback()

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        draft = preview.draft
        reject_pan(ctx, draft)
        with child_session(ctx.db) as work:
            try:
                created = self._create(ctx, work, draft)
                work.commit()
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None
            return [StepDone('watch', str(created.id), _saved_fields(created))]

    def depends_on(self, ctx: Context, step: StepDone) -> str | None:
        row = ctx.db.scalar(select(MiraWatch).where(MiraWatch.id == UUID(step.target_id), MiraWatch.user_id == ctx.user.id))
        if row is not None and _saved_fields(row) != step.before:
            from app.services.mira.watches import _format_watch
            return _format_watch(ctx.db, row, ctx.language).label
        return None

    def _create(self, ctx: Context, work, draft: Draft):
        from app.services.mira.watches import create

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
        elif watch_kind == 'sector_share':
            if not draft.get('sector'):
                raise MiraError('failed', ctx.language)
            inputs['sector'] = str(draft['sector'])

        return create(
            work,
            user_id=ctx.user.id,
            member_id=UUID(member_id) if member_id else None,
            kind=watch_kind,
            inputs=inputs,
            value=val,
            op=op,
            now=datetime.now(timezone.utc),
        )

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
            except MiraError as error:
                if error.code != 'not_found':     # deleted in Settings meanwhile: nothing left to take back
                    raise
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None


recipe = WatchRecipe()
