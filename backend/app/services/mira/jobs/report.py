"""The report recipe: start a background report job via api/reports.py, and cancel or delete on undo."""
from __future__ import annotations

import asyncio
import threading
from uuid import UUID

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.models.user import HouseholdMember
from app.models.mira import MiraJob, MiraJobStep
from app.models.vault import VaultDocument
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.jobs import store
from app.services.mira.jobs.say import (
    fingerprint_hash,
    read_request,
    reject_pan,
    text_or_key,
    today_ist,
    validate_member,
)
from app.services.mira.schemas import Field, Need, Option, Row
from app.services.tax.report import available_tax_years

_REPORT_KINDS = ('tax', 'journal')


def _dispatch_background(job_id: str, user_id: UUID, kind: str, params: dict) -> None:
    from app.api.reports import _tasks

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        threading.Thread(
            target=lambda: asyncio.run(_run_and_remember(job_id, user_id, kind, params)),
            daemon=True,
        ).start()
        return
    task = loop.create_task(_run_and_remember(job_id, user_id, kind, params))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def _run_and_remember(job_id, user_id, kind, params):
    from app.api.reports import run_document
    from app.db.session import SessionLocal
    from app.services.export import jobs
    from app.services.vault.documents import delete_documents
    from app.services.admin.degraded import record_degraded
    await run_document(job_id, user_id, kind, params)
    receipt = jobs.read_job(job_id)
    if receipt is None or receipt.get('status') == 'preparing':
        record_degraded('mira', 'report_receipt_missing', 'jobs', 'Report completion receipt unavailable')
        return
    with SessionLocal() as db:
        saved = db.scalar(select(MiraJobStep).join(MiraJob).where(
            MiraJob.user_id == user_id, MiraJobStep.target_kind == 'report_job',
            MiraJobStep.target_id == job_id).with_for_update())
        if saved is None:
            record_degraded('mira', 'report_step_missing', 'jobs', 'Report completion step unavailable')
            return
        data = store.unseal(saved.before_encrypted)
        data['before'] = {'finished': True, 'document_id': receipt.get('saved_document_id')}
        saved.before_encrypted = store.seal(data)
        if saved.undone_at is not None and receipt.get('saved_document_id'):
            doc = db.get(VaultDocument, UUID(receipt['saved_document_id']))
            if doc and doc.user_id == user_id and doc.deleted_at is None:
                delete_documents(db, user_id=user_id, ids=[doc.id])
        db.commit()


class ReportRecipe:
    kind = 'report'

    def read(self, ctx: Context, source: Source) -> Draft:
        reject_pan(ctx, [source.text, source.rows])
        if source.text:
            parsed = read_request(source.text, ctx)
            if parsed and parsed.get('kind') == 'report':
                return parsed
        return {
            'kind': 'report',
            'member_id': None,
            'member_unsure': False,
            'report_kind': None,
            'tax_year': None,
            'which': 'all',
            'filter': {},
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
            elif key == 'report_kind':
                if value not in _REPORT_KINDS:
                    raise MiraError('not_found', ctx.language)
                updated['report_kind'] = value
            elif key == 'tax_year':
                updated['tax_year'] = value
            elif key == 'which':
                updated['which'] = value
            elif key == 'filter' and isinstance(value, dict):
                updated['filter'] = dict(value)
            elif key == 'params' and isinstance(value, dict):
                if 'tax_year' in value:
                    updated['tax_year'] = value['tax_year']
                if 'which' in value:
                    updated['which'] = value['which']
                if 'filter' in value and isinstance(value['filter'], dict):
                    updated['filter'] = dict(value['filter'])
                updated['params'] = dict(value)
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

        report_kind = draft.get('report_kind')
        years = available_tax_years(ctx.db, today=today_ist(ctx))
        tax_year = draft.get('tax_year') if draft.get('tax_year') in years else None
        if not tax_year and report_kind == 'tax' and len(years) == 1:
            tax_year = years[0]

        fields = [
            Field(
                key='report_kind',
                label=text_or_key(ctx, 'job.field.report_kind'),
                value=report_kind,
                kind='choice',
                options=[Option(key=k, label=text_or_key(ctx, f'job.report.{k}')) for k in _REPORT_KINDS],
                unsure=report_kind not in _REPORT_KINDS,
            ),
            Field(
                key='tax_year',
                label=text_or_key(ctx, 'job.field.year'),
                value=tax_year,
                kind='choice',
                options=[Option(key=y, label=y) for y in years] or None,
                unsure=report_kind == 'tax' and not tax_year,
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
        from app.api.reports import _create

        draft = preview.draft
        reject_pan(ctx, draft)
        kind = draft.get('report_kind')
        if kind not in _REPORT_KINDS:
            raise MiraError('failed', ctx.language)

        member_id = draft.get('member_id')
        if member_id:
            validate_member(ctx, member_id)

        if kind == 'tax':
            years = available_tax_years(ctx.db, today=today_ist(ctx))
            tax_year = draft.get('tax_year') or (years[0] if len(years) == 1 else None)
            if not tax_year:
                raise MiraError('failed', ctx.language)
            params: dict = {'tax_year': str(tax_year), 'for': member_id or 'family'}
        else:
            flt = dict(draft.get('filter') or {})
            if member_id and 'member_id' not in flt:
                flt['member_id'] = member_id
            params = {'which': draft.get('which') or 'all', 'filter': flt}

        try:
            created = _create(ctx.db, ctx.user, kind, params)
        except (HTTPException, ValueError):
            raise MiraError('failed', ctx.language) from None

        if isinstance(created, JSONResponse):
            code = 'busy' if created.status_code == 409 else 'limit_reached'
            raise MiraError(code, ctx.language)

        job_id, validated_params = created
        ctx.after_commit.append(lambda: _dispatch_background(job_id, ctx.user.id, kind, validated_params))
        return [StepDone('report_job', str(job_id), {'finished': False, 'document_id': None})]

    def undo(self, ctx: Context, step: StepDone) -> None:
        from app.services.export import jobs
        from app.services.vault.documents import delete_documents

        job = jobs.read_job(step.target_id)
        before = step.before or {}
        if job is None and not before.get('finished'):
            raise MiraError('failed', ctx.language)
        if job is not None and job.get('status') == 'preparing':
            jobs.request_cancel(step.target_id)
            return
        doc_id = before.get('document_id') or (job or {}).get('saved_document_id')
        if doc_id:
            try:
                doc = ctx.db.scalar(select(VaultDocument).where(VaultDocument.id == UUID(doc_id), VaultDocument.user_id == ctx.user.id))
                if doc is not None and doc.deleted_at is None:
                    delete_documents(ctx.db, user_id=ctx.user.id, ids=[doc.id])
            except (HTTPException, ValueError):
                raise MiraError('failed', ctx.language) from None


recipe = ReportRecipe()
