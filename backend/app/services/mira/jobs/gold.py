"""The gold recipe: preview and add a gold holding via the gold page's create route."""
from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select

from app.models.assets import Asset
from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.jobs import asset_guard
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
from app.services.mira.money_text import day
from app.services.mira.numbers import field_number
from app.services.mira.schemas import Field, Need, Option, Row


def _first_need(ctx: Context, fields: list[Field], today: date) -> Need | None:
    for f in fields:
        if f.key == 'acquired_on' and f.value:
            try:
                parsed = date.fromisoformat(f.value)
                if parsed > today:
                    return Need(
                        kind='field',
                        key=f.key,
                        text=text_or_key(ctx, 'say.future_date', date=day(parsed, ctx.language)),
                    )
            except ValueError:
                pass
        if f.unsure or f.value is None or f.value == '':
            if f.kind == 'person':
                return Need(
                    kind='person',
                    key=f.key,
                    text=text_or_key(ctx, 'say.one_thing', field=f.label),
                    options=f.options,
                )
            return Need(
                kind='field',
                key=f.key,
                text=text_or_key(ctx, 'say.one_thing', field=f.label),
                options=f.options,
            )
    return None


class GoldRecipe:
    kind = 'gold'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'gold':
                return parsed
        return {
            'kind': 'gold',
            'member_id': None,
            'member_unsure': False,
            'member_options': [],
            'gold_type': None,
            'name': None,
            'form': None,
            'quantity': None,
            'purity_code': '24k',
            'purity_unsure': True,
            'acquired_on': None,
            'date_unsure': False,
            'amount_paid': None,
        }

    def select_person(self, ctx: Context, draft: Draft, member_id: str) -> Draft:
        valid = validate_member(ctx, member_id)
        return {**draft, 'member_id': valid, 'member_unsure': False, 'member_options': []}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        reject_pan(ctx, fields)
        updated = dict(draft)
        for key, value in fields.items():
            if key == 'member_id':
                updated['member_id'] = validate_member(ctx, value) if value is not None else None
                updated['member_unsure'] = False
            elif key in ('gold_type', 'name', 'form', 'quantity', 'purity_code', 'acquired_on', 'amount_paid'):
                updated[key] = value
                if key == 'gold_type' and value in ('sgb', 'etf', 'fund'):
                    updated['purity_unsure'] = False
                if key == 'purity_code':
                    updated['purity_unsure'] = False
                if key == 'acquired_on':
                    updated['date_unsure'] = False
                if key == 'amount_paid':
                    parsed = field_number(value)
                    updated[key], updated['amount_unsure'] = parsed or value, parsed is None
                if key == 'quantity':
                    parsed = field_number(value, weight=True)
                    updated[key], updated['quantity_unsure'] = parsed or value, parsed is None
            else:
                raise MiraError('not_found', ctx.language)
        return updated

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        asset_guard.check(ctx, 'gold')
        today = today_ist(ctx)
        members = list(ctx.db.scalars(
            select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id).order_by(HouseholdMember.created_at)
        ))
        member_names = {str(m.id): m.name for m in members}
        allowed_ids = set(draft.get('member_options') or [])
        person_options = [
            Option(key=str(m.id), label=m.name)
            for m in members
            if not allowed_ids or str(m.id) in allowed_ids
        ]

        member_id = draft.get('member_id')
        if member_id and member_id not in member_names:
            raise MiraError('not_found', ctx.language)

        acquired_on = draft.get('acquired_on')
        date_unsure = bool(draft.get('date_unsure'))
        if acquired_on:
            try:
                if date.fromisoformat(acquired_on) > today:
                    date_unsure = True
            except ValueError:
                date_unsure = True

        fields = [
            Field(
                key='member_id',
                label=text_or_key(ctx, 'job.field.person'),
                value=member_id,
                kind='person',
                options=person_options,
                unsure=bool(draft.get('member_unsure')) or member_id is None,
            ),
            Field(
                key='gold_type',
                label=text_or_key(ctx, 'job.field.gold_type'),
                value=draft.get('gold_type'),
                kind='choice',
                options=[Option(key=k, label=k) for k in ('physical', 'sgb', 'etf', 'fund')],
                unsure=draft.get('gold_type') is None,
            ),
            Field(
                key='name',
                label=text_or_key(ctx, 'job.field.name'),
                value=draft.get('name'),
                kind='text',
                unsure=not draft.get('name'),
            ),
            Field(
                key='form',
                label=text_or_key(ctx, 'job.field.gold_form'),
                value=draft.get('form'),
                kind='choice',
                options=[Option(key=k, label=k) for k in ('jewellery', 'coin', 'bar', 'mixed')],
                unsure=draft.get('gold_type') == 'physical' and not draft.get('form'),
            ),
            Field(
                key='quantity',
                label=text_or_key(ctx, 'job.field.quantity'),
                value=draft.get('quantity'),
                kind='text',
                unsure=bool(draft.get('quantity_unsure')) or not draft.get('quantity'),
            ),
            Field(
                key='purity_code',
                label=text_or_key(ctx, 'job.field.purity'),
                value=draft.get('purity_code') or '24k',
                kind='choice',
                options=[Option(key=k, label=k) for k in ('24k', '22k', '18k', '14k')],
                unsure=bool(draft.get('purity_unsure', True)),
            ),
            Field(
                key='acquired_on',
                label=text_or_key(ctx, 'job.field.date'),
                value=acquired_on,
                kind='date',
                unsure=date_unsure or not acquired_on,
            ),
            Field(
                key='amount_paid',
                label=text_or_key(ctx, 'job.field.amount'),
                value=draft.get('amount_paid'),
                kind='money',
                options=[Option(key=v, label=v) for v in draft['amount_options']] if draft.get('amount_options') else None,
                unsure=bool(draft.get('amount_unsure')) or not draft.get('amount_paid'),
            ),
        ]

        fp = fingerprint_hash(
            ctx,
            draft,
            select(HouseholdMember.__table__).where(HouseholdMember.user_id == ctx.user.id),
            select(Asset.__table__).where(Asset.user_id == ctx.user.id, Asset.asset_class == 'gold'),
        )
        return Preview(
            draft=dict(draft),
            fingerprint=fp,
            person=member_names.get(member_id) if member_id else None,
            steps=[Row(label=text_or_key(ctx, 'say.understood'), mark='ok')],
            fields=fields,
            needs=_first_need(ctx, fields, today),
        )

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        asset_guard.check(ctx, 'gold')
        from app.api.gold import HoldingIn, add_holding

        draft = preview.draft
        reject_pan(ctx, draft)
        today = today_ist(ctx)
        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)
        acquired_str = draft.get('acquired_on')
        if not acquired_str:
            raise MiraError('failed', ctx.language)
        try:
            acquired = date.fromisoformat(acquired_str)
            qty = Decimal(str(draft['quantity']))
            paid = Decimal(str(draft['amount_paid']))
        except (ValueError, InvalidOperation, KeyError):
            raise MiraError('failed', ctx.language) from None
        if acquired > today:
            raise MiraError('changed', ctx.language)

        try:
            body = HoldingIn(
                gold_type=draft.get('gold_type') or 'physical',
                name=draft.get('name') or 'Gold',
                member_id=UUID(member_id) if member_id else None,
                quantity=qty,
                acquired_on=acquired,
                amount_paid=paid,
                form=draft.get('form'),
                purity_code=draft.get('purity_code') or '24k',
            )
        except ValidationError:
            raise MiraError('failed', ctx.language) from None

        with child_session(ctx.db) as work:
            try:
                result = add_holding(body=body, user=ctx.user, db=work, on=today)
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None
            return [StepDone('gold', str(result.holding.id), None)]

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.gold.remove import remove_holding

        try:
            remove_holding(ctx.db, user_id=ctx.user.id, holding_id=UUID(step.target_id))
        except (HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None


recipe = GoldRecipe()
