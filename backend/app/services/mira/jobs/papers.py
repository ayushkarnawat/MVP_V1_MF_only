"""The papers recipe: sort uploaded drawer papers and file ready ones into the Vault."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from uuid import UUID, uuid4

import pypdfium2 as pdfium
from fastapi import HTTPException
from sqlalchemy import select

from app.models.user import HouseholdMember
from app.models.vault import VaultDocument
from app.services.dashboard.member_details import require_member
from app.services.import_.preview_store import serialize
from app.services.mira.errors import MiraError
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone, Upload
from app.services.mira.schemas import Field, Need, Next, NextBlock, Open, Option, Paper, Row
from app.services.mira.skills.shared import line
from app.services.mira.sorter import sort_paper
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.doing import TEXTS
from app.services.vault.documents import DuplicateDocument, file_document, delete_documents
from app.services.vault.matching import match_owner
from app.services.vault.reading import Reading, WrongPassword, read_document, safety_check, unlock as unlock_pdf

_MAX_FILES = 20
_MAX_BYTES = 20 * 1024 * 1024

_VAULT_KIND_MAP = {
    'gains report': 'gains',
    'nominee letter': 'nomination_ack',
    'demat statement': 'soa',
}


def _pdf_lines(data: bytes) -> list[str]:
    try:
        document = pdfium.PdfDocument(data)
    except Exception:
        return []
    try:
        chunks: list[str] = []
        for index in range(len(document)):
            page = document[index]
            try:
                text_page = page.get_textpage()
                try:
                    chunks.append(text_page.get_text_range())
                finally:
                    text_page.close()
            finally:
                page.close()
        return [ln.strip() for ln in '\n'.join(chunks).splitlines() if ln.strip()]
    finally:
        document.close()


def _lines_for_upload(upload: Upload, source_rows: list[dict], total_files: int, reading: Reading | None) -> list[str]:
    matched = [
        str(row.get('text', '')).strip()
        for row in source_rows
        if (row.get('name') == upload.name or row.get('paper') == upload.name or total_files == 1)
        and str(row.get('text', '')).strip()
    ]
    if upload.mime == 'application/pdf' and (reading is None or not reading.locked):
        return _pdf_lines(upload.data) + matched
    return matched


def _read_one(ctx: Context, upload: Upload, key: str, source_rows: list[dict], total_files: int, password: str | None = None) -> dict:
    base = {'id': key, 'name': upload.name, 'mime': upload.mime, 'data': upload.data}
    if safety_check(upload.data, upload.name, upload.mime, max_bytes=_MAX_BYTES):
        return {**base, 'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
                'note_key': 'papers.left_out.unreadable', 'member_id': None, 'sure': False}

    reading: Reading | None = None
    data = upload.data
    if upload.mime == 'application/pdf':
        try:
            reading = read_document(data, upload.mime, password=password)
            if reading.locked:
                return {**base, 'mode': 'password', 'wrong': False, 'place': 'question',
                        'kind': 'policy', 'member_id': None}
            if password is not None:
                data = unlock_pdf(data, password)
                if safety_check(data, upload.name, upload.mime, max_bytes=_MAX_BYTES):
                    return {**base, 'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
                            'note_key': 'papers.left_out.unreadable', 'member_id': None, 'sure': False}
        except WrongPassword:
            return {**base, 'mode': 'password', 'wrong': True, 'place': 'question',
                    'kind': 'policy', 'member_id': None}
        except Exception:
            return {**base, 'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
                    'note_key': 'papers.left_out.unreadable', 'member_id': None, 'sure': False}

    lines = _lines_for_upload(Upload(upload.name, data, upload.mime), source_rows, total_files, reading)
    sorted_paper = sort_paper(reading, lines)

    member_id: str | None = None
    if reading is not None and sorted_paper.place != 'left_out':
        match = match_owner(ctx.db, user_id=ctx.user.id, reading=reading)
        if match.member_id is not None:
            require_member(ctx.db, ctx.user.id, match.member_id)
            member_id = str(match.member_id)

    return {
        **base,
        'data': data,
        'mode': 'sorted',
        'kind': sorted_paper.kind,
        'place': sorted_paper.place,
        'note_key': sorted_paper.note or None,
        'sure': sorted_paper.sure,
        'member_id': member_id,
        'amount': sorted_paper.amount,
        'amount_unsure': sorted_paper.amount_unsure,
        'issuer': reading.issuer if reading else None,
        'period_from': reading.period_from.isoformat() if reading and reading.period_from else None,
        'period_to': reading.period_to.isoformat() if reading and reading.period_to else None,
        'pages': reading.pages if reading else None,
    }


def _fingerprint(ctx: Context) -> str:
    queries = (
        select(HouseholdMember.__table__).where(HouseholdMember.user_id == ctx.user.id),
        select(VaultDocument.__table__).where(VaultDocument.user_id == ctx.user.id, VaultDocument.deleted_at.is_(None)),
    )
    rows = [sorted((dict(row) for row in ctx.db.execute(q).mappings()), key=lambda r: str(r)) for q in queries]
    return hashlib.sha256(json.dumps(serialize({'rows': rows}), sort_keys=True).encode()).hexdigest()


def _validate_member(ctx: Context, member_id: str) -> str:
    try:
        uid = UUID(str(member_id))
        require_member(ctx.db, ctx.user.id, uid)
    except (ValueError, HTTPException):
        raise MiraError('not_found', ctx.language) from None
    return str(uid)


class Papers:
    kind = 'papers'

    def read(self, ctx: Context, source: Source) -> Draft:
        if not source.files or len(source.files) > _MAX_FILES:
            raise MiraError('bad_file', ctx.language)
        seen_hashes: set[str] = set()
        documents: list[dict] = []
        total = len(source.files)
        for upload in source.files:
            digest = hashlib.sha256(upload.data).hexdigest()
            key = uuid4().hex
            if digest in seen_hashes:
                documents.append({
                    'id': key, 'name': upload.name, 'mime': upload.mime, 'data': upload.data,
                    'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
                    'note_key': 'papers.left_out.twice', 'member_id': None, 'sure': True,
                })
                continue
            seen_hashes.add(digest)
            documents.append(_read_one(ctx, upload, key, source.rows, total))
        return {'documents': documents, 'rows': source.rows}

    def unlock(self, ctx: Context, draft: Draft, source: dict, password: str, paper_id: str | None) -> Draft:
        documents = list(draft['documents'])
        selected = next((doc for doc in documents if doc['mode'] == 'password'
                         and (paper_id is None or doc['id'] == paper_id)), None)
        if selected is None:
            raise MiraError('not_found', ctx.language)
        replacement = _read_one(
            ctx,
            Upload(selected['name'], selected['data'], selected['mime']),
            selected['id'],
            draft.get('rows', []),
            len(documents),
            password=password,
        )
        return {**draft, 'documents': [replacement if doc['id'] == selected['id'] else doc for doc in documents]}

    def select_person(self, ctx: Context, draft: Draft, person: str) -> Draft:
        member_id = _validate_member(ctx, person)
        documents = [dict(doc) for doc in draft['documents']]
        target = next((doc for doc in documents if doc.get('place') == 'vault' and not doc.get('member_id')), None)
        if target is None:
            raise MiraError('not_found', ctx.language)
        target['member_id'] = member_id
        return {**draft, 'documents': documents}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        documents = [dict(doc) for doc in draft['documents']]
        by_id = {doc['id']: doc for doc in documents}
        for key, value in fields.items():
            if key.startswith('amount_'):
                doc_id = key[len('amount_'):]
                if doc_id not in by_id:
                    raise MiraError('not_found', ctx.language)
                by_id[doc_id]['amount'] = value
                by_id[doc_id]['amount_unsure'] = False
            elif key.startswith('person_'):
                doc_id = key[len('person_'):]
                if doc_id not in by_id:
                    raise MiraError('not_found', ctx.language)
                by_id[doc_id]['member_id'] = _validate_member(ctx, value)
            elif key == 'person':
                return self.select_person(ctx, draft, value)
            else:
                raise MiraError('not_found', ctx.language)
        return {**draft, 'documents': documents}

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        documents = draft['documents']
        members = list(ctx.db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id).order_by(HouseholdMember.created_at)))
        member_names = {str(m.id): m.name for m in members}
        person_options = [Option(key=str(m.id), label=m.name) for m in members]

        preview = Preview(draft=dict(draft), fingerprint=_fingerprint(ctx))
        member_ids: set[str] = set()
        has_statement = False

        for doc in documents:
            member_id = doc.get('member_id')
            if member_id:
                member_ids.add(member_id)
            person_name = member_names.get(member_id) if member_id else None

            if doc['mode'] == 'password':
                preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind=doc['kind'], place='question',
                                            person=None, note=line(ctx, TEXTS, 'job.nothing_saved')))
                if preview.needs is None:
                    preview.needs = Need(
                        kind='password',
                        paper_id=doc['id'],
                        text=line(ctx, TEXTS, 'statement.password.wrong' if doc.get('wrong') else 'statement.password.ask'),
                    )
                continue

            if doc['place'] == 'left_out':
                note_key = doc.get('note_key') or 'papers.left_out.other'
                preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind=doc['kind'], place='left_out',
                                            person=None, note=line(ctx, TEXTS, note_key)))
                continue

            if doc['kind'] == 'statement' or doc['place'] == 'portfolio':
                has_statement = True
                preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind='statement', place='portfolio',
                                            person=person_name, note=line(ctx, TEXTS, 'job.nothing_saved')))
                continue

            if member_id is None:
                preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind=doc['kind'], place='question',
                                            person=None, note=line(ctx, TEXTS, 'papers.whose')))
                if preview.needs is None:
                    preview.needs = Need(kind='person', paper_id=doc['id'],
                                         text=line(ctx, TEXTS, 'papers.whose'), options=person_options)
                continue

            note_text = line(ctx, TEXTS, 'job.nothing_saved')
            preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind=doc['kind'], place='vault',
                                        person=person_name, note=note_text))

            if doc.get('amount') is not None:
                field_key = f"amount_{doc['id']}"
                unsure = bool(doc.get('amount_unsure'))
                preview.fields.append(Field(key=field_key, label=doc['name'], value=doc['amount'],
                                            kind='money', unsure=unsure))
                if unsure and preview.needs is None:
                    preview.needs = Need(kind='field', key=field_key, paper_id=doc['id'],
                                         text=line(ctx, TEXTS, 'say.one_thing', field=doc['name']))

        if has_statement:
            label = COMMON['button.add_statement'][ctx.language][0]
            preview.blocks.append(NextBlock(type='next', plain=label, style='foot',
                                            items=[Next(label=label, do=Open(kind='open', href='/import'))]))

        preview.draft['member_ids'] = sorted(member_ids)
        preview.person = ', '.join(dict.fromkeys(member_names[mid] for mid in member_ids if mid in member_names)) or None
        preview.steps = [Row(label=line(ctx, TEXTS, 'papers.sorted', count=len(documents)), mark='ok')]
        return preview

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        steps: list[StepDone] = []
        for doc in preview.draft['documents']:
            if doc.get('mode') != 'sorted' or doc.get('place') != 'vault' or not doc.get('member_id'):
                continue
            member_id = UUID(doc['member_id'])
            require_member(ctx.db, ctx.user.id, member_id)
            vault_kind = _VAULT_KIND_MAP.get(doc['kind'], 'other')
            period_from = date.fromisoformat(doc['period_from']) if doc.get('period_from') else None
            period_to = date.fromisoformat(doc['period_to']) if doc.get('period_to') else None
            try:
                vault_doc = file_document(
                    ctx.db,
                    user_id=ctx.user.id,
                    data=doc['data'],
                    name=doc['name'],
                    mime=doc['mime'],
                    kind=vault_kind,
                    source='upload',
                    member_id=member_id,
                    title=doc['name'],
                    issuer=doc.get('issuer'),
                    period_from=period_from,
                    period_to=period_to,
                    pages=doc.get('pages'),
                )
            except DuplicateDocument:
                continue
            steps.append(StepDone('vault_document', str(vault_doc.id), None))
        ctx.toast = line(ctx, TEXTS, 'papers.toast', count=len(steps))
        return steps

    def undo(self, ctx: Context, step: StepDone) -> None:
        delete_documents(ctx.db, user_id=ctx.user.id, ids=[UUID(step.target_id)])


recipe = Papers()
