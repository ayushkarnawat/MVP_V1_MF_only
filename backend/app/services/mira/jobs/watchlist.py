"""The watchlist recipe: add a scheme to the user's watchlist, or say it is already there."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.models.reference import Scheme
from app.models.user import UserWatchlist
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs.say import (
    fingerprint_hash,
    read_request,
    reject_pan,
    strip_watchlist_commands,
    text_or_key,
)
from app.services.mira.resolve import find_funds
from app.services.mira.schemas import Field, Need, Option, Row, SentenceBlock


def _parse_bool(ctx: Context, value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        low = value.strip().casefold()
        if low in ('true', 'yes', '1'):
            return True
        if low in ('false', 'no', '0'):
            return False
    raise MiraError('failed', ctx.language)


class WatchlistRecipe:
    kind = 'watchlist'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'watchlist':
                return parsed
            cleaned = strip_watchlist_commands(source.text)
            match = find_funds(ctx.db, ctx.user, cleaned) if cleaned else None
            return {
                'kind': 'watchlist',
                'scheme_id': match.options[0].key if (match and match.kind == 'one') else None,
                'fund_options': [{'key': o.key, 'label': o.label} for o in match.options] if match else [],
                'alerts': True,
            }
        return {'kind': 'watchlist', 'scheme_id': None, 'fund_options': [], 'alerts': True}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        reject_pan(ctx, fields)
        updated = dict(draft)
        for key, value in fields.items():
            if key == 'scheme_id':
                if value is None:
                    updated['scheme_id'] = None
                else:
                    try:
                        uid = UUID(str(value))
                    except (ValueError, TypeError):
                        raise MiraError('failed', ctx.language) from None
                    if ctx.db.get(Scheme, uid) is None:
                        raise MiraError('failed', ctx.language)
                    updated['scheme_id'] = str(uid)
            elif key == 'alerts':
                updated['alerts'] = _parse_bool(ctx, value)
            else:
                raise MiraError('not_found', ctx.language)
        return updated

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        scheme_id = draft.get('scheme_id')
        scheme = None
        if scheme_id:
            try:
                uid = UUID(str(scheme_id))
            except (ValueError, TypeError):
                raise MiraError('failed', ctx.language) from None
            scheme = ctx.db.get(Scheme, uid)
            if scheme is None:
                raise MiraError('failed', ctx.language)

        options = [Option(key=o['key'], label=o['label']) for o in (draft.get('fund_options') or [])]
        fields = [
            Field(
                key='scheme_id',
                label=text_or_key(ctx, 'job.field.fund'),
                value=str(scheme.id) if scheme else None,
                kind='choice',
                options=options or None,
                unsure=scheme is None,
            ),
        ]

        blocks = []
        if scheme is not None and ctx.db.get(UserWatchlist, (ctx.user.id, scheme.id)) is not None:
            msg = text_or_key(ctx, 'job.watchlist.already_here', fund=scheme.name)
            blocks.append(SentenceBlock(type='sentence', plain=msg, text=msg))

        needs = None
        if scheme is None:
            needs = Need(
                kind='field',
                key='scheme_id',
                text=text_or_key(ctx, 'say.one_thing', field=fields[0].label),
                options=options or None,
            )

        clean_draft = {k: v for k, v in draft.items() if k != 'already_on_list'}
        fp = fingerprint_hash(
            ctx,
            clean_draft,
            select(UserWatchlist.__table__).where(UserWatchlist.user_id == ctx.user.id),
        )
        return Preview(
            draft=clean_draft,
            fingerprint=fp,
            steps=[Row(label=text_or_key(ctx, 'say.understood'), mark='ok')],
            fields=fields,
            blocks=blocks,
            needs=needs,
        )

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        from app.services.explore.watchlist import put_watchlist

        draft = preview.draft
        reject_pan(ctx, draft)
        scheme_id = draft.get('scheme_id')
        if not scheme_id:
            raise MiraError('failed', ctx.language)
        try:
            sid = UUID(str(scheme_id))
        except (ValueError, TypeError):
            raise MiraError('failed', ctx.language) from None
        scheme = ctx.db.get(Scheme, sid)
        if scheme is None:
            raise MiraError('failed', ctx.language)

        if ctx.db.get(UserWatchlist, (ctx.user.id, sid)) is not None:
            ctx.toast = text_or_key(ctx, 'job.watchlist.already_here', fund=scheme.name)
            return []

        try:
            put_watchlist(ctx.db, ctx.user.id, sid, alerts=draft.get('alerts'), now=datetime.now(timezone.utc))
        except (HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None
        ctx.toast = text_or_key(ctx, 'job.watchlist.added', fund=scheme.name)
        return [StepDone('watchlist', str(sid), None)]

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.explore.watchlist import delete_watchlist

        try:
            delete_watchlist(ctx.db, ctx.user.id, UUID(step.target_id))
        except (HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None


recipe = WatchlistRecipe()
