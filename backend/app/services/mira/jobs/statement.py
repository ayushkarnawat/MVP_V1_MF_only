"""The statement recipe delegates parsing, matching, confirmation and deletion to the import page."""
import asyncio
import hashlib
from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID, uuid4, uuid5, NAMESPACE_OID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import ImportStatus, Relationship
from app.models.folio import Folio, normalise_folio_key
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.import_ import service, file_storage
from app.services.import_.confirm_people import AlreadyImportedError, confirm_people_import, _match_rows
from app.services.import_.deletion import delete_import
from app.services.import_.parser import ParseError, parse_cas_pdf_bytes
from app.services.import_.people_resolution import plan_people
from app.services.import_.schemas import PersonConfirmation, SchemeConfirmation
from app.services.mira.errors import MiraError
from app.services.mira.jobs import store
from app.services.mira.jobs.recipe import Preview, Source, StepDone, Upload
from app.services.mira.money_text import day
from app.services.mira.schemas import Need, Next, NextBlock, Open, Option, Paper, Row, SentenceBlock
from app.services.mira.skills.shared import line
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.doing import TEXTS
from app.services.vault.matching import match_owner
from app.services.vault.reading import read_document, safety_check, unlock, WrongPassword

# Injection point for the same optional client as the import services; tests always supply a stand-in.
client = None


class _Name(str):
    def __format__(self, form):
        if form in ('s', 'S'):
            value = str(self) + ("'" if self.endswith('s') else "'s")
            return value[:1].upper() + value[1:] if form == 'S' else value
        if form in ('ka', 'ke', 'ki', 'ko'):
            return str(self) + ' ' + {'ka': 'का', 'ke': 'के', 'ki': 'की', 'ko': 'को'}[form]
        return str(self)


def _text(ctx, key, **slots):
    if 'who' in slots:
        slots['who'] = _Name(slots['who'])
    return line(ctx, TEXTS, key, **slots)


def _sentence(text):
    return SentenceBlock(type='sentence', plain=text, text=text)


def _open(ctx, text, href):
    return NextBlock(type='next', plain=text, style='foot', items=[Next(label=text, do=Open(kind='open', href=href))])


def _read(ctx, upload, key, password=None):
    if safety_check(upload.data, upload.name, upload.mime, max_bytes=20 * 1024 * 1024):
        raise MiraError('bad_file', ctx.language)
    doc = {'id': key, 'name': upload.name, 'mime': upload.mime, 'pdf': upload.data}
    try:
        reading = read_document(upload.data, upload.mime, password=password)
        if reading.locked:
            return {**doc, 'mode': 'password', 'wrong': False}
        if reading.doc_class != 'cas':
            raise MiraError('bad_file', ctx.language)
        plain = unlock(upload.data, password or '')
        if safety_check(plain, upload.name, upload.mime, max_bytes=20 * 1024 * 1024):
            raise MiraError('bad_file', ctx.language)
        parsed = parse_cas_pdf_bytes(plain, '')
    except WrongPassword:
        return {**doc, 'mode': 'password', 'wrong': True}
    except ParseError as error:
        if error.code == 'wrong_password':
            return {**doc, 'mode': 'password', 'wrong': password is not None}
        if error.code in ('summary_cas', 'demat_cas'):
            return {**doc, 'mode': 'summary' if error.code == 'summary_cas' else 'demat'}
        raise MiraError('bad_file', ctx.language) from None
    match = match_owner(ctx.db, user_id=ctx.user.id, reading=reading)
    if match.member_id:
        require_member(ctx.db, ctx.user.id, match.member_id)
    return {**doc, 'mode': 'cas', 'parsed': parsed, 'member_id': str(match.member_id) if match.member_id else None,
            'opened': password is not None}


def _fingerprint(ctx, documents):
    members = select(HouseholdMember.id).where(HouseholdMember.user_id == ctx.user.id)
    folios = select(Folio.id).where(Folio.household_member_id.in_(members))
    codes = {s.amfi for doc in documents if doc['mode'] == 'cas' for s in doc['parsed'].schemes if s.amfi}
    schemes = select(Scheme.id).where((Scheme.amfi_code.in_(codes)) | Scheme.id.in_(
        select(Folio.scheme_id).where(Folio.id.in_(folios))))
    queries = (
        select(HouseholdMember.__table__).where(HouseholdMember.user_id == ctx.user.id),
        select(Import.__table__).where(Import.household_member_id.in_(members), Import.status == ImportStatus.CONFIRMED),
        select(Folio.__table__).where(Folio.id.in_(folios)),
        select(Transaction.__table__).where(Transaction.folio_id.in_(folios)),
        select(Scheme.__table__).where(Scheme.id.in_(schemes)),
        select(NavHistory.__table__).where(NavHistory.scheme_id.in_(schemes)),
    )
    rows = [sorted((dict(row) for row in ctx.db.execute(query).mappings()), key=lambda r: str(r)) for query in queries]
    # Reuse the typed encrypted-state codec, without persisting a second copy.
    from app.services.import_.preview_store import serialize
    import json
    return hashlib.sha256(json.dumps(serialize({'rows': rows}), sort_keys=True).encode()).hexdigest()


def _plans(ctx, parsed):
    me = ctx.db.scalar(select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id,
                                                    HouseholdMember.relationship == Relationship.SELF))
    from app.services.import_.people_resolution import resolve_self as match_self
    match = match_self(me, parsed.people) if me else None
    plans = plan_people(ctx.db, ctx.user.id, parsed.people, match.person_key if match else None)
    if any(plan.status == 'other_account' for plan in plans):
        raise MiraError('not_found', ctx.language)
    for plan in plans:
        if plan.member_id:
            require_member(ctx.db, ctx.user.id, plan.member_id)
    return plans


def _child_session(db):
    connection = db.connection()
    # sqlite3 does not BEGIN for SELECT. A real outer transaction must precede SAVEPOINT.
    if connection.dialect.name == 'sqlite' and not connection.connection.driver_connection.in_transaction:
        connection.exec_driver_sql('BEGIN')
    return Session(bind=connection, join_transaction_mode='create_savepoint', expire_on_commit=False)


def _cleanup(reference):
    try:
        file_storage.default_file_storage.delete(reference)
    except Exception:
        record_degraded('mira', 'job_file_cleanup', 'statement', 'Stored file cleanup failed')


class DeferredDeletes:
    def __init__(self, ctx):
        self.ctx = ctx

    def delete(self, reference):
        self.ctx.after_commit.append(lambda: _cleanup(reference))


class Statement:
    kind = 'statement'

    def read(self, ctx, source: Source):
        if not source.files or len(source.files) > 20:
            raise MiraError('bad_file', ctx.language)
        return {'documents': [_read(ctx, upload, uuid4().hex) for upload in source.files]}

    def unlock(self, ctx, draft, source, password, paper_id):
        documents = list(draft['documents'])
        selected = next((doc for doc in documents if doc['mode'] == 'password'
                         and (paper_id is None or doc['id'] == paper_id)), None)
        if selected is None:
            raise MiraError('not_found', ctx.language)
        replacement = _read(ctx, Upload(selected['name'], selected['pdf'], selected['mime']), selected['id'], password)
        return {**draft, 'documents': [replacement if doc['id'] == selected['id'] else doc for doc in documents]}

    def change_fields(self, ctx, draft, fields):
        result = dict(draft)
        if set(fields) == {'add_member'} and fields['add_member'] == 'yes':
            result['add_member'] = True
        else:
            raise MiraError('not_found', ctx.language)
        return result

    def select_person(self, ctx, draft, person):
        plans = [plan for doc in draft['documents'] if doc['mode'] == 'cas' for plan in _plans(ctx, doc['parsed'])]
        if person == 'add_member' and any(plan.member_id is None for plan in plans):
            return self.change_fields(ctx, draft, {'add_member': 'yes'})
        if person not in {str(plan.member_id) for plan in plans if plan.member_id}:
            raise MiraError('not_found', ctx.language)
        return {**draft, 'member_id': person}

    def preview(self, ctx, draft):
        documents = draft['documents']
        preview = Preview(draft=dict(draft), fingerprint=_fingerprint(ctx, documents))
        member_ids = set()
        added, skipped, pending = 0, 0, {}
        people = []
        for doc in documents:
            paper = Paper(id=doc['id'], name=doc['name'], kind='statement', place='portfolio', person=None,
                          note=_text(ctx, 'job.nothing_saved'))
            preview.papers.append(paper)
            if doc['mode'] == 'password':
                preview.needs = Need(kind='password', paper_id=doc['id'], text=_text(ctx,
                    'statement.password.wrong' if doc.get('wrong') else 'statement.password.ask'))
                paper.place = 'question'
                continue
            if doc['mode'] in ('summary', 'demat'):
                text = _text(ctx, 'statement.summary_only' if doc['mode'] == 'summary' else 'statement.demat')
                paper.place = 'left_out' if doc['mode'] == 'summary' else 'vault'
                preview.blocks.extend([_sentence(text), _open(ctx, text,
                    '/import' if doc['mode'] == 'summary' else '/vault')])
                # These files require a page action; Yes cannot import them.
                preview.needs = preview.needs or Need(kind='field', text=text, paper_id=doc['id'])
                continue
            parsed = doc['parsed']
            plans = _plans(ctx, parsed)
            known = [plan for plan in plans if plan.member_id]
            member_ids.update(str(plan.member_id) for plan in known)
            owner_id = doc.get('member_id') or (str(known[0].member_id) if len(known) == 1 else None)
            for plan in plans:
                if plan.member_id is None and not draft.get('add_member'):
                    preview.needs = preview.needs or Need(kind='person', paper_id=doc['id'],
                        text=_text(ctx, 'statement.stranger', name=plan.name),
                        options=[Option(key='add_member', label=COMMON['button.yes'][ctx.language][0])])
            owner = ctx.db.get(HouseholdMember, UUID(owner_id)) if owner_id else None
            if owner:
                require_member(ctx.db, ctx.user.id, owner.id)
                people.append(owner.name)
                paper.person = owner.name
                preview.draft['member_id'] = owner_id if len(documents) == 1 else None
            text = _text(ctx, 'statement.what', source=parsed.file_type.split('.')[-1])
            preview.steps.append(Row(label=text, mark='ok'))
            if parsed.statement_from and parsed.statement_to:
                preview.steps.append(Row(label=_text(ctx, 'statement.period', since=day(parsed.statement_from, ctx.language),
                                                     until=day(parsed.statement_to, ctx.language)), mark='ok'))
            if doc.get('opened'):
                preview.steps.append(Row(label=_text(ctx, 'statement.password'), mark='ok'))
            if owner:
                preview.steps.append(Row(label=_text(ctx, 'statement.yours' if owner.relationship == Relationship.SELF
                    else 'statement.other_member', who=owner.name), mark='ok'))
            page = asyncio.run(service.build_import_preview(parsed, doc['name'], doc['pdf'], client=client,
                db=ctx.db, user_id=ctx.user.id, household_member_id=UUID(owner_id) if owner_id else None))
            # The read-only page builder's RAM session is not durable until the import page starts it.
            page_state = service._preview_sessions.pop(page.session_id)
            by_person = {plan.person_key: plan for plan in plans}
            for index, scheme in enumerate(parsed.schemes):
                choice = page.schemes[index]
                if choice.identification == 'ask':
                    text = _text(ctx, 'say.one_thing', field=scheme.name)
                    preview.needs = preview.needs or Need(kind='field', text=text, paper_id=doc['id'])
                    preview.blocks.append(_open(ctx, text, '/import'))
                person = by_person.get(scheme.person_key)
                member_id = person.member_id if person else None
                saved_scheme = ctx.db.scalar(select(Scheme).where(Scheme.amfi_code == choice.suggested_amfi_code))
                folio = ctx.db.scalar(select(Folio).where(Folio.household_member_id == member_id,
                    Folio.folio_key == normalise_folio_key(scheme.folio), Folio.scheme_id == saved_scheme.id)) if saved_scheme and member_id else None
                key = folio.id if folio else uuid5(NAMESPACE_OID, str((member_id, scheme.key)))
                rows = [row for row in parsed.transactions if row.key == scheme.key]
                matched = _match_rows(ctx.db, key, rows, pending, dry_run=True)
                added += len(matched.inserts)
                skipped += len(rows) - len(matched.inserts) - len(matched.held)
            # Keep no page session or PAN claim before Yes.
            del page_state
        preview.person = ', '.join(dict.fromkeys(people)) or None
        preview.draft['member_ids'] = sorted(member_ids)
        preview.steps.extend([Row(label=_text(ctx, 'statement.already_here', count=skipped), mark='skip'),
            Row(label=_text(ctx, 'statement.new', count=added,
                           funds=len({scheme.key for doc in documents if doc['mode'] == 'cas' for scheme in doc['parsed'].schemes})), mark='ok')])
        return preview

    def do(self, ctx, preview):
        documents = preview.draft['documents']
        steps = []
        with _child_session(ctx.db) as work:
            for doc in documents:
                if doc['mode'] != 'cas':
                    raise MiraError('bad_file', ctx.language)
                plans = _plans(replace(ctx, db=work), doc['parsed'])
                member_id = doc.get('member_id') or next((str(plan.member_id) for plan in plans if plan.member_id), None)
                member = require_member(work, ctx.user.id, UUID(member_id)) if member_id else work.scalar(
                    select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id,
                                                HouseholdMember.relationship == Relationship.SELF))
                if member is None:
                    raise MiraError('not_found', ctx.language)
                try:
                    page = asyncio.run(service.start_import_session(work, ctx.user.id, member, doc['parsed'],
                        doc['name'], doc['pdf'], client=client))
                except service.ImportPromptError as error:
                    if error.code == 'member_not_in_file' and preview.draft.get('add_member'):
                        page = service.acknowledge_prompt(work, error.session_id, ctx.user.id, error.code)
                    else:
                        record_degraded('mira', 'statement_review_needed', 'statement', 'Import page review required')
                        raise MiraError('changed', ctx.language) from None

                def before_commit(transaction, ids):
                    for import_id in ids:
                        record = transaction.get(Import, import_id)
                        steps.append(StepDone('import', str(import_id), {'group': str(record.upload_group_id)}))
                        if record.file_reference:
                            reference = record.file_reference
                            ctx.after_rollback.append(lambda ref=reference: _cleanup(ref))

                try:
                    confirm_people_import(work, page.session_id, ctx.user.id,
                        [PersonConfirmation(person_key=person.person_key, accept_name_update=False) for person in page.people],
                        before_commit=before_commit)
                except AlreadyImportedError:
                    continue
            ctx.toast = _text(ctx, 'statement.toast', count=sum(work.get(Import, UUID(step.target_id)).new_transactions_count or 0
                for step in steps), who=preview.person or ', '.join(plan.name for plan in plans)) if steps else _text(ctx, 'statement.nothing_new')
            ctx.finish(work, steps)
            # A recipe's final receipt and all page-owned rows share the outer engine transaction.
            work.commit()
        return steps

    def depends_on(self, ctx, step):
        target = ctx.db.get(Import, UUID(step.target_id))
        if target is None:
            return None
        require_member(ctx.db, ctx.user.id, target.household_member_id)
        linked = select(TransactionImport.transaction_id).where(TransactionImport.import_id == target.id)
        later = ctx.db.scalar(select(Import).join(TransactionImport, TransactionImport.import_id == Import.id).where(
            TransactionImport.transaction_id.in_(linked), Import.id != target.id,
            Import.uploaded_at > target.uploaded_at).limit(1))
        if later is None:
            folios = select(Transaction.folio_id).where(Transaction.import_id == target.id)
            later = ctx.db.scalar(select(Import).join(Transaction, Transaction.import_id == Import.id).where(
                Transaction.folio_id.in_(folios), Import.uploaded_at > target.uploaded_at).limit(1))
        return _text(ctx, 'statement.what', source=later.source_cas_type.value if later.source_cas_type else '') if later else None

    def undo(self, ctx, step):
        with _child_session(ctx.db) as work:
            delete_import(work, ctx.user.id, UUID(step.target_id), 'single', storage=DeferredDeletes(ctx))


recipe = Statement()
