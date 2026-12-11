import argparse
import sys
from dataclasses import asdict
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.db.session import SessionLocal
from app.services.assets.reminders import run_daily
from scripts.job_summary import emit_summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--day', type=date.fromisoformat, help='Run date in IST (YYYY-MM-DD)')
    args = parser.parse_args()
    ist = ZoneInfo('Asia/Kolkata')
    now = datetime.combine(args.day, time(8), tzinfo=ist) if args.day else datetime.now(ist)
    with SessionLocal() as db:
        result = run_daily(db, now)
        db.commit()
    if result.accounts_failed:
        print(f'ASSET_REMINDER_ALERT failed={result.accounts_failed}')
    emit_summary(**asdict(result))
    return 1 if result.accounts_failed else 0  # non-zero so run-job.sh raises its failure email


if __name__ == '__main__':
    sys.exit(main())
