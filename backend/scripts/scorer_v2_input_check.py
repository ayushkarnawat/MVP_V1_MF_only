#!/usr/bin/env python3
"""Check scorer inputs for the last three completed month-ends without writes."""
import argparse
from datetime import date, datetime, timezone
import json
import logging
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.services.analytics.scorer_v2.inputs import load_inputs
from app.services.analytics.scorer_v2.report import (
    default_as_of, diagnostic_group, input_status, last_three, month_end, no_holdings,
)
from app.services.analytics.scorer_v2.universe import build_universe


def run(db: Session, as_of: date) -> int:
    failed = False
    with db.no_autoflush:
        for month in last_three(as_of):
            groups = build_universe(db, month)
            if not groups:
                print('INPUT_CHECK ' + json.dumps(dict(as_of=month.isoformat(), universe='FAIL', groups=0)))
                failed = True
            for group in groups:
                diagnostic = diagnostic_group(group)
                report = input_status(diagnostic, load_inputs(db, diagnostic, month),
                                      no_holdings(db, diagnostic, month))
                report['as_of'] = month.isoformat()
                print('INPUT_CHECK ' + json.dumps(report))
                failed |= any(row['status'] == 'FAIL' for row in report['inputs'].values())
    return int(failed)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', type=month_end)
    args = parser.parse_args(argv)
    try:
        with SessionLocal() as db:
            return run(db, args.as_of or default_as_of(datetime.now(timezone.utc)))
    except Exception:
        logging.exception('Scorer V2 input check failed')
        return 1


if __name__ == '__main__':
    sys.exit(main())
