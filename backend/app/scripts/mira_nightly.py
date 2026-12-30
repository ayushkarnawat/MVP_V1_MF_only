"""Cron entry point for Mira nightly housekeeping, watches, and reminders (01:45 IST)."""
import sys

from app.services.mira.nightly import run_nightly


def main() -> int:
    result = run_nightly()
    print(f"MIRA_NIGHTLY counts={result['counts']} failed={len(result['failed'])} left={len(result['left'])}")
    return 1 if result['failed'] else 0


if __name__ == '__main__':
    sys.exit(main())
