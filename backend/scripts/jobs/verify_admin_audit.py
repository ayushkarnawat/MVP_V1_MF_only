import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models.admin import AdminUser, AdminAuditVerification
from app.services.admin.audit import ChainReport, verify_chain, _lock_writer
from app.services.admin.reminders import run_due_reminders
from scripts.job_summary import emit_summary


def send_owner_alert(address: str, report: ChainReport) -> None:
    from app.services.auth.email_provider import get_email_provider

    get_email_provider().send_email(to=address, subject="Unifolio audit chain needs attention",
                                    body=f"Audit verification failed at line {report.first_bad_id}. Review the admin audit log.")


def main() -> int:
    try:
        with SessionLocal() as db:
            _lock_writer(db)
            # Keep the highest head ever observed, including failed runs. A shorter
            # failed run must never reset the baseline and bless a later rollback.
            previous = db.scalar(select(AdminAuditVerification).order_by(
                func.coalesce(AdminAuditVerification.head_id, 0).desc(), AdminAuditVerification.id).limit(1))
            report = verify_chain(db, expected_head=(previous.head_id, previous.head_hash) if previous else None)
            db.add(AdminAuditVerification(head_id=report.head_id, head_hash=report.head_hash, ok=report.ok))
            owners = list(db.scalars(select(AdminUser.email).where(AdminUser.role == "owner", AdminUser.status == "active"))) if not report.ok else []
            db.commit()
        emit_summary(checked=report.checked, head_id=report.head_id or 0, head_hash=report.head_hash or "", chain_ok=int(report.ok))
        for address in owners:
            try:
                send_owner_alert(address, report)
            except Exception:
                print("Audit alert delivery failed.", file=sys.stderr)
        try:
            with SessionLocal() as db:
                run_due_reminders(db, datetime.now(ZoneInfo("Asia/Kolkata")).date())
                db.commit()
        except Exception:
            print("Reminder delivery failed.", file=sys.stderr)
        return 0 if report.ok else 1
    except Exception:
        print("Audit verification failed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
