"""Merge a CAS-detected duplicate into an existing member (spec M11): one
with no statement PAN, or one whose statement PAN is the target's. One
transaction; the caller-visible commit happens here."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from fastapi import BackgroundTasks

from app.models.analytics import AnalyticsSection
from app.models.contacts import Contact
from app.models.enums import MemberOrigin, MemberPanSource, Relationship
from app.models.folio import Folio
from app.models.imports import Import
from app.models.member_history import HouseholdMemberMerge, HouseholdMemberNameChange
from app.models.notifications import NotificationPreference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.import_.preview_store import PREVIEW_STATUSES, discard_member_reviews
from app.services.import_.opening_restore import normalise_cas_openings
from app.models.user import HouseholdMember
from app.services.analytics.recompute import bump_recompute_generation
from app.services.dashboard.holdings import invalidate_holdings_cache
from app.services.dashboard.member_details import MemberDetailsError, MemberNotFoundError, is_name_only
from app.services.dashboard.snapshots import invalidate_member_snapshots, rebuild_member_snapshots
from app.services.import_.coverage_gap import evaluate_folio_coverage_gaps


def _in_recent_head_change(db: Session, member_id: uuid.UUID) -> bool:
    # Merging deletes the source row, and the database then deletes its head-change request row
    # (the undo link and the 7-day rule). Imported here to avoid loading the auth chain at start-up.
    from app.services.auth.head_change import member_in_recent_head_change

    return member_in_recent_head_change(db, member_id)


class MergeNotAllowedError(MemberDetailsError):
    status_code = 409
    code = "merge_not_allowed"

    def __init__(self):
        super().__init__("These two people can’t be merged.")


@dataclass
class MergeResult:
    folios_moved: int
    transactions_dropped: int


def _txn_key(t: Transaction) -> tuple:
    # Same identity as uq_transactions_folio_date_amount_units_type_occ (0026):
    # occurrence separates genuine same-day twins (#2).
    return (t.date, t.amount, t.units, t.type, t.occurrence)


def _merge_mira(db: Session, user_id: uuid.UUID, source_id: uuid.UUID, target_id: uuid.UUID) -> None:
    from app.models import mira
    from app.services.mira.jobs import store

    def names(value, member):
        """Does this small record (a choice in a list) stand for that person?"""
        return isinstance(value, dict) and any(str(v) == str(member) for v in value.values() if isinstance(v, (str, uuid.UUID)))

    def replace_members(value):
        # By value, whatever the key is called: an id is never equal to anything else.
        if isinstance(value, dict):
            return {str(target_id) if k == str(source_id) and str(target_id) not in value else k: replace_members(v)
                    for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            if any(names(v, target_id) for v in value):     # both persons were on offer: one is left
                value = [v for v in value if not names(v, source_id)]
            items = [replace_members(v) for v in value]
            if any(str(v) == str(source_id) for v in value if isinstance(v, (str, uuid.UUID))):
                items = list(dict.fromkeys(items))
            return items
        if isinstance(value, (str, uuid.UUID)) and str(value) == str(source_id):
            return str(target_id) if isinstance(value, str) else target_id
        return value

    identities = {
        mira.MiraGoalProfile: ('goal', 'name'),
        mira.MiraWatch: ('skill_key', 'inputs', 'condition'),
        mira.UserReminder: ('title', 'link', 'next_on', 'repeat', 'channels'),
    }

    def identity(row, fields):
        return tuple({k: v for k, v in row.inputs.items() if k != '_last_fired_price_day'}
                     if isinstance(row, mira.MiraWatch) and field == 'inputs' else getattr(row, field)
                     for field in fields)

    for mapper in mira.Base.registry.mappers:
        cls = mapper.class_
        if cls.__module__ != mira.__name__ or 'member_id' not in mapper.columns:
            continue
        fields = identities.get(cls)
        targets = db.query(cls).filter_by(user_id=user_id, member_id=target_id).all() if fields else []
        for row in db.query(cls).filter_by(user_id=user_id, member_id=source_id).all():
            if cls is mira.MiraWatch:
                row.inputs = replace_members(row.inputs)
            if fields and any(identity(row, fields) == identity(other, fields) for other in targets):
                db.delete(row)
            else:
                row.member_id = target_id
    # Family jobs can have no member_id while the encrypted preview still names the source.
    for job in db.query(mira.MiraJob).filter_by(user_id=user_id).all():
        if job.preview_encrypted:
            payload = store.unseal(job.preview_encrypted)
            changed = replace_members(payload)
            if payload != changed:
                job.preview_encrypted = (store.seal_preview if 'preview' in changed else store.seal)(changed)
        # Undo compares with what was written then; the new owner is no later change.
        for step in db.query(mira.MiraJobStep).filter_by(job_id=job.id).all():
            if step.before_encrypted:
                before = store.unseal(step.before_encrypted)
                changed = replace_members(before)
                if before != changed:
                    step.before_encrypted = store.seal(changed)
            if step.target_id == str(source_id):
                step.target_id = str(target_id)
    for cls, columns in ((mira.MiraThread, ('member_scope', 'slots', 'page_context')), (mira.MiraBriefing, ('facts_json',))):
        for row in db.query(cls).filter_by(user_id=user_id).all():
            for column in columns:
                value = getattr(row, column)
                if value and (changed := replace_members(value)) != value:
                    setattr(row, column, changed)
    db.flush()


def merge_member_into(
    db: Session, user_id: uuid.UUID, source_id: uuid.UUID, target_id: uuid.UUID,
    *, background_tasks: BackgroundTasks | None = None,
) -> MergeResult:
    source = db.query(HouseholdMember).filter_by(id=source_id, user_id=user_id).first()
    target = db.query(HouseholdMember).filter_by(id=target_id, user_id=user_id).first()
    if source is None or target is None:
        raise MemberNotFoundError()
    # Staging-QA fix 5C: a source whose statement PAN is the target's PAN is
    # provably the same person, even though it isn't name-only. Since 0023 a
    # statement PAN sits in detected_pan_* only on a pan_conflict row or a
    # backfill leftover (a duplicate of an already-promoted PAN), so this is
    # reachable only for those. The target's own conflict PAN counts too:
    # refresh_pan_conflicts leaves a same-hash pair as conflicts for a merge
    # (final review I-1), and neither PAN is editable.
    same_pan = source.detected_pan_hash is not None and source.detected_pan_hash in (
        target.pan_lookup_hash,
        target.detected_pan_hash,
    )
    # M11: only a CAS-detected source with no statement PAN (or one that is
    # the target's) can be merged away. The origin check means manual and
    # onboarding members are never merged away.
    if (
        source.id == target.id
        or source.origin != MemberOrigin.CAS_DETECTED
        or not (is_name_only(source) or same_pan)
        or source.relationship == Relationship.SELF
        or _in_recent_head_change(db, source.id)
    ):
        raise MergeNotAllowedError()

    target_folios = {
        (f.scheme_id, f.folio_key): f
        for f in db.query(Folio).filter(Folio.household_member_id == target.id).all()
    }
    from app.services.assets.privacy import on_member_merged as on_asset_member_merged
    on_asset_member_merged(db, target.id, source.id)
    from app.services.vault.privacy import on_member_merged
    on_member_merged(db, from_member_id=source.id, into_member_id=target.id)
    folios_moved = 0
    dropped = 0
    touched_target_folios: set[uuid.UUID] = set()
    for folio in db.query(Folio).filter(Folio.household_member_id == source.id).all():
        twin = target_folios.get((folio.scheme_id, folio.folio_key))
        if twin is None:
            folio.household_member_id = target.id
            folios_moved += 1
            continue
        existing = {
            _txn_key(t): t for t in db.query(Transaction).filter(Transaction.folio_id == twin.id).all()
        }
        for txn in db.query(Transaction).filter(Transaction.folio_id == folio.id).all():
            kept = existing.get(_txn_key(txn))
            if kept is not None:
                # #5: the kept row now also belongs to every import that held
                # the dropped duplicate, so deleting one of them stays safe.
                held = {l.import_id for l in db.query(TransactionImport).filter_by(transaction_id=kept.id)}
                for link in db.query(TransactionImport).filter_by(transaction_id=txn.id).all():
                    if link.import_id not in held:
                        db.add(TransactionImport(transaction_id=kept.id, transaction_date=kept.date, import_id=link.import_id))
                        held.add(link.import_id)
                    db.delete(link)
                db.flush()
                db.delete(txn)
                dropped += 1
            else:
                txn.folio_id = twin.id
                existing[_txn_key(txn)] = txn
        db.flush()
        db.delete(folio)
        touched_target_folios.add(twin.id)
        folios_moved += 1
    db.flush()
    for folio_id in touched_target_folios:
        # Rows merged in may include the source's CAS opening (review).
        normalise_cas_openings(db, db.get(Folio, folio_id))
        evaluate_folio_coverage_gaps(db, folio_id)

    discard_member_reviews(db, [source.id])
    db.query(Import).filter(Import.household_member_id == source.id, Import.status.notin_(PREVIEW_STATUSES)).update(
        {Import.household_member_id: target.id}, synchronize_session=False
    )
    invalidate_member_snapshots(db, [source.id, target.id])
    db.query(AnalyticsSection).filter(AnalyticsSection.household_member_id == source.id).delete(
        synchronize_session=False
    )
    db.query(HouseholdMemberNameChange).filter(
        HouseholdMemberNameChange.household_member_id == source.id
    ).delete(synchronize_session=False)
    db.query(NotificationPreference).filter(
        NotificationPreference.member_id == source.id
    ).delete(synchronize_session=False)
    db.add(
        HouseholdMemberMerge(
            user_id=user_id, kept_member_id=target.id, removed_member_id=source.id,
            removed_member_name=source.name, folios_moved=folios_moved,
            transactions_dropped=dropped, merged_at=datetime.now(timezone.utc),
        )
    )
    # A locked source can point at an import that now belongs to the target;
    # clear it so the member row deletes cleanly.
    source.detected_from_import_id = None
    db.query(Contact).filter_by(user_id=user_id, household_member_id=source.id).update(
        {Contact.household_member_id: target.id}, synchronize_session="fetch",
    )
    db.flush()
    _merge_mira(db, user_id, source.id, target.id)
    db.delete(source)
    if same_pan and target.pan_source == MemberPanSource.USER_ENTERED:
        # The merged statement shows the PAN the user typed: it's verified now.
        target.pan_source = MemberPanSource.CAS
        target.pan_verified_at = datetime.now(timezone.utc)
    bump_recompute_generation(db, user_id)
    db.commit()
    # After commit (see delete_household_import's note on cache races).
    invalidate_holdings_cache(source_id)
    invalidate_holdings_cache(target_id)
    if background_tasks is not None:
        background_tasks.add_task(rebuild_member_snapshots, target_id)
    return MergeResult(folios_moved=folios_moved, transactions_dropped=dropped)
