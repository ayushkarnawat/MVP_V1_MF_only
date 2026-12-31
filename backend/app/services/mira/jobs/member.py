"""The member recipe: add a family member without PAN, never offering 'self'."""
from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.models.assets import AssetOwner
from app.models.contacts import Contact
from app.models.enums import Relationship
from app.models.folio import Folio
from app.models.imports import Import
from app.models.journal import JournalNoteLink
from app.models.mira import MiraGoalProfile, MiraJob, MiraPitch, MiraPromise, MiraWatch, UserReminder
from app.models.user import HouseholdMember
from app.models.vault import VaultDocument
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs.say import child_session, fingerprint_hash, read_request, reject_pan, text_or_key
from app.services.mira.schemas import Field, Need, Option, Row

_ALLOWED_RELATIONSHIPS = ('spouse', 'parent', 'child', 'sibling', 'other')


class MemberRecipe:
    kind = 'member'

    def read(self, ctx: Context, source: Source) -> Draft:
        if source.text:
            reject_pan(ctx, source.text)
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'member':
                return {'kind': 'member', 'name': parsed.get('name'), 'relationship': parsed.get('relationship')}
        return {'kind': 'member', 'name': None, 'relationship': None}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        reject_pan(ctx, fields)
        updated = dict(draft)
        for key, value in fields.items():
            if key == 'name':
                updated['name'] = value
            elif key == 'relationship':
                if value not in _ALLOWED_RELATIONSHIPS:
                    raise MiraError('not_found', ctx.language)
                updated['relationship'] = value
            elif key == 'relationship_other_label':
                updated['relationship_other_label'] = value
            else:
                raise MiraError('not_found', ctx.language)
        return updated

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        rel = draft.get('relationship')
        if rel == 'self':
            rel = None
        fields = [
            Field(
                key='name',
                label=text_or_key(ctx, 'job.field.name'),
                value=draft.get('name'),
                kind='text',
                unsure=not draft.get('name'),
            ),
            Field(
                key='relationship',
                label=text_or_key(ctx, 'job.field.relationship'),
                value=rel,
                kind='choice',
                options=[Option(key=k, label=k) for k in _ALLOWED_RELATIONSHIPS],
                unsure=rel not in _ALLOWED_RELATIONSHIPS,
            ),
        ]
        needs = None
        for f in fields:
            if f.unsure or not f.value:
                needs = Need(
                    kind='field',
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
            person=draft.get('name'),
            steps=[Row(label=text_or_key(ctx, 'say.understood'), mark='ok')],
            fields=fields,
            needs=needs,
        )

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        from app.services.dashboard.household_members import DuplicateSelfMemberError, create_household_member
        from app.services.import_.name_match import InvalidPersonNameError

        draft = preview.draft
        reject_pan(ctx, draft)
        rel = draft.get('relationship')
        if rel not in _ALLOWED_RELATIONSHIPS or not draft.get('name'):
            raise MiraError('failed', ctx.language)

        with child_session(ctx.db) as work:
            try:
                member = create_household_member(
                    work,
                    ctx.user.id,
                    str(draft['name']),
                    Relationship(rel),
                    draft.get('relationship_other_label'),
                )
            except (DuplicateSelfMemberError, InvalidPersonNameError, HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None
            return [StepDone('member', str(member.id), {'name': member.name})]

    def depends_on(self, ctx: Context, step: StepDone) -> str | None:
        member_id = UUID(step.target_id)
        member = ctx.db.scalar(
            select(HouseholdMember).where(HouseholdMember.id == member_id, HouseholdMember.user_id == ctx.user.id)
        )
        if member is None:
            return None
        if (rem := ctx.db.scalar(select(UserReminder).where(UserReminder.member_id == member_id).limit(1))):
            return rem.title or 'reminder'
        if (watch := ctx.db.scalar(select(MiraWatch).where(MiraWatch.member_id == member_id).limit(1))):
            return watch.skill_key or 'watch'
        if (goal := ctx.db.scalar(select(MiraGoalProfile).where(MiraGoalProfile.member_id == member_id).limit(1))):
            return goal.name or 'goal'
        if ctx.db.scalar(select(MiraPitch.id).where(MiraPitch.member_id == member_id).limit(1)):
            return 'pitch'
        if (promise := ctx.db.scalar(select(MiraPromise).where(MiraPromise.member_id == member_id).limit(1))):
            return promise.claim_key or 'promise'
        if (job := ctx.db.scalar(select(MiraJob).where(
            MiraJob.member_id == member_id, MiraJob.status.in_(('reading', 'needs', 'ready', 'done'))
        ).limit(1))):
            return job.kind
        if ctx.db.scalar(select(Import.id).where(Import.household_member_id == member_id).limit(1)):
            return 'statement'
        if ctx.db.scalar(select(AssetOwner.id).where(AssetOwner.household_member_id == member_id).limit(1)):
            return 'asset'
        if (folio := ctx.db.scalar(select(Folio).where(Folio.household_member_id == member_id).limit(1))):
            return folio.folio_number or 'folio'
        if (contact := ctx.db.scalar(select(Contact).where(
            Contact.household_member_id == member_id, Contact.deleted_at.is_(None)
        ).limit(1))):
            return contact.name or 'contact'
        if (doc := ctx.db.scalar(select(VaultDocument).where(
            VaultDocument.member_id == member_id, VaultDocument.deleted_at.is_(None)
        ).limit(1))):
            return doc.title or 'document'
        if ctx.db.scalar(select(JournalNoteLink.note_id).where(
            JournalNoteLink.kind == 'member', JournalNoteLink.target_id == str(member_id)
        ).limit(1)):
            return 'note'
        return None

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.import_.deletion import (
            ImportNotFoundError,
            MemberOwnsAssetError,
            MemberRemovalBlockedError,
            delete_member_portfolio,
        )

        with child_session(ctx.db) as work:
            try:
                delete_member_portfolio(work, ctx.user.id, UUID(step.target_id), remove_member=True)
            except (ImportNotFoundError, MemberOwnsAssetError, MemberRemovalBlockedError, HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None


recipe = MemberRecipe()
