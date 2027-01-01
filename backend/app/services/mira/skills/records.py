"""Folio health, statement dates, Journal and Vault from the page services."""
from collections import Counter
from datetime import datetime, time
from decimal import Decimal
from io import BytesIO
from uuid import UUID
from zoneinfo import ZoneInfo

import pypdfium2 as pdfium
from fastapi import HTTPException
from pydantic import Field
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from sqlalchemy import func, select

from app.models.folio import Folio
from app.models.journal import JournalNoteLink
from app.models.reference import NavHistory
from app.services.folio_health.view import health_view
from app.services.freshness import family_freshness
from app.services.journal import notes, search
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day
from app.services.mira.registry import skill
from app.services.mira.skills.base import Figure, MemberIn, Quote, SkillResult, scope_for
from app.services.mira.skills.shared import line, missing_lines
from app.services.mira.status import load_status
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.records import TEXTS
from app.services.vault import documents as vault_docs, withdrawal


class TextIn(MemberIn):
    text: str = Field(min_length=1, max_length=500)


def _register(key, topic, covers, card=None, *, inputs=MemberIn, consent='mira'):
    examples = tuple(('en', f'{prefix} {topic}?') for prefix in (
        'Show', 'Can I see', 'Please show', 'Where can I see', 'Help me check',
        'Let me see', 'Tell me about', 'I want to check', 'Could you show', 'Help me understand')) + tuple(
        ('hi-en', f'{topic} {suffix}?') for suffix in ('dikhao', 'batao', 'kahan hai', 'dekhna hai', 'samjhao'))
    return skill(key=f'records.{key}', pack='records', version=1, inputs=inputs, consent=consent,
                 card=card, examples=examples, covers=covers)


def _now(ctx):
    return datetime.combine(ctx.today, time.min, ZoneInfo('Asia/Kolkata'))


@_register('folio_health', 'folio checks', 'Shows the same folio checks as Profile for the selected people.', 'profile-folio-health')
def folio_health(ctx, q):
    scope = scope_for(ctx, q)
    try:
        page = health_view(ctx.db, user_id=ctx.user.id, member_id=scope.member_id, now=_now(ctx))
    except HTTPException:
        raise MiraError('not_found', ctx.language) from None
    scoped_folios = [f for f in page.all_folios if f['member_id'] in scope.member_ids]
    if not scoped_folios:
        return SkillResult((), {}, (line(ctx, COMMON, 'state.empty'),), 'records.folio_health', {}, 'profile-folio-health')
    rows = []
    scoped_rows = [r for r in page.rows if r['member_id'] in scope.member_ids]
    for row in scoped_rows:
        rows.append({key: Figure(key, str(row[key]), 'text', row['member_name'], None, page.as_of)
                     for key in ('folio_id', 'fund_name', 'check', 'label', 'detail')})
    gap_rows = [r for r in scoped_rows if r.get('severity') != 'info' and not str(r.get('check', '')).endswith('_unknown')]
    # An unknown mobile number is normal in an ordinary statement: only the nominee and KYC belong in the sentence.
    unknown_rows = [r for r in scoped_rows if r.get('check') in ('nominee_unknown', 'kyc_unknown')]
    folio_count = len({r['folio_id'] for r in gap_rows})
    missing = list(missing_lines(ctx, scope))
    member_names = {f['member_name'] for f in scoped_folios}
    summary_count = sum(b['count'] for b in page.banners
                        if b.get('member_name') in member_names and b.get('kind') == 'unknown_summary')
    unknown_count = max(len({r['folio_id'] for r in unknown_rows}), summary_count)
    if unknown_count:
        missing.append(line(ctx, TEXTS, 'records.folio_health.unknown', count=str(unknown_count)))
    figures = []
    if folio_count or not unknown_count:
        figures.append(Figure('count', Decimal(folio_count), 'count', scope.member_name, None, page.as_of))
    if gap_rows:
        gap = Counter(r['label'] for r in gap_rows).most_common(1)[0][0]
        figures.append(Figure('gap', gap, 'text', scope.member_name, None, page.as_of))
    return SkillResult(tuple(figures), {'folios': tuple(rows)}, tuple(dict.fromkeys(missing)),
                       'records.folio_health', {'statement': page.as_of} if page.as_of else {}, 'profile-folio-health')


def _people(ctx, scope):
    rows = []
    for row in family_freshness(ctx.db, ctx.user.id, _now(ctx)):
        if row.member_id not in scope.member_ids:
            continue
        data = {'name': Figure('name', row.name, 'text', row.name, None, None),
                'member_id': Figure('member_id', str(row.member_id), 'text', row.name, None, None)}
        if row.freshness.last_date:
            data['statement_date'] = Figure('statement_date', row.freshness.last_date, 'date', row.name, None, row.freshness.last_date)
        rows.append(data)
    return tuple(rows)


@_register('freshness', 'statement dates', 'Shows page statement dates; old folios are identified by missing_folios, as in every other pack.')
def freshness(ctx, q):
    scope = scope_for(ctx, q)
    price_date = ctx.db.scalar(select(func.max(NavHistory.date)).where(NavHistory.scheme_id.in_(
        select(Folio.scheme_id).where(Folio.household_member_id.in_(scope.member_ids)))))
    figures = (Figure('price_date', price_date, 'date', scope.member_name, None, price_date),) if price_date else ()
    dates = {'nav': price_date} if price_date else {}
    return SkillResult(figures, {'people': _people(ctx, scope)}, missing_lines(ctx, scope), 'records.freshness', dates, None)


@_register('family', 'people in this view', 'Lists the selected family members and their statement dates, with each person as owner.')
def family(ctx, q):
    scope = scope_for(ctx, q)
    return SkillResult((), {'people': _people(ctx, scope)}, missing_lines(ctx, scope), 'records.family', {}, None)


@_register('journal', 'my journal notes', 'Quotes matching notes from your Journal word for word with a link to the note; needs Journal consent.',
           inputs=TextIn, consent='mira_journal')
def journal(ctx, q):
    if not load_status(ctx.db, ctx.user).consent['mira_journal']:
        raise MiraError('consent_needed', ctx.language)
    scope = scope_for(ctx, q)
    allowed = {str(mid) for mid in scope.member_ids}
    items = search.search_notes(ctx.db, user_id=ctx.user.id, q=q.text, member_id=q.member_id, today=ctx.today)
    if q.member_id is None:
        kept = []
        for item in items:
            linked = set(ctx.db.scalars(select(JournalNoteLink.target_id).where(
                JournalNoteLink.note_id == item.id, JournalNoteLink.kind == 'member')).all())
            if not linked or (linked & allowed):
                kept.append(item)
        items = kept
    if not items:
        return SkillResult((), {}, (line(ctx, TEXTS, 'records.journal.none'),), 'records.journal', {}, None)
    note = notes._owned(ctx.db, ctx.user.id, items[0].id)
    small = f'{note.title} · {day(note.note_date, ctx.language)}' if note.title else day(note.note_date, ctx.language)
    quote = Quote('note', note.body_text, small, f'/portfolio/mutual-funds/journal?note={note.id}')
    return SkillResult((Figure('date', note.note_date, 'date', scope.member_name, None, note.note_date),),
                       {}, (), 'records.journal', {}, None, quotes=(quote,))


def _pdf_pages(data: bytes) -> list[str]:
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(''):
            return []
        document = pdfium.PdfDocument(data)
        try:
            pages = len(document)
            if pages > 200:
                return []
            result = []
            for index in range(pages):
                page = document[index]
                try:
                    text_page = page.get_textpage()
                    try:
                        result.append(text_page.get_text_range())
                    finally:
                        text_page.close()
                finally:
                    page.close()
            return result
        finally:
            document.close()
    except (PdfReadError, pdfium.PdfiumError, ValueError, KeyError):
        return []


@_register('vault', 'my vault documents', 'Quotes matching text from your Vault documents word for word with document and page link; needs Vault consent.',
           inputs=TextIn, consent='mira_vault')
def vault(ctx, q):
    # The Vault's own routes refuse while it is held after a change of the family's head; Mira reads past them.
    if not load_status(ctx.db, ctx.user).consent['mira_vault'] or withdrawal.on_hold(ctx.db, ctx.user.id):
        raise MiraError('consent_needed', ctx.language)
    scope = scope_for(ctx, q)
    docs = vault_docs.list_documents(ctx.db, user_id=ctx.user.id, member_id=q.member_id, kind=None)
    if q.member_id is None:
        allowed = set(scope.member_ids)
        docs = [d for d in docs if d.member_id in allowed or any(UUID(mid) in allowed for mid in (d.member_ids or ()))
                or (d.member_id is None and not d.member_ids)]
    tokens = [t for t in q.text.casefold().split() if t]
    scan_doc = None
    for doc in docs:
        data, mime, _ = vault_docs.stream_document(ctx.db, user_id=ctx.user.id, document_id=doc.id)
        if mime != 'application/pdf':
            if scan_doc is None:
                scan_doc = doc
            continue
        pages = _pdf_pages(data)
        if not any(p.strip() for p in pages):
            if scan_doc is None:
                scan_doc = doc
            continue
        for page_num, page_text in enumerate(pages, start=1):
            lowered = page_text.casefold()
            if (tokens and all(tok in lowered for tok in tokens)) or (q.text.casefold() in doc.title.casefold() and page_text.strip()):
                quote = Quote('paper', page_text.strip(), f'{doc.title}, p. {page_num}',
                              f'/portfolio/mutual-funds/vault?document={doc.id}&page={page_num}')
                figures = (Figure('document', doc.title, 'text', scope.member_name, None, None),
                           Figure('page', str(page_num), 'text', scope.member_name, None, None))
                return SkillResult(figures, {}, (), 'records.vault', {}, None, quotes=(quote,))
    if scan_doc is not None:
        return SkillResult((), {}, (line(ctx, TEXTS, 'records.vault.scan', document=scan_doc.title),), 'records.vault', {}, None)
    return SkillResult((), {}, (line(ctx, TEXTS, 'records.vault.none'),), 'records.vault', {}, None)
