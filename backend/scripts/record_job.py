import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.session import SessionLocal
from app.services.admin.job_catalog import sync_registry
from app.services.admin.job_recording import end_execution, start_execution


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start")
    start.add_argument("job")
    start.add_argument("--triggered-by", default="cron")
    end = commands.add_parser("end")
    end.add_argument("id", type=int)
    end.add_argument("--exit-code", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        with SessionLocal() as db:
            if args.command == "start":
                sync_registry(db)
                execution_id = start_execution(db, args.job, triggered_by=args.triggered_by)
                db.commit()
                print(execution_id)
            else:
                end_execution(db, args.id, exit_code=args.exit_code, output=sys.stdin.read())
                db.commit()
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
