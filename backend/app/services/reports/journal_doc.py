from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select

from app.models.journal import JournalNote, JournalNoteLink, JournalNoteType
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.dashboard.member_details import require_member
from app.services.journal.doc import doc_text
from app.services.journal.notes import list_versions
from app.services.journal.search import CollectionFilter, search_notes
from app.services.journal.types import BUILTIN_TYPES
from app.services.reports.document import KvBlock, NoteBlock, PrintDocument, PrintPart, TableBlock, TextBlock
from app.services.reports.tax_doc import STANDARD_LINE, clean_text


class JournalParams(BaseModel):
    model_config = ConfigDict(extra='forbid')
    which: Literal['view', 'selected', 'all']
    filter: CollectionFilter = Field(default_factory=CollectionFilter)
    note_ids: list[UUID] = Field(default_factory=list)
    chapter: bool = True
    tag_index: bool = True
    fund_snapshots: bool = True
    versions: bool = False


def today_ist():
    return datetime.now(ZoneInfo('Asia/Kolkata')).date()


def _notes(db, user, values):
    if values.which == 'selected':
        ids = list(dict.fromkeys(values.note_ids))
        notes = list(db.scalars(select(JournalNote).where(JournalNote.user_id == user.id,
                          JournalNote.id.in_(ids), JournalNote.deleted_at.is_(None))))
        if len(notes) != len(ids):
            raise HTTPException(404, 'Not found.')
    else:
        filters = values.filter if values.which == 'view' else CollectionFilter()
        found = search_notes(db, user_id=user.id, today=today_ist(), **filters.model_dump())
        notes = list(db.scalars(select(JournalNote).where(JournalNote.user_id == user.id,
                                JournalNote.id.in_([n.id for n in found]))))
    return sorted(notes, key=lambda n: (n.note_date, n.created_at, str(n.id)))


def journal_params(db, user, params: dict) -> dict:
    try:
        values = JournalParams.model_validate({k: v for k, v in params.items() if k != '_member_ids'})
    except ValidationError:
        raise HTTPException(422, 'invalid_report_params') from None
    if values.filter.member_id is not None:
        require_member(db, user.id, values.filter.member_id)
    if values.which == 'selected' and not values.note_ids:
        raise HTTPException(422, 'invalid_report_params')
    notes = _notes(db, user, values)
    links = set(db.scalars(select(JournalNoteLink.target_id).where(
        JournalNoteLink.note_id.in_([n.id for n in notes]), JournalNoteLink.kind == 'member')))
    members = list(db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == user.id)
                             .order_by(HouseholdMember.created_at, HouseholdMember.id)))
    result = values.model_dump(mode='json')
    result['_member_ids'] = [str(mid) for mid in members if not links or str(mid) in links]
    return result


def report_member_ids(params: dict) -> list[UUID]:
    return [UUID(value) for value in params['_member_ids']]


def _captured_blocks(body, snapshots):
    found = []
    def walk(node):
        if isinstance(node, dict):
            if node.get('type') == 'fundBlock':
                found.append(node.get('attrs', {}))
            for child in node.get('content', []):
                walk(child)
    walk(body)
    def saved(value):
        if isinstance(value, dict):
            if 'scheme_id' in value and any(k in value for k in ('nav', 'value', 'units')):
                found.append(value)
            else:
                for child in value.values():
                    saved(child)
        elif isinstance(value, list):
            for child in value:
                saved(child)
    saved(snapshots)
    return found


def _body_blocks(db, body, snapshots, include_snapshots):
    blocks = [TextBlock(text=clean_text(doc_text(body)))]
    if include_snapshots:
        seen = set()
        for captured in _captured_blocks(body, snapshots):
            key = tuple(str(captured.get(k, '')) for k in ('scheme_id', 'captured_on', 'nav', 'value', 'units'))
            if key in seen:
                continue
            seen.add(key)
            try:
                scheme = db.get(Scheme, UUID(str(captured.get('scheme_id'))))
            except ValueError:
                scheme = None
            blocks.append(KvBlock(items=[('Fund', clean_text(scheme.name) if scheme else ''),
                ('Captured on', clean_text(str(captured.get('captured_on') or ''))),
                *[(label, clean_text(str(captured.get(field) or ''))) for field, label in
                  (('nav', 'NAV'), ('value', 'Value'), ('units', 'Units'))]]))
    return blocks


def build_journal_document(db, user, params: dict, progress) -> PrintDocument:
    params = journal_params(db, user, params)
    values = JournalParams.model_validate({k: v for k, v in params.items() if k != '_member_ids'})
    notes = _notes(db, user, values)
    parts, chapter, tags = [], [], {}
    for i, note in enumerate(notes):
        title = clean_text(note.title)
        progress(title, i, len(notes))
        custom = db.get(JournalNoteType, note.custom_type_id) if note.custom_type_id else None
        type_name = custom.name if custom else next((t.label for t in BUILTIN_TYPES if t.key == note.type), note.type)
        scheme_ids = db.scalars(select(JournalNoteLink.target_id).where(
            JournalNoteLink.note_id == note.id, JournalNoteLink.kind == 'scheme')).all()
        funds = []
        for scheme_id in scheme_ids:
            try:
                scheme = db.get(Scheme, UUID(scheme_id))
            except ValueError:
                scheme = None
            if scheme:
                funds.append(clean_text(scheme.name))
        blocks = [KvBlock(items=[('Date', note.note_date.isoformat()), ('Type', clean_text(type_name)),
            ('Tags', ', '.join(clean_text(tag) for tag in note.tags)), ('Funds', ', '.join(sorted(funds)))])]
        blocks.extend(_body_blocks(db, note.body_json, note.snapshots, values.fund_snapshots))
        if values.versions:
            versions = list_versions(db, user_id=user.id, note_id=note.id)
            if versions:
                blocks.append(TextBlock(text='Earlier versions of edited notes'))
            for version in versions:
                if version.version >= note.version:
                    continue
                blocks.extend([TextBlock(text=f'Version {version.version} · {version.saved_at.isoformat()}'),
                               TextBlock(text=clean_text(version.title))])
                blocks.extend(_body_blocks(db, version.body_json, None, values.fund_snapshots))
        if values.chapter:
            chapter.extend([TextBlock(text=title), *blocks])
        else:
            parts.append(PrintPart(heading=title, blocks=blocks))
        for tag in sorted(set(note.tags)):
            tags.setdefault(clean_text(tag), []).append(title)
        progress(title, i+1, len(notes))
    if values.chapter:
        parts.append(PrintPart(heading='Journal chapter', blocks=chapter))
    if values.tag_index:
        parts.append(PrintPart(heading='Tag index', blocks=[TableBlock(columns=['Tag', 'Notes'],
            rows=[[tag, '\n'.join(titles)] for tag, titles in sorted(tags.items())])]))
    if parts:
        parts[0].blocks.append(NoteBlock(text=STANDARD_LINE))
    scope = {'view': 'View', 'selected': 'Selected', 'all': 'All'}[values.which]
    count = len(notes)
    return PrintDocument(kind='journal', title='Journal notes', subtitle=scope,
        file_name=f'Journal-notes_{scope}_{today_ist().isoformat()}.pdf', parts=parts,
        chips=[f'{count} '+('note' if count == 1 else 'notes')])
