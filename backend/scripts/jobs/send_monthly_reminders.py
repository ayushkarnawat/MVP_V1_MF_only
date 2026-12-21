import argparse
import sys
from dataclasses import asdict
from datetime import date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.db.session import SessionLocal
from app.services.freshness_reminders import send_monthly_reminders
from scripts.job_summary import emit_summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--day', type=date.fromisoformat, help='Run date in IST (YYYY-MM-DD)')
    args = parser.parse_args()
    ist = ZoneInfo('Asia/Kolkata')
    now = datetime.combine(args.day, time(10), tzinfo=ist) if args.day else datetime.now(ist)
    with SessionLocal() as db:
        result = send_monthly_reminders(db, now, force=args.force)
        db.commit()
    if result.accounts_failed:
        # run-job.sh mails ops for any *_ALERT line; the failed accounts are retried on the next daily run.
        print(f'MONTHLY_REMINDER_ALERT failed={result.accounts_failed}')
    emit_summary(**asdict(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())
