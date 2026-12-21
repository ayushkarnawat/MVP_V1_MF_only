"""READ-ONLY: why does Home show a small Equity share (and a big "Others") for an account that holds mostly equity funds?

For the chosen user (--user-prefix, first characters of the user id) and for each household member (M1, M2 ...) it prints:
  * the share of the portfolio value that the holdings disclosures cover (what Home's "as disclosed" split rests on),
  * every held fund with its AMC, SEBI category, value share, whether a disclosure was selected and its as-of date,
  * the equity share if uncovered funds were sorted by SEBI category instead (the recommended fix),
  * the stored "asset_allocation" section Home reads: when it was computed and its covered/total value.
Nothing is written. Fund names and rupee shares are printed; no people's names.

Run (same way as the other diagnosis scripts, copy into the backend container first):
    sudo docker compose exec -T backend sh /app/docker-entrypoint.sh python -I /tmp/diagnose_home_allocation.py --user-prefix e1e8c6ed < /dev/null 2>&1 | tee /tmp/dha.txt
"""
import argparse
import asyncio
import sys
from decimal import Decimal

sys.path.insert(0, "/app")

from sqlalchemy import text

from app.db.session import SessionLocal
from app.models.user import HouseholdMember
from app.services.analytics.lookthrough import compute_disclosure_scope
from app.services.dashboard.holdings import compute_holdings
from app.services.home.allocation import bucket_class


def pct(a, b):
    return "%.1f%%" % (a / b * 100) if b else "-"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user-prefix", required=True)
    args = ap.parse_args()
    db = SessionLocal()
    try:
        db.execute(text("SET TRANSACTION READ ONLY"))
        users = [r[0] for r in db.execute(text("select distinct user_id from household_members")).all()]
        uid = next((u for u in users if str(u).startswith(args.user_prefix)), None)
        if uid is None:
            print("no user with that prefix")
            return 1
        members = db.query(HouseholdMember).filter(HouseholdMember.user_id == uid).order_by(HouseholdMember.created_at, HouseholdMember.id).all()
        scopes = [("Family", [m.id for m in members])] + [("M%d" % (i + 1), [m.id]) for i, m in enumerate(members)]
        for label, ids in scopes:
            holdings = asyncio.run(compute_holdings(db, ids, allow_stale_today=True, stored_only=True))  # stored prices: saves nothing
            scope = asyncio.run(compute_disclosure_scope(db, ids, holdings=holdings))  # passing holdings avoids a second live load
            print("== %s: value=%s covered=%s (%s of value have a holdings disclosure)" % (label, scope.total, scope.covered, pct(scope.covered, scope.total)))
            by_cat = {}
            for sid, value in sorted(scope.values.items(), key=lambda kv: -kv[1]):
                s = scope.schemes.get(sid)
                batch = scope.selected.get(sid)
                key = bucket_class(s.sebi_category or "", s.name)
                by_cat[key] = by_cat.get(key, Decimal(0)) + value
                print("   %6s  %-9s %-40s | %s | disclosure: %s" % (pct(value, scope.total), key, (s.name or "")[:40], (s.sebi_category or "?")[:30],
                      batch.as_of_date if batch else "NONE"))
            print("   by SEBI category: " + ", ".join("%s %s" % (k, pct(v, scope.total)) for k, v in sorted(by_cat.items(), key=lambda kv: -kv[1])))
            print("   not published yet: %d, not available from AMC: %d, no price: %d" % (
                len(scope.coverage.not_published_yet), len(scope.coverage.not_available_from_amc), len(scope.coverage.missing_value_schemes)))
        print("== stored asset_allocation sections (what Home reads)")
        rows = db.execute(text("select scope_key, computed_at, payload->'asset_allocation'->>'total_portfolio_value', "
                               "payload->'asset_allocation'->>'covered_value' from analytics_sections "
                               "where section = 'asset_allocation' and user_id = :u order by computed_at desc limit 12"), {"u": uid}).all()
        for r in rows:
            print("   ", [str(x)[:40] for x in r])
    except Exception as exc:  # never stop silently
        import traceback
        traceback.print_exc()
        print("ERROR:", type(exc).__name__, str(exc)[:200])
        return 1
    finally:
        db.rollback()
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
