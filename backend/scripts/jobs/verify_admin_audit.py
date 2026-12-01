import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sqlalchemy import select

from app.db.session import SessionLocal
from app.models.admin import AdminUser
from app.services.admin.audit import ChainReport, verify_chain
from scripts.job_summary import emit_summary


def send_owner_alert(address: str, report: ChainReport) -> None:
    from app.services.auth.email_provider import get_email_provider

    get_email_provider().send_email(to=address, subject="Unifolio audit chain needs attention",
                                    body=f"Audit verification failed at line {report.first_bad_id}. Review the admin audit log.")


def main() -> int:
    try:
        with SessionLocal() as db:
            report = verify_chain(db)
            owners = list(db.scalars(select(AdminUser.email).where(AdminUser.role == "owner", AdminUser.status == "active"))) if not report.ok else []
        emit_summary(checked=report.checked, head_id=report.head_id or 0, head_hash=report.head_hash or "", chain_ok=int(report.ok))
        for address in owners:
            try:
                send_owner_alert(address, report)
            except Exception:
                print("Audit alert delivery failed.", file=sys.stderr)
        return 0 if report.ok else 1
    except Exception:
        print("Audit verification failed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
