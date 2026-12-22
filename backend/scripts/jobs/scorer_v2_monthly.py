#!/usr/bin/env python3
"""Compute monthly Scorer V2 scores after the disclosure inputs arrive."""
import argparse
from collections.abc import Collection
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_DOWN
import json
import logging
from pathlib import Path
import sys
from time import monotonic_ns
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.analytics.scorer_v2.inputs import _latest_ters, load_inputs
from app.services.analytics.scorer_v2.persist import WriteSummary, write_month
from app.services.analytics.scorer_v2.pipeline import score_group
from app.services.analytics.scorer_v2.report import (
    default_as_of, diagnostic_group, full_nav_count, month_end, renamed_short_history, run_summary, sanity_report,
)
from app.services.analytics.scorer_v2.universe import build_universe

logger = logging.getLogger(__name__)


def ter_coverage(db: Session, scheme_ids: Collection[UUID], as_of: date) -> Decimal:
    ids = set(scheme_ids)
    if not ids:
        return Decimal(1)
    ters = _latest_ters(db, list(ids), as_of)
    return Decimal(sum(not ter.stale for ter in ters.values())) / Decimal(len(ids))


def run(db: Session, as_of: date, *, dry_run: bool = False) -> int:
    started = monotonic_ns()
    groups = build_universe(db, as_of)
    ranked_ids = {ref.scheme_id for group in groups if group.flag != 'not_ranked'
                  for ref in group.full}
    ter_share = ter_coverage(db, ranked_ids, as_of)
    ter_missing = not dry_run and ter_share < Decimal('0.5')
    results, failed = [], []
    excluded = set()
    peers = {}
    risk_free_missing = False
    for group in groups:
        try:
            # A database error in one group must not poison the remaining transaction.
            with db.begin_nested():
                bundle = load_inputs(db, group, as_of)
                rows = score_group(group, bundle, as_of)
                if dry_run and group.flag == 'not_ranked':
                    diagnostic = diagnostic_group(group)
                    peers[(group.category_key, group.plan_type)] = full_nav_count(
                        diagnostic, load_inputs(db, diagnostic, as_of))
                else:
                    peers[(group.category_key, group.plan_type)] = (
                        rows[0].peer_count if rows else len(group.full))
            results.extend(rows)
        except Exception as error:
            failed.append(f'{group.category_key}:{group.plan_type}')
            excluded.add((group.category_key, group.plan_type))
            if isinstance(error, ValueError) and str(error).startswith('risk-free input missing'):
                risk_free_missing = True
            logger.exception('Scorer V2 group failed: %s', failed[-1])
    if failed:
        logger.warning('SCORER_V2_ALERT group_failed=%s', ','.join(failed))
    if ter_missing:
        logger.warning('SCORER_V2_ALERT ter_missing share=%s', ter_share.quantize(Decimal('0.01'), ROUND_DOWN))
    if risk_free_missing or ter_missing:
        if risk_free_missing:
            logger.warning('SCORER_V2_ALERT risk_free_missing')
        summary = WriteSummary(as_of, 0, 0, 0, {}, [], [])
        db.rollback()
    else:
        summary = write_month(db, as_of, results, dry_run=dry_run, exclude_groups=excluded)
        if not dry_run:
            db.commit()
    if summary.held:
        logger.warning('SCORER_V2_ALERT held=%s', summary.held)
    if summary.gaps:
        logger.warning('SCORER_V2_ALERT gaps=%s', len(summary.gaps))
    seconds = Decimal(monotonic_ns() - started) / Decimal(1_000_000_000)
    print('JOB_SUMMARY ' + json.dumps(run_summary(as_of, groups, results, summary, failed, seconds)))
    if dry_run:
        report = sanity_report(groups, results, summary, peer_counts=peers)
        report['ter_share'] = str(ter_share.quantize(Decimal('0.01'), ROUND_DOWN))
        report['renamed_short_history'] = renamed_short_history(db, groups, as_of)
        print('DRY_RUN_REPORT ' + json.dumps(report))
    return int(bool(failed) or ter_missing)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', type=month_end)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    as_of = args.as_of or default_as_of(datetime.now(timezone.utc))
    try:
        with SessionLocal() as db:
            return run(db, as_of, dry_run=args.dry_run)
    except Exception:
        logger.exception('SCORER_V2_ALERT fatal=1')
        return 1


if __name__ == '__main__':
    sys.exit(main())
