"""Admin projection and audited resolution of source differences."""
import uuid
import logging
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.admin import AdminUser
from app.models.analytics import AnalyticsRecomputeStatus, AnalyticsSection
from app.models.enums import ImportStatus
from app.models.folio import Folio, normalise_folio_key
from app.models.folio_fact import FolioFact, FolioFactHistory
from app.models.imports import Import
from app.models.member_coverage import FolioSighting
from app.models.reference import Scheme
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.admin.audit import _lock_writer, audit
from app.services.admin.crypto import redact
from app.services.admin.roles import has_permission
from app.services.analytics.dispatch import _build_dispatcher
from app.services.analytics.recompute import bump_recompute_generation, try_claim_recompute
from app.services.dashboard.holdings import invalidate_holdings_cache
from app.services.dashboard.snapshots import invalidate_member_snapshots
from app.services.import_.coverage import _folios_of_import, source_of
from app.services.import_.coverage_gap import evaluate_folio_coverage_gaps
from app.services.import_.differences import resolve_difference
from app.services.import_.post_import import units_check

KINDS = {"near_link", "held_ambiguous", "held_reversal", "units_differ"}
logger = logging.getLogger(__name__)


class AlreadyResolved(Exception):
    pass


class SideRow(BaseModel):
    transaction_id: uuid.UUID | None = None
    date: date
    type: str
    amount: str | None = None
    units: str | None = None
    nav: str | None = None


class SideText(BaseModel):
    label: str | None = None
    text: str
    rows: list[SideRow] = Field(default_factory=list)


class QueueRow(BaseModel):
    id: uuid.UUID
    kind: str
    account_label: str
    folio_label: str
    what: str
    side_a: SideText
    side_b: SideText
    action: str


class QualityTiles(BaseModel):
    source_differences: int
    held_folios: int
    units_differ: int
    stuck_cams_requests: int


def _utc(at: datetime) -> datetime:
    return at.replace(tzinfo=timezone.utc) if at.tzinfo is None else at.astimezone(timezone.utc)


def _visible(row: SourceDifference) -> bool:
    if row.kind == "near_link":
        return row.resolution == "link" and not row.detail.get("seen_at")
    return row.kind in KINDS and row.resolved_at is None


def _pending(db: Session) -> list[SourceDifference]:
    return [r for r in db.scalars(select(SourceDifference).where(SourceDifference.kind.in_(KINDS))) if _visible(r)]


def tiles(db: Session, now: datetime) -> QualityTiles:
    pending = [r for r in _pending(db) if _utc(r.created_at) <= _utc(now)]
    stuck = db.scalars(select(Import.id).where(Import.status == ImportStatus.WAITING_FOR_USER,
                      Import.source_tab == "request", Import.uploaded_at < now - timedelta(days=7))).all()
    return QualityTiles(source_differences=sum(r.kind == "near_link" for r in pending),
        held_folios=len({r.folio_id for r in pending if r.kind.startswith("held_")}),
        units_differ=sum(r.kind == "units_differ" for r in pending), stuck_cams_requests=len(stuck))


def _label(imp: Import | None, *, dated: bool = False) -> str | None:
    route = source_of(imp) if imp else None
    if route is None:
        return None
    source = "CAS" if route == "cas" else "MF Central"
    on = imp.statement_to_date
    return f"{source} of {on.strftime('%d %b').lstrip('0')} says" if dated and on else f"{source} says"


def _observation(db: Session, diff: SourceDifference) -> Import | None:
    """Folio-linked evidence only; member-level coverage cannot establish a source."""
    linked = set(db.scalars(select(FolioSighting.import_id).where(FolioSighting.folio_id == diff.folio_id)))
    for model in (FolioFact, FolioFactHistory):
        linked.update(db.scalars(select(model.import_id).where(model.folio_id == diff.folio_id)))
    records = db.scalars(select(Import).where(Import.household_member_id == diff.member_id,
                         Import.status == ImportStatus.CONFIRMED)).all()
    candidates = [imp for imp in records if _utc(imp.confirmed_at or imp.uploaded_at) <= _utc(diff.created_at)
                  and (imp.id in linked or diff.folio_id in _folios_of_import(db, imp))]
    return max(candidates, key=lambda imp: (_utc(imp.confirmed_at or imp.uploaded_at),
               imp.statement_to_date or date.min, str(imp.id)), default=None)


def _side(rows: list[SideRow], label: str | None) -> SideText:
    text = "; ".join(f"{r.type.replace('_', ' ').capitalize()} {r.amount or '—'} · "
                     f"{r.date.strftime('%d %b').lstrip('0')} · {r.units or '—'} units" for r in rows)
    return SideText(label=label, text=text, rows=rows)


def queue(db: Session, *, kind: str | None, cursor: uuid.UUID | None, limit: int | None = 100) -> list[QueueRow]:
    if kind is not None and kind not in KINDS:
        raise ValueError("Unknown difference kind")
    pending = sorted((r for r in _pending(db) if kind is None or r.kind == kind),
                     key=lambda r: (_utc(r.created_at), str(r.id)), reverse=True)
    if cursor is not None:
        anchor = db.get(SourceDifference, cursor)
        if anchor is None:
            raise ValueError("Unknown cursor")
        pending = [r for r in pending if (_utc(r.created_at), str(r.id)) < (_utc(anchor.created_at), str(anchor.id))]
    output = []
    for diff in pending[:limit]:
        member = db.get(HouseholdMember, diff.member_id)
        folio = db.get(Folio, diff.folio_id) if diff.folio_id else None
        scheme = db.get(Scheme, folio.scheme_id) if folio else None
        imp = db.get(Import, diff.import_id) if diff.import_id else None
        if diff.kind == "units_differ":
            imp = imp or _observation(db, diff)
            a = SideText(label=_label(imp, dated=True), text=f"Closing {diff.detail.get('closing_units', '—')}")
            b = SideText(label="Our total", text=f"Our total {diff.detail.get('our_units', '—')}")
            what, action = f"Units differ by {diff.detail.get('difference', '—')}", "open"
        else:
            ids = [uuid.UUID(value) for value in diff.detail.get("candidates", [])]
            saved = db.scalars(select(Transaction).where(Transaction.id.in_(ids), Transaction.folio_id == diff.folio_id)
                               .order_by(Transaction.date, Transaction.id)).all()
            other_imports = [db.get(Import, t.import_id) for t in saved]
            same_route = imp is not None and any(source_of(i) == source_of(imp) for i in other_imports if i)
            a = _side([SideRow(**{key:r.get(key) for key in ("date", "type", "amount", "units", "nav")})
                       for r in diff.detail.get("rows", [])], _label(imp, dated=same_route))
            labels = list(dict.fromkeys(_label(i, dated=same_route) for i in other_imports))
            b = _side([SideRow(transaction_id=t.id, date=t.date, type=t.type.value,
                      amount=str(t.amount), units=str(t.units), nav=str(t.nav)) for t in saved],
                      "; ".join(label for label in labels if label) or None)
            what, action = ("Linked: source rows differ", "seen") if diff.kind == "near_link" else (
                "Held: reversal needs review" if diff.kind == "held_reversal" else f"Held: {len(saved)} possible matches", "resolve")
        output.append(QueueRow(id=diff.id, kind=diff.kind, account_label=f"Family {str(member.user_id)[:8]}",
            folio_label=f"{redact(scheme.name)} ••••{folio.folio_number[-4:]}" if folio and scheme else "Folio unavailable",
            what=what, side_a=a, side_b=b, action=action))
    return output


def _latest_closing_units(db: Session, folio: Folio) -> tuple[Decimal, date] | None:
    scheme = db.get(Scheme, folio.scheme_id)
    imports = db.scalars(select(Import).where(Import.household_member_id == folio.household_member_id,
        Import.status == ImportStatus.CONFIRMED, Import.statement_to_date.is_not(None))).all()
    imports = sorted(imports, key=lambda imp: (imp.statement_to_date,
        _utc(imp.confirmed_at or imp.uploaded_at), str(imp.id)), reverse=True)
    for imp in imports:
        for entry in (imp.raw_parser_output or {}).get("folios") or []:
            if normalise_folio_key(entry.get("folio") or "") != folio.folio_key:
                continue
            for raw in entry.get("schemes") or []:
                if raw.get("isin") and (scheme.isin or scheme.isin_reinvest):
                    same = raw["isin"] in (scheme.isin, scheme.isin_reinvest)
                elif raw.get("amfi") and scheme.amfi_code:
                    same = str(raw["amfi"]) == scheme.amfi_code
                else:
                    same = (raw.get("scheme") or "").casefold() == scheme.name.casefold()
                if same:
                    closing = raw.get("close")
                    return (Decimal(str(closing)), imp.statement_to_date) if closing is not None else None
    # Older imports may have no parser output. The mismatch still carries
    # closing evidence for the date of the folio's last check.
    mismatch = db.scalar(select(SourceDifference).where(SourceDifference.folio_id == folio.id,
        SourceDifference.kind == "units_differ", SourceDifference.resolved_at.is_(None))
        .order_by(SourceDifference.created_at.desc()).limit(1))
    if mismatch and mismatch.detail.get("closing_units") is not None and folio.units_check_on is not None:
        return Decimal(mismatch.detail["closing_units"]), folio.units_check_on
    return None


def _authorize(db: Session, actor: AdminUser, reason: str) -> AdminUser:
    if not reason.strip():
        raise ValueError("A reason is required")
    _lock_writer(db)
    current = db.scalar(select(AdminUser).where(AdminUser.id == actor.id).execution_options(populate_existing=True))
    if current is None or current.status != "active" or not has_permission(current.role, "dataquality.run"):
        raise PermissionError("Permission denied")
    return current


def resolve(db: Session, actor: AdminUser, difference_id: uuid.UUID, *,
            action: Literal["add", "link", "discard", "seen"], link_to: uuid.UUID | None, reason: str) -> None:
    refresh = None
    try:
        current = _authorize(db, actor, reason)
        diff = db.scalar(select(SourceDifference).where(SourceDifference.id == difference_id).with_for_update()
                         .execution_options(populate_existing=True))
        if diff is None:
            raise LookupError("Difference not found")
        if not _visible(diff):
            raise AlreadyResolved("Difference already resolved")
        before = {"resolution": diff.resolution, "seen_at": diff.detail.get("seen_at")}
        if action == "seen" and diff.kind == "near_link" and link_to is None:
            seen = {"seen_at": datetime.now(timezone.utc).isoformat(), "seen_by": str(current.id)}
            diff.detail = {**diff.detail, **seen}
            after = {"resolution": diff.resolution, **seen}
        elif action in {"add", "link", "discard"} and diff.kind in {"held_ambiguous", "held_reversal"}:
            if action != "link" and link_to is not None:
                raise ValueError("Link target only allowed for link")
            resolve_difference(db, diff.id, action=action, link_to=link_to, actor=str(current.id))
            if action == "add":
                member = db.get(HouseholdMember, diff.member_id)
                folio = db.get(Folio, diff.folio_id)
                statement = _latest_closing_units(db, folio)
                if statement is not None:
                    units_check(db, folio, *statement)
                elif folio.units_check != "differs":
                    units_check(db, folio, None, None)
                evaluate_folio_coverage_gaps(db, folio.id)
                invalidate_member_snapshots(db, [member.id])
                bump_recompute_generation(db, member.user_id)
                db.query(AnalyticsSection).filter_by(user_id=member.user_id).delete(synchronize_session=False)
                refresh = member.id, member.user_id
            after = {"resolution": diff.resolution, "resolved_by": str(current.id)}
        else:
            raise ValueError("Action is not available for this difference")
        audit(db, current, f"quality.{action}", str(diff.id), before=before, after=after, reason=reason)
        db.commit()
    except Exception:
        db.rollback()
        raise
    if refresh is not None:
        member_id, account_id = refresh
        invalidate_holdings_cache(member_id)
        if try_claim_recompute(db, account_id):
            claimed_at = db.scalar(select(AnalyticsRecomputeStatus.started_at).where(
                AnalyticsRecomputeStatus.user_id == account_id))
            try:
                dispatched = _build_dispatcher().dispatch(account_id)
            except Exception:
                logger.warning("Analytics dispatch failed after quality resolution")
                dispatched = False
            if not dispatched:
                db.execute(update(AnalyticsRecomputeStatus).where(AnalyticsRecomputeStatus.user_id == account_id,
                    AnalyticsRecomputeStatus.started_at == claimed_at).values(started_at=None))
                db.commit()
