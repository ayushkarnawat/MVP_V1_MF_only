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
from app.services.mira.jobs.say import fingerprint_hash, read_request, text_or_key
from app.services.mira.resolve import find_funds
from app.services.mira.schemas import Field, Need, Option, Row, SentenceBlock


class WatchlistRecipe:
    kind = 'watchlist'

    def read(self, ctx: Context, source: Source) -> Draft:
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'watchlist':
                return parsed
            match = find_funds(ctx.db, ctx.user, source.text)
            return {
                'kind': 'watchlist',
                'scheme_id': match.options[0].key if match.kind == 'one' else None,
                'fund_options': [{'key': o.key, 'label': o.label} for o in match.options],
                'alerts': True,
            }
        return {'kind': 'watchlist', 'scheme_id': None, 'fund_options': [], 'alerts': True}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        updated = dict(draft)
        for key, value in fields.items():
            if key == 'scheme_id':
                updated['scheme_id'] = value
            elif key == 'alerts':
                updated['alerts'] = bool(value)
            else:
                raise MiraError('not_found', ctx.language)
        return updated

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        scheme_id = draft.get('scheme_id')
        scheme = ctx.db.get(Scheme, UUID(str(scheme_id))) if scheme_id else None
        if scheme_id and scheme is None:
            raise MiraError('not_found', ctx.language)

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
        already = False
        if scheme is not None and ctx.db.get(UserWatchlist, (ctx.user.id, scheme.id)) is not None:
            already = True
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

        fp = fingerprint_hash(
            ctx,
            draft,
            select(UserWatchlist.__table__).where(UserWatchlist.user_id == ctx.user.id),
        )
        return Preview(
            draft={**draft, 'already_on_list': already},
            fingerprint=fp,
            steps=[Row(label=text_or_key(ctx, 'say.understood'), mark='ok')],
            fields=fields,
            blocks=blocks,
            needs=needs,
        )

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        from app.services.explore.watchlist import put_watchlist

        draft = preview.draft
        scheme_id = draft.get('scheme_id')
        if not scheme_id:
            raise MiraError('failed', ctx.language)
        sid = UUID(str(scheme_id))
        if draft.get('already_on_list') or ctx.db.get(UserWatchlist, (ctx.user.id, sid)) is not None:
            ctx.toast = text_or_key(ctx, 'job.watchlist.already_here', fund=str(sid))
            return []

        try:
            put_watchlist(ctx.db, ctx.user.id, sid, alerts=draft.get('alerts'), now=datetime.now(timezone.utc))
        except (HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None
        return [StepDone('watchlist', str(sid), None)]

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.explore.watchlist import delete_watchlist

        try:
            delete_watchlist(ctx.db, ctx.user.id, UUID(step.target_id))
        except (HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None


recipe = WatchlistRecipe()
