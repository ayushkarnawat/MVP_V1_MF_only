from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from uuid import UUID
from time import sleep

from fastapi import HTTPException
from sqlalchemy import select, update

from app.models.mira import MiraJob, MiraJobStep, MiraPreference
from app.models.user import HouseholdMember, User
from app.services.admin.degraded import record_degraded
from app.services.dashboard.member_details import require_member
from app.services.mira.errors import MiraError
from app.services.mira.jobs import recipe, store
from app.services.mira.jobs.undo import dependent, snapshot_asset, already_removed
from app.services.mira.schemas import Job, Need, SentenceBlock
from app.services.mira.skills.shared import line
from app.services.mira.templates.doing import TEXTS
from app.services.stored_objects.store import cleanup_on_failure


def context(db, user):
    pref = db.get(MiraPreference, user.id)
    return recipe.Context(db, user, pref.language if pref else 'en')


def _member(ctx, member_id):
    if member_id:
        try:
            require_member(ctx.db, ctx.user.id, UUID(str(member_id)))
        except (HTTPException, ValueError):
            raise MiraError('not_found', ctx.language) from None


def _save(row, source, preview):
    value = {'draft': preview.draft, 'fingerprint': preview.fingerprint, 'person': preview.person}
    # Pydantic blocks retain their discriminator and are checked on output.
    for key in ('steps', 'fields', 'papers', 'blocks'):
        value[key] = [item.model_dump(mode='json') for item in getattr(preview, key)]
    value['needs'] = preview.needs.model_dump(mode='json') if preview.needs else None
    members = set(preview.draft.get('member_ids', []))
    if preview.draft.get('member_id'):
        members.add(preview.draft['member_id'])
    row.member_id = UUID(next(iter(members))) if len(members) == 1 else None
    row.preview_encrypted = store.seal_preview({'source': source, 'preview': value, 'members': sorted(members)})
    row.preview_hash = preview.fingerprint
    row.status = 'needs' if preview.needs else 'ready'


def _output(ctx, row):
    payload = store.summary(row.preview_encrypted) if row.preview_encrypted else {}
    preview = payload.get('preview', {})
    status = 'ready' if row.status == 'running' else row.status
    return Job(id=str(row.id), kind=row.kind, status=status,
               title=line(ctx, TEXTS, 'job.done' if status == 'done' else 'job.nothing_saved'),
               person=preview.get('person'), steps=preview.get('steps', []), fields=preview.get('fields', []),
               papers=preview.get('papers', []), blocks=preview.get('blocks', []), needs=preview.get('needs'),
               toast=payload.get('toast'), can_undo=status == 'done' and bool(ctx.db.scalar(
                   select(MiraJobStep.id).where(MiraJobStep.job_id == row.id, MiraJobStep.undone_at.is_(None)).limit(1))))


def _utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _recover(ctx, row, now):
    if row.status != 'running':
        return
    with store.job_lock(ctx.db, row.id) as held:
        if held is None:
            return
        ctx.db.refresh(row, with_for_update=True)
        if row.status != 'running' or ctx.db.scalar(select(MiraJobStep.id).where(MiraJobStep.job_id == row.id).limit(1)):
            return
        # All database recipes use the outer transaction (child commits release savepoints).
        # Report creation alone writes an export receipt before finish, outside that transaction.
        retryable = row.kind in ('statement', 'papers', 'gold', 'property', 'member', 'contact',
                                 'note', 'reminder', 'watchlist', 'watch', 'holdings')
        expired = row.expires_at is not None and _utc(row.expires_at) <= now
        row.status = 'expired' if expired else 'ready' if retryable else 'failed'
        if row.status in ('expired', 'failed'):
            row.preview_encrypted, row.source = None, None
        ctx.db.commit()
        record_degraded('mira', 'job_interrupted', 'jobs', 'Interrupted job recovered after execution lock was released')


def _expire(ctx, row):
    now = datetime.now(timezone.utc)
    _recover(ctx, row, now)
    until = row.expires_at
    # Elapsed time cannot prove a running import is dead. Only its owner releases the claim.
    if (until is not None and _utc(until) <= now
            and row.status in ('reading', 'needs', 'ready')):
        row.status, row.preview_encrypted, row.source = 'expired', None, None
        ctx.db.commit()


def _load(db, user, job_id, *, lock=False):
    ctx, row = context(db, user), store.owned(db, user, job_id, lock=lock)
    _member(ctx, row.member_id)
    if row.preview_encrypted:
        for member_id in store.summary(row.preview_encrypted).get('members', []):
            _member(ctx, member_id)
    _expire(ctx, row)
    return ctx, row


def get(db, user, job_id) -> Job:
    ctx, row = _load(db, user, job_id)
    return _output(ctx, row)


def list_jobs(db, user) -> list[Job]:
    keys = list(db.scalars(select(MiraJob.id).where(MiraJob.user_id == user.id).order_by(MiraJob.created_at.desc())))
    result = []
    for key in keys:
        try:
            result.append(get(db, user, key))
        except MiraError as error:
            if error.code != 'not_found':
                raise
    return result


def expire_waiting(db, *, now=None) -> int:
    now = _utc(now or datetime.now(timezone.utc))
    running = list(db.scalars(select(MiraJob).where(MiraJob.status == 'running')))
    recovered_expired = 0
    for row in running:
        _recover(context(db, db.get(User, row.user_id)), row, now)
        recovered_expired += row.status == 'expired'
    rows = list(db.scalars(select(MiraJob).where(MiraJob.expires_at <= now,
        MiraJob.status.in_(('reading', 'needs', 'ready'))).with_for_update(skip_locked=True)))
    for row in rows:
        row.status, row.preview_encrypted, row.source = 'expired', None, None
    db.commit()
    return len(rows) + recovered_expired


def start(db, user, source: recipe.Source) -> Job:
    ctx = context(db, user)
    now = datetime.now(timezone.utc)
    for row in list(db.scalars(select(MiraJob).where(MiraJob.user_id == user.id, MiraJob.status == 'running'))):
        _recover(ctx, row, now)
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    waiting = list(db.scalars(select(MiraJob).where(MiraJob.user_id == user.id,
        MiraJob.status.in_(('reading', 'needs', 'ready', 'running')))))
    for row in waiting:
        if row.status != 'running' and row.expires_at and _utc(row.expires_at) <= now:
            row.status, row.preview_encrypted, row.source = 'expired', None, None
    if sum(row.status in ('reading', 'needs', 'ready', 'running') for row in waiting) >= 5:
        db.rollback()
        raise MiraError('busy', ctx.language)
    handler = recipe.for_kind(source.kind)
    draft = handler.read(ctx, source)
    _member(ctx, draft.get('member_id'))
    preview = handler.preview(ctx, draft)
    for member_id in preview.draft.get('member_ids', []):
        _member(ctx, member_id)
    _member(ctx, preview.draft.get('member_id'))
    now = datetime.now(timezone.utc)
    row = MiraJob(user_id=user.id, member_id=UUID(draft['member_id']) if draft.get('member_id') else None,
                  kind=source.kind, status='reading', source='upload' if source.files else 'typed',
                  created_at=now, expires_at=now + timedelta(hours=24))
    _save(row, asdict(source), preview)
    db.add(row)
    db.commit()
    return _output(ctx, row)


def change(db, user, job_id, patch: dict, *, evidence=None) -> Job:
    ctx, row = _load(db, user, job_id)
    ctx.evidence = evidence
    if row.status == 'expired':
        raise MiraError('expired', ctx.language)
    if row.status not in ('ready', 'needs'):
        raise MiraError('busy', ctx.language)
    handler = recipe.for_kind(row.kind)
    payload = store.unseal(row.preview_encrypted)
    draft = payload['preview']['draft']
    previous = row.preview_encrypted
    db.commit()  # Release the read transaction before PDF or price work.
    # Password is only passed as a transient argument; never merged into saved state.
    if patch.get('password') is not None:
        unlock = getattr(handler, 'unlock', None)
        if unlock is None:
            raise MiraError('bad_file', ctx.language)
        draft = unlock(ctx, draft, payload['source'], patch['password'], patch.get('paper_id'))
    if patch.get('person') is not None:
        select_person = getattr(handler, 'select_person', None)
        if select_person is not None:
            draft = select_person(ctx, draft, patch['person'])
        else:
            _member(ctx, patch['person'])
            draft['member_id'] = patch['person']
    if patch.get('fields'):
        # Each recipe validates its own fields. Identity and passwords cannot enter through this route.
        change_fields = getattr(handler, 'change_fields', None)
        if change_fields is None:
            raise MiraError('not_found', ctx.language)
        draft = change_fields(ctx, draft, patch['fields'])
    preview = handler.preview(ctx, draft)
    for member_id in preview.draft.get('member_ids', []):
        _member(ctx, member_id)
    _member(ctx, preview.draft.get('member_id'))
    row = store.owned(db, user, job_id, lock=True)
    if row.status not in ('ready', 'needs') or row.preview_encrypted != previous:
        db.rollback()
        raise MiraError('changed', ctx.language)
    _save(row, payload['source'], preview)
    db.commit()
    return _output(ctx, row)


def _after(callbacks):
    """The save stands. A follow-up that fails is recorded and neither stops the next one nor turns the answer into an error."""
    for callback in callbacks:
        try:
            callback()
        except Exception:
            record_degraded('mira', 'job_followup_failed', 'jobs', 'Work after a saved job failed')


def confirm(db, user, job_id, *, tasks=None) -> Job:
    ctx, row = _load(db, user, job_id)
    for _ in range(200):          # ten seconds for the other tab; elapsed time never releases a live claim
        if row.status != 'running':
            break
        db.rollback()
        sleep(0.05)
        ctx, row = _load(db, user, job_id)
    ctx.tasks = tasks
    if row.status in ('done', 'undone'):
        return _output(ctx, row)
    if row.status == 'expired':
        raise MiraError('expired', ctx.language)
    if row.status != 'ready':
        raise MiraError('busy', ctx.language)
    handler = recipe.for_kind(row.kind)
    payload = store.unseal(row.preview_encrypted)
    previous = row.preview_encrypted
    db.commit()
    preview = handler.preview(ctx, payload['preview']['draft'])
    row = store.owned(db, user, job_id, lock=True)
    if row.status in ('running', 'done', 'undone'):
        db.rollback()
        return confirm(db, user, job_id, tasks=tasks)
    if row.status != 'ready' or row.preview_encrypted != previous:
        db.rollback()
        raise MiraError('changed', ctx.language)
    _member(ctx, preview.draft.get('member_id'))
    if preview.fingerprint != row.preview_hash or preview.needs is not None:
        _save(row, payload['source'], preview)
        db.commit()
        raise MiraError('changed', ctx.language)
    with store.job_lock(db, row.id) as held:
        if held is None:
            db.rollback()
            raise MiraError('busy', ctx.language)
        claimed = db.execute(update(MiraJob).where(MiraJob.id == row.id, MiraJob.status == 'ready').values(
            status='running', confirmed_at=datetime.now(timezone.utc))).rowcount
        if claimed != 1:
            db.rollback()
            return get(db, user, job_id)
        db.commit()
        row_id = row.id

        def finish(transaction, steps):
            current = store.owned(transaction, user, row_id, lock=True)
            if current.status == 'done':
                return
            for index, step in enumerate(steps):
                after = snapshot_asset(transaction, user.id, step.target_id) if step.target_kind in ('gold', 'property') else None
                transaction.add(MiraJobStep(job_id=current.id, step_no=index, action='add', target_kind=step.target_kind,
                    target_id=step.target_id, before_encrypted=store.seal({'before': step.before, 'after': after}),
                    done_at=datetime.now(timezone.utc)))
            state = store.unseal(current.preview_encrypted)
            state.pop('source', None)  # Delete the encrypted waiting file on yes.
            state['preview']['draft'] = {}
            state['preview']['needs'] = None
            state['toast'] = ctx.toast or line(ctx, TEXTS, 'job.done')
            current.preview_encrypted = store.seal_preview(state)
            current.source, current.status = None, 'done'
            transaction.flush()

        ctx.finish = finish
        try:
            with cleanup_on_failure():
                steps = handler.do(ctx, preview)
                finish(db, steps)
                db.commit()
        except BaseException as error:
            db.rollback()
            _after(ctx.after_rollback)
            current = store.owned(db, user, row_id, lock=True)
            if current.status == 'running':
                current.status = 'ready'
                db.commit()
                if isinstance(error, MiraError) and error.code == 'changed':
                    refreshed = handler.preview(ctx, payload['preview']['draft'])
                    if refreshed.needs is None and refreshed.fingerprint == preview.fingerprint:
                        # Nothing changed and it was refused all the same: the page has to do it, or Yes fails for ever.
                        text = line(ctx, TEXTS, 'job.opens_page')
                        refreshed.needs = Need(kind='field', text=text)
                        refreshed.blocks.append(SentenceBlock(type='sentence', plain=text, text=text))
                    current = store.owned(db, user, row_id, lock=True)
                    _save(current, payload['source'], refreshed)
                    db.commit()
            raise
        _after(ctx.after_commit)
        return get(db, user, row_id)


def undo_job(db, user, job_id, *, tasks=None) -> Job:
    ctx, row = _load(db, user, job_id, lock=True)
    ctx.tasks = tasks
    if row.status == 'undone':
        return _output(ctx, row)
    if row.status != 'done':
        raise MiraError('not_found', ctx.language)
    handler = recipe.for_kind(row.kind)
    steps = list(db.scalars(select(MiraJobStep).where(MiraJobStep.job_id == row.id).order_by(MiraJobStep.step_no.desc())))
    ctx.undo_targets = {saved.target_id for saved in steps}
    for saved in steps:
        data = store.unseal(saved.before_encrypted)
        step = recipe.StepDone(saved.target_kind, saved.target_id, data['before'])
        if already_removed(ctx, step):
            continue
        later = dependent(ctx, step, data)
        check = getattr(handler, 'depends_on', None)
        later = later or (check(ctx, step) if check else None)
        if later:
            state = store.unseal(row.preview_encrypted)
            state['toast'] = line(ctx, TEXTS, 'job.undo_blocked', later=later)
            row.preview_encrypted = store.seal_preview(state)
            db.commit()
            return _output(ctx, row)

    def finish(transaction, _ids=None):
        current = store.owned(transaction, user, row.id, lock=True)
        current.status = 'undone'
        state = store.unseal(current.preview_encrypted)
        state['toast'] = line(ctx, TEXTS, 'job.undone')
        # A person this undo took away again must not hide the job that says so.
        state['members'] = [key for key in state.get('members', []) if transaction.scalar(
            select(HouseholdMember.id).where(HouseholdMember.id == UUID(key)))]   # asked fresh: a child session deleted
        current.preview_encrypted = store.seal_preview(state)
        for step in steps:
            step.undone_at = datetime.now(timezone.utc)
        transaction.flush()

    ctx.finish = finish
    try:
        row.member_id = None      # or removing the person would delete this job in the middle of its own undo
        db.flush()
        for saved in steps:
            data = store.unseal(saved.before_encrypted)
            step = recipe.StepDone(saved.target_kind, saved.target_id, data['before'])
            if not already_removed(ctx, step):
                handler.undo(ctx, step)
        finish(db)
        db.commit()
    except BaseException:
        db.rollback()
        raise
    _after(ctx.after_commit)
    return get(db, user, row.id)


def cancel(db, user, job_id) -> Job:
    ctx, row = _load(db, user, job_id, lock=True)
    if row.status in ('done', 'undone', 'running'):
        raise MiraError('busy', ctx.language)
    row.status, row.preview_encrypted, row.source = 'expired', None, None
    db.commit()
    return _output(ctx, row)
