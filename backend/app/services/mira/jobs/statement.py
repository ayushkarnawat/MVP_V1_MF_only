"""The statement recipe delegates parsing, matching, confirmation and deletion to the import page."""
import asyncio
import hashlib
from copy import deepcopy
from dataclasses import replace
from functools import lru_cache
from uuid import UUID, uuid4, uuid5, NAMESPACE_OID

from sqlalchemy import select, func, and_
from sqlalchemy.orm import Session
from fastapi import BackgroundTasks

from app.models.consent import ConsentRecord
from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose, ImportStatus, Relationship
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
from app.services.import_.deletion import delete_import, removed_with_last_import
from app.services.import_.name_match import compare_names
from app.services.import_.parser import STAMP_DUTY_RATE, ParseError, parse_cas_pdf_bytes
from app.services.import_.people_resolution import plan_people
from app.services.import_.schemas import PersonConfirmation
from app.services.legal.consent import record_consent
from app.services.legal.registry import current_document
from app.services.mira.errors import MiraError
from app.services.mira.picture_rows import mask_sensitive_digits
from app.services.mira.jobs.undo import added_for_person
from app.services.mira.jobs.recipe import Preview, Source, StepDone, Upload
from app.services.mira.money_text import day
from app.services.mira.schemas import Need, Next, NextBlock, Open, Option, Paper, Row, SentenceBlock
from app.services.mira.skills.shared import line
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.doing import TEXTS
from app.services.tax.classes import TaxClass
from app.services.tax.rules import NoTaxRule, rule_for
from app.services.vault.matching import match_owner
from app.services.vault.reading import read_document, safety_check, WrongPassword

ONCE = 'mira_statements_once'     # the surface of the one-time answer; the column holds any short name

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


def _stamp_rate(db):
    """The rate of the purchase date, read as the import page reads it."""
    @lru_cache(maxsize=None)
    def rate_on(on):
        try:
            rate = rule_for(db, TaxClass.EQUITY_ORIENTED, on).stamp_duty_rate
        except NoTaxRule:
            return STAMP_DUTY_RATE
        return rate if rate is not None else STAMP_DUTY_RATE
    return rate_on


def _authorised(ctx) -> bool:
    """The person said once, to Mira, that they may share statements here. The Import page's tick is for one file
    only, so it does not count. A new wording, or Mira's own consent taken back and given again, asks once more."""
    document = current_document(ConsentDocumentType.PAN_DISCLAIMER)
    given = ctx.db.scalar(select(ConsentRecord.recorded_at).where(
        ConsentRecord.user_id == ctx.user.id, ConsentRecord.document_type == document.document_type,
        ConsentRecord.document_version == document.version, ConsentRecord.surface == ONCE,
        ConsentRecord.action == ConsentAction.GIVEN).order_by(ConsentRecord.recorded_at.desc()).limit(1))
    taken_back = ctx.db.scalar(select(ConsentRecord.recorded_at).where(
        ConsentRecord.user_id == ctx.user.id, ConsentRecord.purpose_code == ConsentPurpose.MIRA,
        ConsentRecord.action == ConsentAction.WITHDRAWN).order_by(ConsentRecord.recorded_at.desc()).limit(1))
    return given is not None and (taken_back is None or given > taken_back)


def _hold(ctx, upload, key):
    """Kept closed until the person has said that they may share it."""
    if safety_check(upload.data, upload.name, upload.mime, max_bytes=20 * 1024 * 1024):
        raise MiraError('bad_file', ctx.language)
    return {'id': key, 'name': mask_sensitive_digits(upload.name), 'mime': upload.mime, 'pdf': upload.data, 'mode': 'authorise'}


def _read(ctx, upload, key, password=None):
    if safety_check(upload.data, upload.name, upload.mime, max_bytes=20 * 1024 * 1024):
        raise MiraError('bad_file', ctx.language)
    doc = {'id': key, 'name': mask_sensitive_digits(upload.name), 'mime': upload.mime, 'pdf': upload.data}
    try:
        reading = read_document(upload.data, upload.mime, password=password)
        if reading.locked:
            return {**doc, 'mode': 'password', 'wrong': False}
        parsed = parse_cas_pdf_bytes(upload.data, password or '', stamp_rate=_stamp_rate(ctx.db))
        if reading.doc_class != 'cas':
            raise MiraError('bad_file', ctx.language)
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
    prices = select(NavHistory.scheme_id, func.count().label('count'), func.max(NavHistory.date).label('newest')).where(
        NavHistory.scheme_id.in_(schemes)).group_by(NavHistory.scheme_id).subquery()
    queries = (
        select(HouseholdMember.__table__).where(HouseholdMember.user_id == ctx.user.id),
        select(Import.__table__).where(Import.household_member_id.in_(members), Import.status == ImportStatus.CONFIRMED),
        select(Folio.__table__).where(Folio.id.in_(folios)),
        select(Transaction.__table__).where(Transaction.folio_id.in_(folios)),
        select(Scheme.__table__).where(Scheme.id.in_(schemes)),
        select(prices, NavHistory.nav).join(NavHistory, and_(NavHistory.scheme_id == prices.c.scheme_id,
                                                          NavHistory.date == prices.c.newest)),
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
    for plan in plans:
        if plan.member_id:
            require_member(ctx.db, ctx.user.id, plan.member_id)
    return plans


def _needs_page(ctx, plans, people, seen) -> bool:
    """Someone Mira must not add or decide on: held by another account, or a second person with the name of a member
    (or of someone else in the same job). The import page asks about these."""
    if any(plan.status == 'other_account' for plan in plans):
        return True
    members = list(ctx.db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == ctx.user.id)))
    for plan in plans:
        if plan.member_id is None and any(_same_name(plan.name, member.name) for member in members):
            return True
        # `seen` holds the people of the earlier files of this job; two PANs under one name are never one person.
        pan = next((person.pan for person in people if person.key == plan.person_key), None)
        if any(pan and other and pan != other and _same_name(plan.name, name) for name, other in seen):
            return True
        seen.append((plan.name, pan))
    return False


def _same_name(one, other) -> bool:
    return compare_names(one, other).result in ('exact', 'variant')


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


class Followups:
    """Run the page's post-commit work after the engine's real transaction."""
    def __init__(self, ctx):
        self.ctx = ctx
        self.members = {}
        self.imports = {}

    def __call__(self):
        from app.api import imports as routes
        from app.services.events.registry import run_after_import_detail, _sqlite_transaction
        from app.services.events.worth_noting import import_journal_summary

        db = self.ctx.db
        for import_id in self.imports:
            try:
                _sqlite_transaction(db)
                with db.begin_nested():
                    result = asyncio.run(run_after_import_detail(db, import_id))
                    import_journal_summary(db, import_id, result)
                db.commit()
            except Exception:
                db.rollback()
                record_degraded('mira', 'statement_journal_failed', 'statement', 'Import journal generation failed')
        tasks = BackgroundTasks()     # collected first, so that one failing part does not stop the others
        for member_id in self.members:
            routes.invalidate_holdings_cache(member_id)
            if db.get(HouseholdMember, member_id) is not None:
                if self.imports:
                    tasks.add_task(routes._prefetch_member_nav_history, member_id)
                tasks.add_task(routes.rebuild_member_snapshots, member_id)
        routes.claim_and_dispatch_recompute(db, self.ctx.user.id, tasks)
        if self.ctx.tasks is not None:
            for task in tasks.tasks:
                self.ctx.tasks.add_task(_safely, task)
        else:
            asyncio.run(_all(tasks.tasks))


async def _safely(task):
    try:
        await task()
    except Exception:
        record_degraded('mira', 'statement_followup_failed', 'statement', 'Work after an import failed')


async def _all(tasks):
    for task in tasks:
        await _safely(task)


def _followups(ctx, member_ids, import_ids=()):
    work = next((callback for callback in ctx.after_commit if isinstance(callback, Followups)), None)
    if work is None:
        work = Followups(ctx)
        ctx.after_commit.append(work)
    work.members.update(dict.fromkeys(member_ids))
    work.imports.update(dict.fromkeys(import_ids))


class Statement:
    kind = 'statement'

    def read(self, ctx, source: Source):
        if not source.files or len(source.files) > 20:
            raise MiraError('bad_file', ctx.language)
        opened = _read if _authorised(ctx) else _hold
        return {'documents': [opened(ctx, upload, uuid4().hex) for upload in source.files]}

    def unlock(self, ctx, draft, source, password, paper_id):
        documents = list(draft['documents'])
        selected = next((doc for doc in documents if doc['mode'] == 'password'
                         and (paper_id is None or doc['id'] == paper_id)), None)
        if selected is None:
            raise MiraError('not_found', ctx.language)
        replacement = _read(ctx, Upload(selected['name'], selected['pdf'], selected['mime']), selected['id'], password)
        return {**draft, 'documents': [replacement if doc['id'] == selected['id'] else doc for doc in documents]}

    def change_fields(self, ctx, draft, fields):
        if fields == {'authorised': 'yes'} and any(doc['mode'] == 'authorise' for doc in draft['documents']):
            if ctx.evidence is None:
                raise MiraError('failed', ctx.language)
            if not _authorised(ctx):     # two open jobs: the second Yes needs no second record
                record_consent(ctx.db, user_id=ctx.user.id, documents=[current_document(ConsentDocumentType.PAN_DISCLAIMER)],
                               action=ConsentAction.GIVEN, surface=ONCE, evidence=ctx.evidence)
                # Kept even when a file then cannot be read, as on the Import page.
                ctx.db.commit()
            return {**draft, 'documents': [_read(ctx, Upload(doc['name'], doc['pdf'], doc['mime']), doc['id'])
                                           if doc['mode'] == 'authorise' else doc for doc in draft['documents']]}
        if set(fields) == {'add_member'} and fields['add_member'] == 'yes':
            pending = self.preview(ctx, draft).needs
            waiting = {plan.person_key for doc in draft['documents'] if doc['mode'] == 'cas' for plan in _plans(ctx, doc['parsed'])
                       if plan.member_id is None
                       and f"add_member:{doc['id']}:{plan.person_key}" not in draft.get('accepted_people', [])}
            # This form names nobody: with two people waiting, a second tap would agree to the one not yet seen.
            if pending is None or pending.kind != 'person' or len(waiting) > 1:
                raise MiraError('not_found', ctx.language)
            return self.select_person(ctx, draft, pending.options[0].key)
        else:
            raise MiraError('not_found', ctx.language)

    def select_person(self, ctx, draft, person):
        plans = [plan for doc in draft['documents'] if doc['mode'] == 'cas' for plan in _plans(ctx, doc['parsed'])]
        if person == 'add_member':
            return self.change_fields(ctx, draft, {'add_member': 'yes'})
        pending = self.preview(ctx, draft).needs
        if pending and pending.kind == 'person' and person in {option.key for option in pending.options or []}:
            return {**draft, 'accepted_people': [*draft.get('accepted_people', []), person]}
        if person not in {str(plan.member_id) for plan in plans if plan.member_id}:
            raise MiraError('not_found', ctx.language)
        return {**draft, 'member_id': person}

    def preview(self, ctx, draft):
        # The page may reserve PANs and sweep expired sessions. Roll back all of it.
        sessions = []
        try:
            connection = ctx.db.connection()
            if connection.dialect.name == 'sqlite' and not connection.connection.driver_connection.in_transaction:
                connection.exec_driver_sql('BEGIN')
            sandbox = connection.begin_nested()
            try:
                with _child_session(ctx.db) as work:
                    return self._preview(replace(ctx, db=work), deepcopy(draft), sessions)
            finally:
                sandbox.rollback()
        finally:
            for key in sessions:
                service._preview_sessions.pop(key, None)

    def _preview(self, ctx, draft, sessions):
        documents = draft['documents']
        preview = Preview(draft=dict(draft), fingerprint=_fingerprint(ctx, documents))
        member_ids = set()
        added, skipped, pending = 0, 0, {}
        people, seen = [], []
        for doc in documents:
            paper = Paper(id=doc['id'], name=doc['name'], kind='statement', place='portfolio', person=None,
                          note=_text(ctx, 'job.nothing_saved'))
            preview.papers.append(paper)
            if doc['mode'] == 'authorise':
                preview.needs = preview.needs or Need(kind='field', key='authorised', paper_id=doc['id'],
                    text=_text(ctx, 'statement.authorised'),
                    options=[Option(key='yes', label=_text(ctx, 'statement.authorised.yes'))])
                paper.place = 'question'
                continue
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
            by_page = _needs_page(ctx, plans, parsed.people, seen)
            known = [plan for plan in plans if plan.member_id]
            member_ids.update(str(plan.member_id) for plan in known)
            owner_id = doc.get('member_id') or (str(known[0].member_id) if len(known) == 1 else None)
            for plan in plans:
                consent_key = f"add_member:{doc['id']}:{plan.person_key}"
                if not by_page and plan.member_id is None and consent_key not in draft.get('accepted_people', []):
                    preview.needs = preview.needs or Need(kind='person', paper_id=doc['id'],
                        text=_text(ctx, 'statement.stranger', name=plan.name),
                        options=[Option(key=consent_key, label=COMMON['button.yes'][ctx.language][0])])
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
            member = owner or ctx.db.scalar(select(HouseholdMember).where(
                HouseholdMember.user_id == ctx.user.id, HouseholdMember.relationship == Relationship.SELF))
            if member is None:
                raise MiraError('not_found', ctx.language)
            page = None
            try:
                if by_page:
                    raise service.ImportPromptError('mira_opens_page', '', None)
                page = asyncio.run(service.start_import_session(ctx.db, ctx.user.id, member, parsed,
                    doc['name'], doc['pdf'], client=client))
                sessions.append(page.session_id)
            except service.ImportPromptError as error:
                if error.session_id:
                    sessions.append(error.session_id)
                if error.code == 'member_not_in_file' and all(plan.status != 'me' for plan in plans) and all(
                        person.pan for person in parsed.people):
                    try:
                        page = service.acknowledge_prompt(ctx.db, error.session_id, ctx.user.id, error.code)
                    except service.ImportPromptError:
                        pass
            unsupported = (page is None or any(plan.same_person_member_id for plan in plans)
                or any(person.needs_name for person in parsed.people)
                or any(plan.name_update == 'ask' for plan in plans)
                or bool(parsed.unassigned_folio_keys)
                or any(plan.status == 'me' and not person.pan for plan in plans
                       for person in parsed.people if person.key == plan.person_key))
            if unsupported:
                text = _text(ctx, 'job.opens_page')
                preview.needs = Need(kind='field', text=text, paper_id=doc['id'])
                preview.blocks.extend([_sentence(text), _open(ctx, text, '/import')])
                continue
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
        if all(doc['mode'] == 'authorise' for doc in documents):
            return preview       # nothing was opened, so there is nothing to count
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
                if any(plan.status == 'other_account' for plan in plans):
                    raise MiraError('changed', ctx.language)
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
                    if error.code == 'member_not_in_file' and all(
                            plan.member_id is not None or f"add_member:{doc['id']}:{plan.person_key}"
                            in preview.draft.get('accepted_people', []) for plan in plans):
                        page = service.acknowledge_prompt(work, error.session_id, ctx.user.id, error.code)
                    else:
                        record_degraded('mira', 'statement_review_needed', 'statement', 'Import page review required')
                        raise MiraError('changed', ctx.language) from None

                def before_commit(transaction, ids):
                    for import_id in ids:
                        record = transaction.get(Import, import_id)
                        _followups(ctx, [record.household_member_id], [record.id])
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
            TransactionImport.transaction_id.in_(linked), Import.id.notin_([UUID(key) for key in ctx.undo_targets] or [target.id]),
            Import.uploaded_at > target.uploaded_at).limit(1))
        if later is None:
            folios = select(Transaction.folio_id).where(Transaction.import_id == target.id)
            later = ctx.db.scalar(select(Import).join(Transaction, Transaction.import_id == Import.id).where(
                Transaction.folio_id.in_(folios),
                Import.id.notin_([UUID(key) for key in ctx.undo_targets] or [target.id]),
                Import.uploaded_at > target.uploaded_at).limit(1))
        if later is not None:
            return _text(ctx, 'job.later.import')
        # Taking back a person's last statement also removes the person, if the statement had brought them in.
        member = ctx.db.get(HouseholdMember, target.household_member_id)
        left = ctx.db.scalar(select(Import.id).where(Import.household_member_id == member.id,
            Import.id.notin_([UUID(key) for key in ctx.undo_targets] or [target.id]),
            Import.status == ImportStatus.CONFIRMED).limit(1))
        if member.relationship != Relationship.SELF and left is None and removed_with_last_import(member):
            return added_for_person(ctx, member.id)
        return None

    def undo(self, ctx, step):
        with _child_session(ctx.db) as work:
            target = work.get(Import, UUID(step.target_id))
            if target is None:
                return
            _followups(ctx, [target.household_member_id])
            delete_import(work, ctx.user.id, UUID(step.target_id), 'single', storage=DeferredDeletes(ctx))


recipe = Statement()
