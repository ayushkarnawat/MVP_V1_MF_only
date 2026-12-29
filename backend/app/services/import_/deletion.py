"""Deleting imported data by person, by statement (upload group) or by member
portfolio (spec M17). One transaction for the rows; stored CAS files are
deleted only AFTER the commit (F15) -- otherwise a failed commit would leave
rows pointing at an already-deleted object."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Literal

from sqlalchemy.orm import Session
from fastapi import BackgroundTasks

from app.core.time_format import format_ist_date
from app.models.analytics import AnalyticsSection
from app.models.contacts import Contact
from app.models.enums import ImportStatus, Relationship
from app.models.folio import Folio, normalise_folio_key
from app.models.folio_fact import FolioFact, FolioFactHistory
from app.models.member_coverage import MemberCoverage, FolioSighting
from app.models.reference import Scheme
from app.models.source_difference import SourceDifference
from app.models.imports import Import
from app.models.member_history import HouseholdMemberNameChange
from app.models.notifications import NotificationPreference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember
from app.services.analytics.recompute import bump_recompute_generation
from app.services.dashboard.holdings import invalidate_holdings_cache
from app.services.dashboard.profile_completion import removed_with_last_import
from app.services.dashboard.snapshots import invalidate_member_snapshots, rebuild_member_snapshots
from app.services.import_.preview_store import PREVIEW_STATUSES, discard_member_reviews
from app.services.import_.state_machine import CAMS_PLACEHOLDER_STATUSES
from app.services.import_.coverage_gap import evaluate_folio_coverage_gaps
from app.services.import_.opening_restore import restore_openings
from app.services.import_ import coverage, facts, post_import
from app.services.import_.reconciliation import cas_closings, _same_scheme
from app.services.import_.file_storage import FileStorage, default_file_storage, release_file_if_unreferenced

logger = logging.getLogger(__name__)

DeleteScope = Literal["person", "group"]


class ImportNotFoundError(Exception):
    pass


class MemberOwnsAssetError(Exception):
    """The member owns a share of an asset; ownership must be reassigned first (Gold and Real Estate)."""


class MemberRemovalBlockedError(Exception):
    """The member took part in a Head of Family change in the last 7 days. `available_after` is the
    UTC moment the lock ends; the message names it as an India date."""

    def __init__(self, available_after: datetime) -> None:
        super().__init__()
        self.available_after = available_after
        self.message = (
            "This person was part of a recent Head of Family change, so they cannot be removed "
            f"yet. You can remove them on {format_ist_date(available_after)}."
        )


def _head_change_lock_until(db: Session, member_id: uuid.UUID) -> datetime | None:
    # Imported here: the auth service imports a long chain of modules, and this module is loaded
    # by the dashboard API at start-up.
    from app.services.auth.head_change import member_head_change_lock_until

    return member_head_change_lock_until(db, member_id)


@dataclass
class DeleteResult:
    deleted_transactions_count: int
    removed_member_ids: list[uuid.UUID] = field(default_factory=list)
    deleted_file: bool = False


def _clear_folio_source_data(db: Session, folio_ids: list[uuid.UUID]) -> None:
    for model in (FolioFact, FolioFactHistory, FolioSighting, SourceDifference):
        db.query(model).filter(model.folio_id.in_(folio_ids)).delete(synchronize_session="fetch")


def _remove_member(db: Session, member: HouseholdMember) -> None:
    from app.services.vault.privacy import on_member_removed

    from app.services.assets.privacy import on_member_removed as on_asset_member_removed

    member_id = member.id
    on_asset_member_removed(db, member_id)
    on_member_removed(db, member_id=member_id)
    discard_member_reviews(db, [member_id])
    # A removed member cannot leave a waiting CAMS request behind; the foreign key would refuse.
    db.query(Import).filter(
        Import.household_member_id == member_id,
        Import.status.in_(CAMS_PLACEHOLDER_STATUSES),
    ).delete(synchronize_session=False)
    _clear_folio_source_data(db, [folio_id for (folio_id,) in db.query(Folio.id).filter_by(household_member_id=member_id).all()])
    db.query(MemberCoverage).filter_by(member_id=member_id).delete(synchronize_session="fetch")
    db.query(SourceDifference).filter_by(member_id=member_id).delete(synchronize_session="fetch")
    db.query(Folio).filter(Folio.household_member_id == member_id).delete(synchronize_session=False)
    db.query(HouseholdMemberNameChange).filter(
        HouseholdMemberNameChange.household_member_id == member_id
    ).delete(synchronize_session=False)
    invalidate_member_snapshots(db, [member_id])
    db.query(AnalyticsSection).filter(AnalyticsSection.household_member_id == member_id).delete(
        synchronize_session=False
    )
    # These foreign keys have no ON DELETE rule (migrations 0057, 0062), so the member row would not
    # delete. Same handling as member_merge, except a removed member's contact link is cleared, not moved.
    db.query(NotificationPreference).filter(NotificationPreference.member_id == member_id).delete(
        synchronize_session=False
    )
    db.query(Contact).filter(Contact.household_member_id == member_id).update(
        {Contact.household_member_id: None}, synchronize_session="fetch",
    )
    member.detected_from_import_id = None
    db.flush()
    db.delete(member)


def _delete_imports(
    db: Session,
    user_id: uuid.UUID,
    imports: list[Import],
    *,
    remove_member_ids: set[uuid.UUID],
    storage: FileStorage,
    background_tasks: BackgroundTasks | None = None,
    before_commit: Callable[[Session, list[uuid.UUID]], None] | None = None,
) -> DeleteResult:
    import_ids = [i.id for i in imports]
    member_ids = list(dict.fromkeys(i.household_member_id for i in imports))
    references = list(dict.fromkeys(i.file_reference for i in imports if i.file_reference))

    # #5: a row goes only when no remaining import contains it. Rows with no
    # links at all (written before 0027's backfill, or by old test fixtures)
    # are judged by their owner, as before.
    affected_ids = {
        tid for (tid,) in db.query(TransactionImport.transaction_id)
        .filter(TransactionImport.import_id.in_(import_ids)).distinct().all()
    } | {tid for (tid,) in db.query(Transaction.id).filter(Transaction.import_id.in_(import_ids)).all()}
    db.query(TransactionImport).filter(TransactionImport.import_id.in_(import_ids)).delete(synchronize_session=False)
    db.flush()
    orphans: list[Transaction] = []
    folio_ids: list[uuid.UUID] = []
    ids = list(affected_ids)
    # One query per chunk, not one per row (review: ~2,000 rows for a 10-year
    # file). Chunked to stay under SQLite's bound-parameter limit.
    survivor_of: dict[uuid.UUID, uuid.UUID] = {}
    txns: list[Transaction] = []
    for i in range(0, len(ids), 500):
        chunk = ids[i:i + 500]
        for tid, iid in (
            db.query(TransactionImport.transaction_id, TransactionImport.import_id)
            .filter(TransactionImport.transaction_id.in_(chunk))
            .order_by(TransactionImport.transaction_id, TransactionImport.import_id)
            .all()
        ):
            survivor_of.setdefault(tid, iid)   # smallest import id: deterministic
        txns.extend(db.query(Transaction).filter(Transaction.id.in_(chunk)).all())
    for txn in txns:
        if txn.folio_id not in folio_ids:
            folio_ids.append(txn.folio_id)
        survivor = survivor_of.get(txn.id)
        if survivor is None:
            orphans.append(txn)
        elif txn.import_id in import_ids:
            txn.import_id = survivor   # import_id is NOT NULL: point at a survivor
    deleted_count = len(orphans)
    for txn in orphans:
        db.delete(txn)
    db.flush()
    # The remaining statements may need their opening balance back (#5).
    restore_openings(db, folio_ids, exclude_import_ids=import_ids)
    db.flush()
    facts.rollback_import_facts(db, import_ids)
    # Detach source-layer references before deleting their imports or folios.
    db.query(MemberCoverage).filter(MemberCoverage.last_import_id.in_(import_ids)).update(
        {MemberCoverage.last_import_id: None}, synchronize_session="fetch")
    db.query(FolioSighting).filter(FolioSighting.import_id.in_(import_ids)).delete(synchronize_session="fetch")
    db.query(SourceDifference).filter(SourceDifference.import_id.in_(import_ids),
        SourceDifference.kind.in_(("held_ambiguous", "held_reversal")), SourceDifference.resolved_at.is_(None)).update(
        {SourceDifference.resolved_at: datetime.now(timezone.utc), SourceDifference.resolution: "discard"}, synchronize_session="fetch")
    db.query(SourceDifference).filter(SourceDifference.import_id.in_(import_ids)).update(
        {SourceDifference.import_id: None}, synchronize_session="fetch")
    for folio_id in folio_ids:
        folio = db.get(Folio, folio_id)
        if folio is None:
            continue
        if db.query(Transaction.id).filter(Transaction.folio_id == folio_id).first() is None:
            _clear_folio_source_data(db, [folio_id])
            db.delete(folio)
    db.query(Import).filter(Import.id.in_(import_ids)).delete(synchronize_session=False)
    db.flush()
    for stale in imports:
        db.expunge(stale)

    for member_id in member_ids:
        coverage.rebuild_coverage(db, member_id)
        remaining = db.query(Import).filter_by(household_member_id=member_id, status=ImportStatus.CONFIRMED).all()
        newest = max(remaining, key=lambda record: (record.statement_to_date or date.min,
            (record.confirmed_at or record.uploaded_at).replace(tzinfo=timezone.utc), str(record.id)), default=None)
        closings = cas_closings(newest.raw_parser_output) if newest is not None else []
        for folio in db.query(Folio).filter_by(household_member_id=member_id).all():
            scheme = db.get(Scheme, folio.scheme_id)
            closing = next((entry["close"] for entry in closings
                            if normalise_folio_key(entry.get("folio") or "") == folio.folio_key
                            and _same_scheme(entry, scheme)), None)
            post_import.units_check(db, folio, closing, newest.statement_to_date if newest else None)
            evaluate_folio_coverage_gaps(db, folio.id)

    removed: list[uuid.UUID] = []
    for member_id in member_ids:
        member = db.get(HouseholdMember, member_id)
        if member is None or member.relationship == Relationship.SELF:
            continue  # self is never removed, and its PAN is left alone
        if _head_change_lock_until(db, member_id) is not None:
            # The explicit removal is refused in delete_member_portfolio before anything is
            # deleted; this is the automatic "detected member with no statement left" removal.
            continue
        left = db.query(Import.id).filter(
            Import.household_member_id == member_id,
            Import.status.notin_(PREVIEW_STATUSES),
            Import.status.notin_(CAMS_PLACEHOLDER_STATUSES),
        ).first() is not None
        if left:
            continue
        # An untouched detected member exists only because of a statement (M17).
        if member_id in remove_member_ids or removed_with_last_import(member):
            discard_member_reviews(db, [member_id])
            if member_id not in remove_member_ids and not removed_with_last_import(member):
                continue
            _remove_member(db, member)
            removed.append(member_id)

    invalidate_member_snapshots(db, member_ids)
    # Bump first: the upsert row-locks analytics_recompute_status so a running
    # worker either waits and sees the new generation or has already written a
    # section that the delete below then removes.
    bump_recompute_generation(db, user_id)
    db.query(AnalyticsSection).filter(AnalyticsSection.user_id == user_id).delete(synchronize_session=False)
    if before_commit is not None:
        before_commit(db, import_ids)
    db.commit()

    # After commit: cache invalidation (a racing read could otherwise publish
    # a pre-delete result under the new generation) and the stored files.
    for member_id in member_ids:
        invalidate_holdings_cache(member_id)
        if background_tasks is not None and member_id not in removed:
            background_tasks.add_task(rebuild_member_snapshots, member_id)
    deleted_file = False
    for reference in references:
        try:
            deleted_file = release_file_if_unreferenced(db, reference, storage) or deleted_file
        except Exception:
            # Rows are already gone; the 30-day lifecycle rule reaps the object.
            logger.exception("Could not delete stored CAS file %s after import deletion", reference)
    return DeleteResult(deleted_count, removed, deleted_file)


def delete_import(
    db: Session,
    user_id: uuid.UUID,
    import_id: uuid.UUID,
    scope: DeleteScope,
    storage: FileStorage = default_file_storage,
    *, background_tasks: BackgroundTasks | None = None,
    before_commit: Callable[[Session, list[uuid.UUID]], None] | None = None,
) -> DeleteResult:
    owned = db.query(Import).join(HouseholdMember, HouseholdMember.id == Import.household_member_id).filter(
        HouseholdMember.user_id == user_id
    ).filter(Import.status.notin_(PREVIEW_STATUSES))
    target = owned.filter(Import.id == import_id).first()
    if target is None:
        raise ImportNotFoundError()
    if scope == "group" and target.upload_group_id is not None:
        imports = owned.filter(Import.upload_group_id == target.upload_group_id).all()
    else:
        imports = [target]
    return _delete_imports(db, user_id, imports, remove_member_ids=set(), storage=storage,
                          background_tasks=background_tasks, before_commit=before_commit)


def delete_member_portfolio(
    db: Session,
    user_id: uuid.UUID,
    member_id: uuid.UUID,
    remove_member: bool,
    storage: FileStorage = default_file_storage,
    *, background_tasks: BackgroundTasks | None = None,
) -> DeleteResult:
    member = db.query(HouseholdMember).filter_by(id=member_id, user_id=user_id).first()
    if member is None:
        raise ImportNotFoundError()
    if remove_member:
        from app.services.assets.privacy import on_member_removed

        try:
            on_member_removed(db, member_id)  # before any deletion, so the user gets a clear refusal
        except ValueError as exc:
            raise MemberOwnsAssetError(str(exc)) from exc
        lock_until = _head_change_lock_until(db, member_id)
        if lock_until is not None:
            raise MemberRemovalBlockedError(lock_until)
    imports = db.query(Import).filter(Import.household_member_id == member_id, Import.status.notin_(PREVIEW_STATUSES)).all()
    if not imports:
        # Nothing imported: still honour remove_member for a non-self member.
        result = DeleteResult(0)
        if remove_member and member.relationship != Relationship.SELF:
            _remove_member(db, member)
            bump_recompute_generation(db, user_id)
            db.query(AnalyticsSection).filter(AnalyticsSection.user_id == user_id).delete(synchronize_session=False)
            db.commit()
            invalidate_holdings_cache(member_id)
            result.removed_member_ids = [member_id]
        return result
    return _delete_imports(
        db, user_id, imports, remove_member_ids={member_id} if remove_member else set(), storage=storage, background_tasks=background_tasks
    )
