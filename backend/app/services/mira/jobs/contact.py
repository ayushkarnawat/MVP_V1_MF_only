"""The contact recipe: preview and create a contact via the contacts service."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select

from app.models.contacts import Contact
from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs.say import child_session, fingerprint_hash, read_request, reject_pan, text_or_key, validate_member
from app.services.mira.schemas import Field, Need, Option, Row

_ROLES = ('mf_distributor', 'ria', 'ca', 'insurance_agent', 'bank_rm', 'stockbroker', 'pms_aif')


class ContactRecipe:
    kind = 'contact'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'contact':
                return parsed
        return {
            'kind': 'contact',
            'member_id': None,
            'member_unsure': False,
            'name': None,
            'role': None,
            'firm': None,
            'phone': None,
            'email': None,
            'registration_id': None,
            'notes': None,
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
            elif key in ('name', 'role', 'firm', 'phone', 'email', 'registration_id', 'notes'):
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
                key='name',
                label=text_or_key(ctx, 'job.field.name'),
                value=draft.get('name'),
                kind='text',
                unsure=not draft.get('name'),
            ),
            Field(
                key='role',
                label=text_or_key(ctx, 'job.field.role'),
                value=draft.get('role'),
                kind='choice',
                options=[Option(key=r, label=r) for r in _ROLES],
                unsure=draft.get('role') not in _ROLES,
            ),
            Field(
                key='phone',
                label=text_or_key(ctx, 'job.field.phone'),
                value=draft.get('phone'),
                kind='text',
                unsure=False,
            ),
            Field(
                key='email',
                label=text_or_key(ctx, 'job.field.email'),
                value=draft.get('email'),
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
            if f.unsure or (f.key in ('name', 'role') and not f.value):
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
            select(Contact.__table__).where(Contact.user_id == ctx.user.id, Contact.deleted_at.is_(None)),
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
        from app.services.contacts.schemas import ContactIn
        from app.services.contacts.service import InvalidEscalationId, MemberNotYours, create_contact

        draft = preview.draft
        reject_pan(ctx, draft)
        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)
        try:
            data = ContactIn(
                household_member_id=UUID(member_id) if member_id else None,
                role=draft['role'],
                name=draft['name'],
                firm=draft.get('firm'),
                phone=draft.get('phone'),
                email=draft.get('email'),
                registration_id=draft.get('registration_id'),
                notes=draft.get('notes'),
            )
        except (ValidationError, KeyError):
            raise MiraError('failed', ctx.language) from None

        with child_session(ctx.db) as work:
            try:
                created = create_contact(work, user_id=ctx.user.id, data=data, now=datetime.now(timezone.utc))
            except (MemberNotYours, InvalidEscalationId, HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None
            return [StepDone('contact', str(created.id), {'updated_at': created.updated_at})]

    def depends_on(self, ctx: Context, step: StepDone) -> str | None:
        contact = ctx.db.scalar(select(Contact).where(Contact.id == UUID(step.target_id), Contact.user_id == ctx.user.id))
        if contact is not None and contact.deleted_at is None:
            before = (step.before or {}).get('updated_at')
            if before is None or contact.updated_at.replace(tzinfo=None) != before.replace(tzinfo=None):
                return contact.name
        return None

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.contacts.service import ContactNotFound, delete_contact

        with child_session(ctx.db) as work:
            try:
                delete_contact(work, user_id=ctx.user.id, contact_id=UUID(step.target_id), now=datetime.now(timezone.utc))
            except (ContactNotFound, HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None


recipe = ContactRecipe()
