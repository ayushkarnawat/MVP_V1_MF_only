"""Backfill shared source data; default preview executes no writes.

Parity note for the orchestrator (M5): parse the synthetic
Docs/CAS Files/synthetic/pdfs/realistic/r1_first_jobber_riya_3yr.pdf
(password MF@123), build an MF Central Detailed fixture from those same rows,
and compare units, ledger rows and FIFO gains folio by folio using mfc_mock.
This parity run and the rundeep.sh synthetic gate are not performed here.
The gate baseline includes the three pre-existing p20 opening-cost failures.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session

from app.models.enums import ImportStatus, SourceCasType
from app.models.folio import Folio, normalise_folio_key
from app.models.imports import Import
from app.models.member_coverage import FolioSighting
from app.models.reference import Scheme
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import _process_folio_lots
from app.services.import_ import coverage, facts
from app.services.import_.cas_facts import extract_cas_facts
from app.services.import_.post_import import units_check
from app.services.import_.reconciliation import cas_closings, _same_scheme
from app.services.lot_rules import LOT_CONSUMING_TYPES


@dataclass(frozen=True)
class BackfillReport:
    members: int = 0
    coverage: int = 0
    sightings: int = 0
    facts: int = 0
    units_checks: int = 0


def _end(record: Import) -> date | None:
    return record.statement_to_date or (record.confirmed_at.date() if record.confirmed_at else None)


def _order(record: Import) -> tuple:
    return (_end(record) or date.min, (record.confirmed_at or record.uploaded_at).replace(tzinfo=timezone.utc), str(record.id))


def _rank(fact: str, source: str) -> int:
    return 0 if fact == "arn" else facts.RICHNESS[fact].index("cas_cams" if source == "cas_kfintech" else source)


def _source(record: Import) -> str | None:
    if record.source_cas_type == SourceCasType.CAMS:
        return "cas_cams"
    if record.source_cas_type == SourceCasType.KFINTECH:
        return "cas_kfintech"
    if record.source_cas_type == SourceCasType.MFCENTRAL:
        return "mfcentral_summary" if str((record.raw_parser_output or {}).get("cas_type", "")).endswith("SUMMARY") else "mfcentral_detailed"
    return None


def _plan(db: Session, member: HouseholdMember) -> dict:
    records = sorted(db.query(Import).filter_by(household_member_id=member.id, status=ImportStatus.CONFIRMED).all(), key=_order)
    folios = db.query(Folio).filter_by(household_member_id=member.id).all()
    schemes = {row.id: row for row in db.query(Scheme).filter(Scheme.id.in_([folio.scheme_id for folio in folios])).all()}
    rows = db.query(Transaction).filter(Transaction.folio_id.in_([folio.id for folio in folios])).all()
    links = db.query(TransactionImport.import_id, Transaction.date, Transaction.folio_id).join(
        Transaction, (Transaction.id == TransactionImport.transaction_id) & (Transaction.date == TransactionImport.transaction_date)).join(
        Folio, Folio.id == Transaction.folio_id).filter(Folio.household_member_id == member.id).all()
    seen = {record.id: {link.folio_id for link in links if link.import_id == record.id} for record in records}
    desired_sightings, latest_seen, drafts = {}, {}, []
    for record in records:
        raw = record.raw_parser_output or {}
        source, route, end = _source(record), coverage.source_of(record), _end(record)
        for raw_folio in raw.get("folios") or []:
            for raw_scheme in raw_folio.get("schemes") or []:
                for folio in folios:
                    if normalise_folio_key(raw_folio.get("folio") or "") != folio.folio_key or not _same_scheme(raw_scheme, schemes[folio.scheme_id]):
                        continue
                    seen[record.id].add(folio.id)
                    if source is not None and record.statement_to_date is not None:
                        drafts.extend((folio.id, draft, source, record.statement_to_date, record.id)
                            for draft in extract_cas_facts(raw_folio, raw_scheme, raw.get("investor_info") or {}, statement_to=record.statement_to_date))
        if route is not None and end is not None:
            for folio_id in seen[record.id]:
                desired_sightings[(folio_id, route)] = (end, record.id)
                latest_seen[folio_id] = (end, record.source_cas_type.value, record.id)
    desired_coverage = {}
    for route in ("cas", "mfcentral"):
        candidates = [record for record in records if coverage.source_of(record) == route]
        if candidates:
            latest = candidates[-1]
            ids = {record.id for record in candidates}
            first = min((link.date for link in links if link.import_id in ids), default=None)
            desired_coverage[route] = (first, _end(latest), latest.id, len(seen[latest.id]))
    old_coverage = {view.source: (view.first_date, view.covered_to, view.last_import_id, view.folios_seen)
                    for view in coverage.coverage_for_member(db, member.id)}
    coverage_changes = sum(old_coverage.get(key) != desired_coverage.get(key) for key in old_coverage.keys() | desired_coverage.keys())
    old_sightings = {(row.folio_id, row.source): (row.as_of, row.import_id) for row in db.query(FolioSighting).filter(
        FolioSighting.folio_id.in_([folio.id for folio in folios])).all()}
    changed_folios = {key[0] for key in old_sightings.keys() | desired_sightings.keys() if old_sightings.get(key) != desired_sightings.get(key)}
    for folio in folios:
        latest = latest_seen.get(folio.id, (None, None, None))
        if (folio.last_seen_as_of, folio.last_seen_source, folio.last_seen_import_id) != latest:
            changed_folios.add(folio.id)
    current = {(folio_id, fact): (view.state, view.value, view.reason, view.source, view.as_of, view.import_id)
               for folio_id, values in facts.read_facts(db, [folio.id for folio in folios]).items() for fact, view in values.items()}
    desired = dict(current)
    for folio_id, draft, source, as_of, import_id in drafts:
        key = (folio_id, draft.fact)
        old = desired.get(key)
        if old is not None and ((as_of < old[4] and not (draft.state == "known" and old[0] == "unknown"))
                or (draft.state == "unknown" and old[0] == "known")
                or (as_of == old[4] and draft.state == old[0] and _rank(draft.fact, source) >= _rank(draft.fact, old[3]))):
            continue
        reason = "only_yes_no" if draft.fact == "nominee" and draft.state == "known" and draft.value.get("names") is None else draft.reason
        desired[key] = (draft.state, draft.value, reason, source, as_of, import_id)
    fact_changes = sum(current.get(key) != value for key, value in desired.items())
    checks = []
    closings = cas_closings(records[-1].raw_parser_output) if records else []
    as_of = records[-1].statement_to_date if records else None
    for folio in folios:
        close = next((entry["close"] for entry in closings if normalise_folio_key(entry.get("folio") or "") == folio.folio_key
                      and _same_scheme(entry, schemes[folio.scheme_id])), None)
        ledger = sorted((row for row in rows if row.folio_id == folio.id), key=lambda row: (row.date, row.type in LOT_CONSUMING_TYPES, str(row.id)))
        difference = abs(close - _process_folio_lots(ledger)[0]) if close is not None else None
        status = "not_checked" if close is None else "differs" if difference > Decimal("0.001") else "match"
        open_rows = db.query(SourceDifference).filter_by(folio_id=folio.id, kind="units_differ", resolved_at=None).all()
        changed = ((folio.units_check, folio.units_check_diff, folio.units_check_on) != (status, difference, as_of)
                   or (status == "differs" and not open_rows) or (status == "match" and bool(open_rows)))
        if changed:
            checks.append((folio, close, as_of))
    return {"coverage": coverage_changes, "sightings": len(changed_folios), "facts": fact_changes,
            "units_checks": len(checks), "drafts": drafts, "checks": checks}


def main(db: Session, *, dry_run: bool = True) -> BackfillReport:
    totals = {key: 0 for key in ("members", "coverage", "sightings", "facts", "units_checks")}
    with db.no_autoflush:
        members = db.query(HouseholdMember).all()
    for member in members:
        with db.no_autoflush:
            plan = _plan(db, member)
        if not any(plan[key] for key in ("coverage", "sightings", "facts", "units_checks")):
            continue
        totals["members"] += 1
        for key in ("coverage", "sightings", "facts", "units_checks"):
            totals[key] += plan[key]
        if dry_run:
            continue
        if plan["coverage"] or plan["sightings"]:
            coverage.rebuild_coverage(db, member.id)
        if plan["facts"]:
            for folio_id, draft, source, as_of, import_id in plan["drafts"]:
                facts.write_fact(db, folio_id=folio_id, fact=draft.fact, value=draft.value, state=draft.state,
                    reason=draft.reason, source=source, as_of=as_of, import_id=import_id)
        for folio, closing, as_of in plan["checks"]:
            units_check(db, folio, closing, as_of)
        db.flush()
    return BackfillReport(**totals)


if __name__ == "__main__":
    from app.db.session import SessionLocal

    parser = argparse.ArgumentParser(description="Preview source-layer counts; --apply writes changes.")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        with SessionLocal() as db:
            report = main(db, dry_run=not args.apply)
            if args.apply:
                db.commit()
        print(json.dumps(asdict(report)))
    except Exception as error:
        print(type(error).__name__, file=sys.stderr)
        raise SystemExit(1)
