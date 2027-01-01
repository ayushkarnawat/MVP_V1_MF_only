"""The property recipe: preview and add a property via the real estate create route."""
from __future__ import annotations

import re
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

_PIN_RE = re.compile(r'^[1-9][0-9]{5}$')
_PROPERTY_TYPES = (
    'flat', 'house', 'plot', 'office', 'shop', 'commercial_other',
    'agricultural', 'non_agricultural', 'land_other', 'residential_other',
)


def _first_need(ctx: Context, fields: list[Field], today: date) -> Need | None:
    for f in fields:
        if f.key == 'purchase_month' and f.value:
            try:
                parsed = date.fromisoformat(f.value if len(f.value) == 10 else f.value + '-01')
                if parsed > today:
                    return Need(
                        kind='field',
                        key=f.key,
                        text=text_or_key(ctx, 'say.future_date', date=day(parsed, ctx.language)),
                    )
            except ValueError:
                pass
        if f.unsure or f.value is None or f.value == '':
            return Need(
                kind='person' if f.kind == 'person' else 'field',
                key=f.key,
                text=text_or_key(ctx, 'say.one_thing', field=f.label),
                options=f.options,
            )
    return None


class PropertyRecipe:
    kind = 'property'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'property':
                return parsed
        return {
            'kind': 'property',
            'member_id': None,
            'member_unsure': False,
            'member_options': [],
            'type': None,
            'pin': None,
            'purchase_price': None,
            'purchase_month': None,
            'date_unsure': False,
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
            elif key in ('type', 'pin', 'purchase_price', 'purchase_month', 'name'):
                updated[key] = value
                if key == 'purchase_month':
                    updated['date_unsure'] = False
                if key == 'purchase_price':
                    parsed = field_number(value)
                    updated[key], updated['amount_unsure'] = parsed or value, parsed is None
            else:
                raise MiraError('not_found', ctx.language)
        return updated

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        asset_guard.check(ctx, 'property')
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

        pin = draft.get('pin')
        pin_unsure = not (pin and _PIN_RE.fullmatch(str(pin)))

        month_str = draft.get('purchase_month')
        date_unsure = bool(draft.get('date_unsure'))
        if month_str:
            try:
                parsed = date.fromisoformat(month_str if len(month_str) == 10 else month_str + '-01')
                if parsed > today:
                    date_unsure = True
            except ValueError:
                date_unsure = True

        fields = [
            Field(
                key='type',
                label=text_or_key(ctx, 'job.field.property_type'),
                value=draft.get('type'),
                kind='choice',
                options=[Option(key=k, label=k) for k in _PROPERTY_TYPES],
                unsure=not draft.get('type'),
            ),
            Field(
                key='pin',
                label=text_or_key(ctx, 'job.field.pin'),
                value=pin,
                kind='text',
                unsure=pin_unsure,
            ),
            Field(
                key='purchase_price',
                label=text_or_key(ctx, 'job.field.price'),
                value=draft.get('purchase_price'),
                kind='money',
                unsure=bool(draft.get('amount_unsure')) or not draft.get('purchase_price'),
            ),
            Field(
                key='purchase_month',
                label=text_or_key(ctx, 'job.field.month'),
                value=month_str,
                kind='date',
                unsure=date_unsure or not month_str,
            ),
            Field(
                key='member_id',
                label=text_or_key(ctx, 'job.field.person'),
                value=member_id,
                kind='person',
                options=person_options,
                unsure=bool(draft.get('member_unsure')) or member_id is None,
            ),
        ]

        fp = fingerprint_hash(
            ctx,
            draft,
            select(HouseholdMember.__table__).where(HouseholdMember.user_id == ctx.user.id),
            select(Asset.__table__).where(Asset.user_id == ctx.user.id, Asset.asset_class == 'real_estate'),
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
        asset_guard.check(ctx, 'property')
        from app.api.real_estate import PropertyIn, add_property

        draft = preview.draft
        reject_pan(ctx, draft)
        today = today_ist(ctx)
        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)
        month_str = draft.get('purchase_month')
        if not month_str:
            raise MiraError('failed', ctx.language)
        try:
            price = Decimal(str(draft['purchase_price']))
            parsed_month = date.fromisoformat(month_str if len(month_str) == 10 else month_str + '-01')
        except (ValueError, InvalidOperation, KeyError):
            raise MiraError('failed', ctx.language) from None
        if parsed_month > today:
            raise MiraError('changed', ctx.language)

        try:
            body = PropertyIn(
                type=draft['type'],
                pin=str(draft['pin']),
                purchase_price=price,
                purchase_month=parsed_month,
                member_id=UUID(member_id) if member_id else None,
                name=draft.get('name'),
            )
        except (ValidationError, KeyError):
            raise MiraError('failed', ctx.language) from None

        with child_session(ctx.db) as work:
            try:
                result = add_property(body=body, user=ctx.user, db=work, on=today)
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None
            return [StepDone('property', str(result.property.id), None)]

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.real_estate.remove import remove_property

        try:
            remove_property(ctx.db, user_id=ctx.user.id, property_id=UUID(step.target_id))
        except (HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None


recipe = PropertyRecipe()
