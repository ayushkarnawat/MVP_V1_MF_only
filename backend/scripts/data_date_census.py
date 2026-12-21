"""READ-ONLY census of how old each data source is on staging (counts and dates only; no names, no money).

Why: stakeholders see some figures as of August and others as of September 2026. Different sources legitimately
have different cadences (prices daily, holdings monthly, expense ratios monthly/quarterly, market-cap list half-yearly),
but each must be recent for its cadence. This prints, per source, the newest date and how many HELD funds sit on each month.

Run INSIDE the backend container on the staging VM (copy the file in first):
    cd /opt/unifolio-redesign/deploy/leapswitch
    sudo docker compose cp ../../backend/scripts/data_date_census.py backend:/tmp/data_date_census.py
    sudo docker compose exec -T backend sh /app/docker-entrypoint.sh python -I /tmp/data_date_census.py 2>&1 | tee /tmp/data_date_census.txt
(Use the entrypoint so the database address is set; without it the script reads an empty local database.)
"""
import sys
sys.path.insert(0, "/app")
from sqlalchemy import text
from app.db.session import SessionLocal

HELD = "(SELECT DISTINCT scheme_id FROM folios)"

QUERIES = [
    ("Today (server date)", "SELECT current_date::text"),
    ("Held funds (distinct)", f"SELECT count(*)::text FROM {HELD} h"),
    ("NAV: held funds by days since newest price",
     f"""SELECT CASE WHEN lag IS NULL THEN 'no price' WHEN lag<=3 THEN '0-3 days' WHEN lag<=7 THEN '4-7 days'
                 WHEN lag<=30 THEN '8-30 days' ELSE 'over 30 days' END b, count(*) FROM
         (SELECT h.scheme_id, current_date - max(n.date) lag FROM {HELD} h LEFT JOIN nav_history n ON n.scheme_id=h.scheme_id GROUP BY h.scheme_id) t
         GROUP BY b ORDER BY b"""),
    ("Holdings disclosure: held funds by month of newest disclosure",
     f"""SELECT coalesce(to_char(m,'YYYY-MM'),'none') mo, count(*) FROM
         (SELECT h.scheme_id, max(b.as_of_date) m FROM {HELD} h LEFT JOIN disclosure_batches b ON b.scheme_id=h.scheme_id GROUP BY h.scheme_id) t
         GROUP BY mo ORDER BY mo"""),
    ("Disclosure batch status counts (all funds)", "SELECT status::text, count(*) FROM disclosure_batches GROUP BY 1 ORDER BY 1"),
    ("Expense ratio: held funds by month of newest TER",
     f"""SELECT coalesce(to_char(m,'YYYY-MM'),'none') mo, count(*) FROM
         (SELECT h.scheme_id, max(t.reference_period) m FROM {HELD} h LEFT JOIN scheme_ter t ON t.scheme_id=h.scheme_id AND t.ter_value IS NOT NULL GROUP BY h.scheme_id) x
         GROUP BY mo ORDER BY mo"""),
    ("Fund size (AAUM): held funds by month of newest figure",
     f"""SELECT coalesce(to_char(m,'YYYY-MM'),'none') mo, count(*) FROM
         (SELECT h.scheme_id, max(a.reference_period) m FROM {HELD} h LEFT JOIN scheme_aaum a ON a.scheme_id=h.scheme_id GROUP BY h.scheme_id) x
         GROUP BY mo ORDER BY mo"""),
    ("Fund score v2: rows by as_of month (all funds)", "SELECT to_char(as_of,'YYYY-MM'), count(*) FROM fund_score_v2 GROUP BY 1 ORDER BY 1"),
    ("Benchmark index history: indices by days since newest level",
     """SELECT CASE WHEN lag<=3 THEN '0-3 days' WHEN lag<=7 THEN '4-7 days' WHEN lag<=30 THEN '8-30 days' ELSE 'over 30 days' END b, count(*) FROM
        (SELECT index_name, current_date - max(date) lag FROM benchmark_index_history GROUP BY index_name) t GROUP BY b ORDER BY b"""),
    ("Stock master (P/E, P/B): stocks by month of as_of_date", "SELECT to_char(as_of_date,'YYYY-MM'), count(*) FROM stock_master GROUP BY 1 ORDER BY 1"),
    ("Stock valuation monthly: newest month", "SELECT max(month)::text FROM stock_valuation_monthly"),
    ("Market-cap list: newest effective date / source period", "SELECT max(effective_date)::text || ' / ' || max(source_period)::text FROM market_cap_classifications"),
    ("Metal rates: newest rate date", "SELECT metal, max(rate_date)::text FROM metal_rates GROUP BY metal ORDER BY metal"),
]


def main() -> None:
    with SessionLocal() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        for title, sql in QUERIES:
            print("== " + title)
            try:
                for row in db.execute(text(sql)).all():
                    print("   " + "  ".join(str(c) for c in row))
            except Exception as exc:  # a missing table should not hide the rest
                db.rollback()
                db.execute(text("SET TRANSACTION READ ONLY"))
                print("   ERROR %s: %s" % (type(exc).__name__, str(exc).splitlines()[0][:150]))
        db.rollback()


if __name__ == "__main__":
    main()
