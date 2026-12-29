"""The papers recipe: sort uploaded drawer papers and file ready ones into the Vault."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from uuid import UUID, uuid4

import pypdfium2 as pdfium
from fastapi import HTTPException
from sqlalchemy import select

from app.models.consent import ConsentRecord
from app.models.enums import ConsentAction, ConsentPurpose
from app.models.journal import JournalNote
from app.models.mira import MiraJob
from app.models.stored_objects import StoredObject
from app.models.user import HouseholdMember
from app.models.vault import VaultDocument
from app.services.dashboard.member_details import require_member
from app.services.import_.preview_store import serialize
from app.services.journal.notes import create_note, soft_delete
from app.services.legal.consent import latest_state
from app.services.mira.errors import MiraError
from app.services.mira.jobs import store
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone, Upload
from app.services.mira.picture_rows import mask_sensitive_digits
from app.services.mira.schemas import Field, Need, Next, NextBlock, Open, Option, Paper, Row, SentenceBlock
from app.services.mira.skills.shared import line
from app.services.mira.sorter import sort_paper, normalize_indian_digits
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.doing import TEXTS
from app.services.settings import get_setting
from app.services.stored_objects import store as object_store
from app.services.vault import consent as vault_consent, storage as vault_storage, withdrawal
from app.services.vault.documents import DuplicateDocument, _no_pan, delete_documents, file_document
from app.services.vault.matching import match_owner
from app.services.vault.reading import Reading, WrongPassword, read_document, safety_check, unlock as unlock_pdf

_MAX_FILES = 20

_VAULT_KIND_MAP = {
    'gains report': 'gains',
    'nominee letter': 'nomination_ack',
    'demat statement': 'soa',
}


def _has_vault_permission(db, user_id: UUID) -> bool:
    if withdrawal.on_hold(db, user_id):
        return False
    try:
        doc = vault_consent.current_document(db, 'vault_storing')
    except vault_consent.NoPublishedText:
        return False
    state = latest_state(db, user_id).get(ConsentPurpose.VAULT_STORING)
    return state is not None and state.action == ConsentAction.GIVEN and state.document_version == doc.version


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


def _masked_line(text: str) -> str:
    # Masking turns Hindi digits into Latin ones; the sorter must still see that they were Hindi, to ask.
    masked = mask_sensitive_digits(text)
    return text if masked == normalize_indian_digits(text) else masked


def _lines_for_upload(upload: Upload, file_index: int, source_rows: list[dict], total_files: int, reading: Reading | None) -> list[str]:
    matched = [
        _masked_line(str(row.get('text', '')).strip())
        for row in source_rows
        if (
            row.get('picture') == file_index
            or row.get('name') == upload.name
            or row.get('paper') == upload.name
            or (total_files == 1 and row.get('picture') is None)
        )
        and str(row.get('text', '')).strip()
    ]
    if upload.mime == 'application/pdf' and (reading is None or not reading.locked):
        return [mask_sensitive_digits(ln) for ln in _pdf_lines(upload.data)] + matched
    return matched


def _already_in_vault(db, user_id: UUID, data: bytes) -> bool:
    duplicate = object_store.find_duplicate(db, owner_user_id=user_id, data=data)
    if duplicate is None:
        return False
    existing = db.scalar(
        select(VaultDocument.id)
        .join(StoredObject, VaultDocument.stored_object_id == StoredObject.id)
        .where(
            StoredObject.owner_user_id == user_id,
            StoredObject.content_hmac == duplicate.content_hmac,
            StoredObject.deleted_at.is_(None),
            VaultDocument.user_id == user_id,
            VaultDocument.deleted_at.is_(None),
        )
        .limit(1)
    )
    return existing is not None


def _read_one(
    ctx: Context,
    upload: Upload,
    file_index: int,
    key: str,
    matched_lines: list[str],
    total_files: int,
    password: str | None = None,
) -> tuple[dict, bytes]:
    masked_name = mask_sensitive_digits(upload.name)
    max_mb = get_setting(ctx.db, 'vault.upload_max_mb', 10)
    max_bytes = max_mb * vault_storage.MB
    base = {
        'id': key,
        'name': masked_name,
        'mime': upload.mime,
        'file_index': file_index,
        'has_file': True,
        'size': len(upload.data),
    }

    reason = safety_check(upload.data, upload.name, upload.mime, max_bytes=max_bytes)
    if reason == 'too_large':
        return {
            **base, 'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
            'note_key': 'job.paper_too_big', 'note_limit': max_mb, 'member_id': None, 'sure': False,
        }, upload.data
    if reason:
        return {
            **base, 'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
            'note_key': 'papers.left_out.unreadable', 'member_id': None, 'sure': False,
        }, upload.data

    reading: Reading | None = None
    data = upload.data
    if upload.mime == 'application/pdf':
        try:
            reading = read_document(data, upload.mime, password=password)
            if reading.locked:
                return {**base, 'mode': 'password', 'wrong': False, 'place': 'question',
                        'kind': 'policy', 'member_id': None, 'lines': matched_lines}, data
            if password is not None:
                data = unlock_pdf(data, password)
                unlock_reason = safety_check(data, upload.name, upload.mime, max_bytes=max_bytes)
                if unlock_reason == 'too_large':
                    return {
                        **base, 'size': len(data), 'mode': 'sorted', 'kind': 'photo of something else',
                        'place': 'left_out', 'note_key': 'job.paper_too_big', 'note_limit': max_mb,
                        'member_id': None, 'sure': False,
                    }, data
                if unlock_reason:
                    return {
                        **base, 'size': len(data), 'mode': 'sorted', 'kind': 'photo of something else',
                        'place': 'left_out', 'note_key': 'papers.left_out.unreadable',
                        'member_id': None, 'sure': False,
                    }, data
        except WrongPassword:
            return {**base, 'mode': 'password', 'wrong': True, 'place': 'question',
                    'kind': 'policy', 'member_id': None, 'lines': matched_lines}, data
        except Exception:
            return {**base, 'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
                    'note_key': 'papers.left_out.unreadable', 'member_id': None, 'sure': False}, data

    if upload.mime == 'application/pdf' and (reading is None or not reading.locked):
        lines = [mask_sensitive_digits(ln) for ln in _pdf_lines(data)] + matched_lines
    else:
        lines = list(matched_lines)

    sorted_paper = sort_paper(reading, lines)
    masked_issuer = mask_sensitive_digits(reading.issuer) if reading and reading.issuer else None

    member_id: str | None = None
    if reading is not None and sorted_paper.place != 'left_out':
        match = match_owner(ctx.db, user_id=ctx.user.id, reading=reading)
        if match.member_id is not None:
            require_member(ctx.db, ctx.user.id, match.member_id)
            member_id = str(match.member_id)

    refused = False
    if sorted_paper.place == 'vault':
        try:
            _no_pan((masked_name, masked_name, masked_issuer))
        except ValueError:
            refused = True
        if not refused and _already_in_vault(ctx.db, ctx.user.id, data):
            refused = True

    return {
        **base,
        'size': len(data),
        'mode': 'sorted',
        'kind': sorted_paper.kind,
        'place': 'left_out' if refused else sorted_paper.place,
        'note_key': 'job.paper_failed' if refused else (sorted_paper.note or None),
        'sure': sorted_paper.sure,
        'member_id': member_id,
        'amount': sorted_paper.amount,
        'amount_unsure': sorted_paper.amount_unsure,
        'issuer': masked_issuer,
        'period_from': reading.period_from.isoformat() if reading and reading.period_from else None,
        'period_to': reading.period_to.isoformat() if reading and reading.period_to else None,
        'pages': reading.pages if reading else None,
        'refused': refused,
    }, data


def _fingerprint(ctx: Context) -> str:
    queries = (
        select(HouseholdMember.__table__).where(HouseholdMember.user_id == ctx.user.id),
        select(VaultDocument.__table__).where(VaultDocument.user_id == ctx.user.id, VaultDocument.deleted_at.is_(None)),
        select(ConsentRecord.__table__).where(ConsentRecord.user_id == ctx.user.id),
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


def _note_doc(lines: list[str]) -> dict:
    paragraphs = [
        {'type': 'paragraph', 'content': [{'type': 'text', 'text': ln}]}
        for ln in lines if ln
    ]
    return {'type': 'doc', 'content': paragraphs or [{'type': 'paragraph'}]}


def _format_note(ctx: Context, doc: dict) -> str:
    note_key = doc.get('note_key') or 'papers.left_out.other'
    if note_key == 'job.paper_too_big':
        return line(ctx, TEXTS, 'job.paper_too_big', name=doc['name'], limit=doc.get('note_limit', 10))
    if note_key == 'job.paper_failed':
        return line(ctx, TEXTS, 'job.paper_failed', name=doc['name'])
    if note_key == 'job.is_statement':
        return line(ctx, TEXTS, 'job.is_statement', name=doc['name'])
    if note_key in TEXTS:
        return line(ctx, TEXTS, note_key)
    return note_key


class Papers:
    kind = 'papers'

    def read(self, ctx: Context, source: Source) -> Draft:
        if not source.files and not source.rows:
            raise MiraError('bad_file', ctx.language)
        if len(source.files) > _MAX_FILES:
            raise MiraError('bad_file', ctx.language)

        seen_hashes: set[str] = set()
        documents: list[dict] = []
        total_files = len(source.files)
        used_picture_indices: set[int] = set()

        for idx, upload in enumerate(source.files):
            digest = hashlib.sha256(upload.data).hexdigest()
            key = uuid4().hex
            masked_name = mask_sensitive_digits(upload.name)
            matched_lines = [
                _masked_line(str(row.get('text', '')).strip())
                for row in source.rows
                if (
                    row.get('picture') == idx
                    or row.get('name') == upload.name
                    or row.get('paper') == upload.name
                    or (total_files == 1 and row.get('picture') is None)
                )
                and str(row.get('text', '')).strip()
            ]
            if any(row.get('picture') == idx for row in source.rows):
                used_picture_indices.add(idx)

            if digest in seen_hashes:
                documents.append({
                    'id': key, 'name': masked_name, 'mime': upload.mime, 'file_index': idx,
                    'has_file': True, 'size': len(upload.data),
                    'mode': 'sorted', 'kind': 'photo of something else', 'place': 'left_out',
                    'note_key': 'papers.left_out.twice', 'member_id': None, 'sure': True,
                })
                continue
            seen_hashes.add(digest)
            doc, _ = _read_one(ctx, upload, idx, key, matched_lines, total_files)
            documents.append(doc)

        # Pictures without an uploaded file become note-only papers.
        fileless_groups: dict[int, list[str]] = {}
        for row in source.rows:
            pic_val = row.get('picture')
            if total_files > 0 and pic_val is None:
                continue
            pic_idx = int(pic_val) if pic_val is not None else 0
            if pic_idx in used_picture_indices and pic_idx < total_files:
                continue
            if pic_val is None and total_files == 0:
                pic_idx = 0
            text_val = _masked_line(str(row.get('text', '')).strip())
            if text_val:
                fileless_groups.setdefault(pic_idx, []).append(text_val)
            elif pic_idx not in fileless_groups:
                fileless_groups[pic_idx] = []

        if len(documents) + len(fileless_groups) > _MAX_FILES:
            raise MiraError('bad_file', ctx.language)

        for pic_idx in sorted(fileless_groups):
            lines = fileless_groups[pic_idx]
            sorted_paper = sort_paper(None, lines)
            key = uuid4().hex
            documents.append({
                'id': key,
                'name': f'Picture {pic_idx + 1}',
                'mime': 'text/plain',
                'has_file': False,
                'size': 0,
                'lines': lines,
                'mode': 'sorted',
                'kind': sorted_paper.kind,
                'place': sorted_paper.place,
                'note_key': sorted_paper.note or None,
                'sure': sorted_paper.sure,
                'member_id': None,
                'amount': sorted_paper.amount,
                'amount_unsure': sorted_paper.amount_unsure,
            })

        source.rows.clear()
        return {'documents': documents}

    def unlock(self, ctx: Context, draft: Draft, source: dict, password: str, paper_id: str | None) -> Draft:
        documents = list(draft['documents'])
        selected = next((doc for doc in documents if doc['mode'] == 'password'
                         and (paper_id is None or doc['id'] == paper_id)), None)
        if selected is None:
            raise MiraError('not_found', ctx.language)
        file_idx = selected['file_index']
        source_file = source['files'][file_idx]
        replacement, unlocked_bytes = _read_one(
            ctx,
            Upload(selected['name'], source_file['data'], selected['mime']),
            file_idx,
            selected['id'],
            selected.get('lines', []),
            len(source['files']),
            password=password,
        )
        if replacement.get('mode') != 'password' and unlocked_bytes != source_file['data']:
            source_file['data'] = unlocked_bytes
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
        has_permission = _has_vault_permission(ctx.db, ctx.user.id)
        used_bytes, limit_bytes, _ = vault_storage._usage(ctx.db, ctx.user.id, datetime.now(timezone.utc))
        running_bytes = used_bytes

        if not has_permission:
            perm_text = line(ctx, TEXTS, 'job.vault_permission')
            preview.needs = Need(kind='field', text=perm_text)
            preview.blocks.extend([
                SentenceBlock(type='sentence', plain=perm_text, text=perm_text),
                NextBlock(type='next', plain=perm_text, style='foot',
                          items=[Next(label=perm_text, do=Open(kind='open', href='/vault'))]),
            ])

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
                preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind=doc['kind'], place='left_out',
                                            person=None, note=_format_note(ctx, doc)))
                continue

            if doc['kind'] == 'statement' or doc['place'] == 'portfolio':
                has_statement = True
                preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind='statement', place='portfolio',
                                            person=person_name, note=line(ctx, TEXTS, 'job.is_statement', name=doc['name'])))
                continue

            if doc.get('has_file', True):
                doc_size = int(doc.get('size', 0))
                if running_bytes + doc_size > limit_bytes:
                    preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind=doc['kind'], place='left_out',
                                                person=None, note=line(ctx, TEXTS, 'job.paper_failed', name=doc['name'])))
                    continue
                running_bytes += doc_size

            if member_id is None:
                preview.papers.append(Paper(id=doc['id'], name=doc['name'], kind=doc['kind'], place='question',
                                            person=None, note=line(ctx, TEXTS, 'papers.whose')))
                if preview.needs is None:
                    preview.needs = Need(kind='person', paper_id=doc['id'],
                                         text=line(ctx, TEXTS, 'papers.whose'), options=person_options)
                continue

            if not doc.get('has_file', True):
                note_text = TEXTS['papers.note_only'][ctx.language][0] if 'papers.note_only' in TEXTS else 'papers.note_only'
            else:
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
        if not _has_vault_permission(ctx.db, ctx.user.id):
            raise MiraError('consent_needed', ctx.language)

        source_files: list[dict] = []
        running_job = ctx.db.scalar(
            select(MiraJob)
            .where(
                MiraJob.user_id == ctx.user.id,
                MiraJob.kind == 'papers',
                MiraJob.status == 'running',
                MiraJob.preview_hash == preview.fingerprint,
            )
            .limit(1)
        )
        if running_job is not None and running_job.preview_encrypted:
            source_files = store.unseal(running_job.preview_encrypted).get('source', {}).get('files', [])

        steps: list[StepDone] = []
        for doc in preview.draft['documents']:
            if doc.get('mode') != 'sorted' or doc.get('place') != 'vault' or not doc.get('member_id'):
                continue
            member_id = UUID(doc['member_id'])
            require_member(ctx.db, ctx.user.id, member_id)

            if not doc.get('has_file', True):
                note = create_note(
                    ctx.db,
                    user_id=ctx.user.id,
                    member_id=member_id,
                    type_key='free_note',
                    title=doc['name'],
                    body_doc=_note_doc(doc.get('lines', [])),
                    links=[],
                )
                steps.append(StepDone('journal_note', str(note.id), {'version': note.version, 'title': note.title}))
                continue

            file_idx = doc.get('file_index')
            if file_idx is None or file_idx >= len(source_files):
                continue
            data = source_files[file_idx]['data']
            vault_kind = _VAULT_KIND_MAP.get(doc['kind'], 'other')
            period_from = date.fromisoformat(doc['period_from']) if doc.get('period_from') else None
            period_to = date.fromisoformat(doc['period_to']) if doc.get('period_to') else None
            try:
                vault_doc = file_document(
                    ctx.db,
                    user_id=ctx.user.id,
                    data=data,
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
            except (DuplicateDocument, vault_storage.VaultFull, ValueError):
                continue
            steps.append(StepDone(
                'vault_document',
                str(vault_doc.id),
                {'member_id': str(vault_doc.member_id) if vault_doc.member_id else None, 'title': vault_doc.title},
            ))
        ctx.toast = line(ctx, TEXTS, 'papers.toast', count=len(steps))
        return steps

    def depends_on(self, ctx: Context, step: StepDone) -> str | None:
        before = step.before or {}
        if step.target_kind == 'vault_document':
            doc = ctx.db.scalar(select(VaultDocument).where(
                VaultDocument.id == UUID(step.target_id), VaultDocument.user_id == ctx.user.id,
            ))
            if doc is None or doc.deleted_at is not None:
                return None
            current_member = str(doc.member_id) if doc.member_id else None
            if current_member != before.get('member_id') or doc.title != before.get('title'):
                return doc.title
            return None
        if step.target_kind == 'journal_note':
            note = ctx.db.scalar(select(JournalNote).where(
                JournalNote.id == UUID(step.target_id), JournalNote.user_id == ctx.user.id,
            ))
            if note is None or note.deleted_at is not None:
                return None
            if note.version != before.get('version', 1) or note.title != before.get('title'):
                return note.title
            return None
        return None

    def undo(self, ctx: Context, step: StepDone) -> None:
        if step.target_kind == 'vault_document':
            doc = ctx.db.scalar(select(VaultDocument).where(
                VaultDocument.id == UUID(step.target_id), VaultDocument.user_id == ctx.user.id, VaultDocument.deleted_at.is_(None),
            ))
            if doc is not None:
                delete_documents(ctx.db, user_id=ctx.user.id, ids=[doc.id])
        elif step.target_kind == 'journal_note':
            note = ctx.db.scalar(select(JournalNote).where(
                JournalNote.id == UUID(step.target_id), JournalNote.user_id == ctx.user.id, JournalNote.deleted_at.is_(None),
            ))
            if note is not None:
                soft_delete(ctx.db, user_id=ctx.user.id, note_id=note.id)


recipe = Papers()
