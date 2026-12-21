"""READ-ONLY diagnosis for two staging problems seen on 20-21 Dec 2026 (nothing is written, nothing is committed).

  A. Explore: "Couldn't load Fund at a glance" on a fund page. Calls the same function the page calls
     (services.explore.overview.overview) for the named scheme and for a sample of other schemes, and reports
     which fail and with what error type.
  B. Lifetime returns shown negative (-17.9% p.a.) on a portfolio that is in profit. For each household member of
     the chosen user it prints the lifetime and current-holdings return, and the dated cash-flow shape behind it
     (rows and rupees by year and type, future-dated rows, rows with a zero amount, the opening-lot flag).

Run INSIDE the backend container on the staging VM (the repo copy of this file is not in the image, so copy it in):
    cd /opt/unifolio-redesign/deploy/leapswitch
    sudo docker compose cp ../../backend/scripts/diagnose_qa_dec21.py backend:/tmp/diagnose_qa_dec21.py
    sudo docker compose exec -T backend python -I /tmp/diagnose_qa_dec21.py --scheme-id 119492d1-3468-4fd0-b104-c33ecb72cd24 2>&1 | tee /tmp/diagnose_qa_dec21.txt

Prints no emails, tokens or names of people: members appear as M1, M2 ... Fund names and rupee totals are printed.
"""
import argparse
import asyncio
import sys
import traceback
import uuid
from collections import defaultdict
from decimal import Decimal

sys.path.insert(0, "/app")

from sqlalchemy import func, select

from app.db.session import SessionLocal
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember
from app.services.dashboard.holdings import compute_holdings
from app.services.dashboard.xirr import _FUND_RELEVANT_TYPES, calculate_dashboard_xirr, net_signed_flows


def part_a(db, scheme_id: uuid.UUID, user_id: uuid.UUID, sample: int) -> None:
    from app.services.explore.overview import overview
    print("== A. Explore overview() ==")
    held = [row[0] for row in db.execute(select(Folio.scheme_id).distinct()).all()]
    others = [row[0] for row in db.execute(select(Scheme.id).order_by(func.random()).limit(sample)).all()]
    ids = [scheme_id] + [s for s in dict.fromkeys(held + others) if s != scheme_id]
    failures = defaultdict(list)
    ok = 0
    ok_ids, bad_ids = [], []
    for sid in ids:
        try:
            overview(db, user_id, sid)
            ok += 1
            ok_ids.append(sid)
        except Exception as exc:  # report the failure, never stop
            db.rollback()
            bad_ids.append(sid)
            frames = traceback.extract_tb(exc.__traceback__)
            where = "%s:%s" % (frames[-1].filename.split("/app/")[-1], frames[-1].lineno) if frames else "?"
            name = db.get(Scheme, sid)
            failures[type(exc).__name__ + " @ " + where].append(
                ("TARGET " if sid == scheme_id else "") + ((name.name if name else str(sid))[:60]) + " | " + str(exc)[:120].replace("\n", " "))
    print("schemes tried: %d  ok: %d  failed: %d" % (len(ids), ok, len(ids) - ok))
    for key, items in sorted(failures.items(), key=lambda kv: -len(kv[1])):
        print("  %3d x %s" % (len(items), key))
        for line in items[:4]:
            print("        " + line)
    # Is a missing stored expense ratio what separates failing funds from working ones?
    from sqlalchemy import text as t
    for label, ids_ in (("FAILED", bad_ids), ("OK", ok_ids)):
        if ids_:
            row = db.execute(t("SELECT count(*), count(*) FILTER (WHERE ter IS NULL) FROM explore_fund_metrics WHERE scheme_id = ANY(:i)"),
                             {"i": ids_}).one()
            pub = db.execute(t("SELECT count(DISTINCT scheme_id) FROM scheme_ter WHERE ter_value IS NOT NULL AND scheme_id = ANY(:i)"),
                             {"i": ids_}).scalar()
            print("  %s funds: %d tried; with a metrics row: %d, of which no stored TER: %d; with a published TER: %d" % (label, len(ids_), row[0], row[1], pub))


def part_b(db, user_id: uuid.UUID, only_negative: bool = False, live: bool = False) -> None:
    print("== B. Lifetime return, user %s... ==" % str(user_id)[:8])
    members = db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user_id)
                         .order_by(HouseholdMember.created_at, HouseholdMember.id)).all()
    groups = [("Family", [m.id for m in members])] + [("M%d" % (i + 1), [m.id]) for i, m in enumerate(members)]
    for label, ids in groups:
        # live=True follows the screen's own path (compute_holdings with its defaults); the default is the stored-prices path.
        if live:
            # The app keeps one shared web client tied to the event loop that first used it; each asyncio.run here makes a
            # new loop, so drop the old client first (the app itself runs in a single loop and never hits this).
            import app.services.dashboard.nav as nav_module
            nav_module._nav_http_client = None
            # Nothing may be saved: the live path normally commits missing fund prices to nav_history, so turn that
            # commit into a no-op; the final rollback then discards them.
            async def _no_commit(_db):
                db.flush()
            nav_module.commit_off_loop = _no_commit
            db.commit = db.flush
        holdings = asyncio.run(compute_holdings(db, ids) if live else compute_holdings(db, ids, allow_stale_today=True, stored_only=True))
        summary = calculate_dashboard_xirr(db, ids, holdings)
        value = sum((Decimal(h.current_value) for h in holdings if h.current_value is not None), Decimal(0))
        negative = summary.lifetime_xirr is not None and Decimal(summary.lifetime_xirr) < 0
        if only_negative and not negative:
            print("-- %s: value=%s lifetime_xirr=%s (not negative, detail skipped)" % (label, value, summary.lifetime_xirr))
            continue
        print("-- %s: holdings=%d value=%s lifetime_xirr=%s current_xirr=%s since_purchase=%s opening_lot=%s" % (
            label, len(holdings), value, summary.lifetime_xirr, summary.current_holdings_xirr,
            summary.lifetime_since_purchase, summary.has_opening_lot))
        txns = [t for t, in db.execute(select(Transaction).join(Folio, Folio.id == Transaction.folio_id)
                .where(Folio.household_member_id.in_(ids), Transaction.type.in_(_FUND_RELEVANT_TYPES))).all()]
        by = defaultdict(lambda: [0, Decimal(0)])
        zero = future = 0
        for txn, signed in net_signed_flows(txns):
            by[(txn.date.year, txn.type.name)][0] += 1
            by[(txn.date.year, txn.type.name)][1] += signed
            zero += signed == 0
            future += txn.date > __import__("datetime").date.today()
        print("   rows=%d zero_amount=%d future_dated=%d" % (len(txns), zero, future))
        for (year, kind), (count, total) in sorted(by.items()):
            print("   %d %-18s n=%-4d signed_total=%s" % (year, kind, count, total))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scheme-id", default="00000000-0000-0000-0000-000000000000", help="the Nippon India Large Cap scheme id from the page address")
    parser.add_argument("--sample", type=int, default=60)
    parser.add_argument("--all-users", action="store_true", help="part B only: every user, detail only for negative returns")
    parser.add_argument("--live", action="store_true", help="part B: use the screen's own live holdings path instead of stored prices; drops READ ONLY (nothing is committed)")
    parser.add_argument("--user-prefix", default=None, help="part B: only the user whose id starts with this (e.g. e1e8c6ed)")
    parser.add_argument("--detail", action="store_true", help="part B: print the flow detail even when the return is not negative")
    parser.add_argument("--skip-a", action="store_true", help="skip the Explore check (part A)")
    args = parser.parse_args()
    with SessionLocal() as db:
        if not args.live:
            db.execute(__import__("sqlalchemy").text("SET TRANSACTION READ ONLY"))
        user_id = db.execute(select(HouseholdMember.user_id).join(Folio, Folio.household_member_id == HouseholdMember.id)
                             .group_by(HouseholdMember.user_id).order_by(func.count(Folio.id).desc()).limit(1)).scalar()
        print("user with most folios: %s..." % str(user_id)[:8])
        from sqlalchemy import text as _t
        before = db.execute(_t("SELECT count(*) FROM nav_history")).scalar()
        if not args.skip_a:
            part_a(db, uuid.UUID(args.scheme_id), user_id, args.sample)
        if args.all_users:
            users = [r[0] for r in db.execute(select(HouseholdMember.user_id).join(Folio, Folio.household_member_id == HouseholdMember.id)
                     .group_by(HouseholdMember.user_id).order_by(func.count(Folio.id).desc())).all()]
            for uid in users:
                if args.user_prefix and not str(uid).startswith(args.user_prefix):
                    continue
                part_b(db, uid, only_negative=not args.detail, live=args.live)
        else:
            part_b(db, user_id, live=args.live)
        db.rollback()
        after = db.execute(_t("SELECT count(*) FROM nav_history")).scalar()
        print("nav_history rows before=%s after=%s (%s)" % (before, after, "unchanged" if before == after else "CHANGED"))


if __name__ == "__main__":
    main()
