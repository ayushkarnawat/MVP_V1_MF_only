#!/usr/bin/env python3
"""Fill a THROW-AWAY, freshly migrated Postgres database with staging-sized invented reference data.

Used to reproduce and measure the nightly Explore metrics job (scripts/jobs/explore_metrics.py)
at staging scale: ~14,500 schemes, ~21-22 million NAV rows over 20 years (2006 onwards, so the
default partition is used too), ~6,000 live funds with long-tailed histories, plus the other
reference tables the job reads (TER, AAUM, managers, disclosures and holdings, valuations,
benchmark TRI, the T-bill series, published scores). Every fund and number is invented.

Refuses to run against anything but localhost / 127.0.0.1, and only with --throwaway.

    DATABASE_URL=postgresql+psycopg2://postgres:pg@localhost:55461/perf \
        python3 scripts/perf/seed_explore_synthetic.py --throwaway --today 2026-12-15
"""
import argparse
import os
import random
import sys
import uuid
from datetime import date, timedelta
from urllib.parse import urlparse

import psycopg2
from psycopg2.extras import execute_values

CATEGORIES = [  # (raw SEBI spelling, relative weight, is_equity)
    ("Equity Scheme - Large Cap Fund", 3, True), ("Equity Scheme - Large & Mid Cap Fund", 3, True),
    ("Equity Scheme - Mid Cap Fund", 3, True), ("Equity Scheme - Small Cap Fund", 3, True),
    ("Equity Scheme - Multi Cap Fund", 2, True), ("Equity Scheme - Flexi Cap Fund", 4, True),
    ("Equity Scheme - Focused Fund", 2, True), ("Equity Scheme - ELSS", 4, True),
    ("Equity Scheme - Value Fund", 2, True), ("Equity Scheme - Contra Fund", 1, True),
    ("Equity Scheme - Dividend Yield Fund", 1, True), ("Equity Scheme - Sectoral/ Thematic", 14, True),
    ("Debt Scheme - Liquid Fund", 4, False), ("Debt Scheme - Overnight Fund", 3, False),
    ("Debt Scheme - Ultra Short Duration Fund", 3, False), ("Debt Scheme - Low Duration Fund", 3, False),
    ("Debt Scheme - Money Market Fund", 3, False), ("Debt Scheme - Short Duration Fund", 3, False),
    ("Debt Scheme - Medium Duration Fund", 2, False), ("Debt Scheme - Corporate Bond Fund", 3, False),
    ("Debt Scheme - Banking and PSU Fund", 3, False), ("Debt Scheme - Gilt Fund", 3, False),
    ("Debt Scheme - Dynamic Bond", 3, False), ("Debt Scheme - Credit Risk Fund", 2, False),
    ("Hybrid Scheme - Aggressive Hybrid Fund", 3, True), ("Hybrid Scheme - Balanced Advantage", 3, True),
    ("Hybrid Scheme - Arbitrage Fund", 3, False), ("Hybrid Scheme - Conservative Hybrid Fund", 3, False),
    ("Hybrid Scheme - Equity Savings", 2, True), ("Hybrid Scheme - Multi Asset Allocation", 2, True),
    ("Other Scheme - Index Funds", 12, True), ("Other Scheme - Other  ETFs", 6, True),
    ("Other Scheme - FoF Domestic", 3, False), ("Other Scheme - FoF Overseas", 3, True),
    ("Income", 4, False), ("Close Ended Schemes(Income)", 3, False),
]
INDICES = ["nifty_50", "nifty_100", "nifty_500", "nifty_midcap_150", "nifty_smallcap_250",
           "nifty_largemidcap_250", "nifty_next_50", "nifty_200", "nifty500_multicap_50_25_25"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--throwaway", action="store_true", required=True)
    parser.add_argument("--today", type=date.fromisoformat, default=date(2026, 12, 15))
    parser.add_argument("--schemes", type=int, default=14_500)
    parser.add_argument("--seed", type=int, default=20261215)
    parser.add_argument("--legacy-funds", type=int, default=3000)
    args = parser.parse_args()
    url = os.environ["DATABASE_URL"].replace("postgresql+psycopg2://", "postgresql://")
    if urlparse(url).hostname not in {"localhost", "127.0.0.1"}:
        print("refusing: DATABASE_URL is not a local throw-away database", file=sys.stderr)
        return 2
    rng = random.Random(args.seed)
    today = args.today
    conn = psycopg2.connect(url)
    cur = conn.cursor()
    cur.execute("SELECT count(*) FROM schemes")
    existing = cur.fetchone()[0]

    weights = [w for _, w, _ in CATEGORIES]
    schemes, spans = [], []
    families = args.schemes // 4
    for family in range(families):
        category, _, equity = rng.choices(CATEGORIES, weights)[0]
        roll = rng.random()
        if roll < 0.415:  # live: long-tailed history, newest price 1-3 days old
            kind, end = "live", today - timedelta(days=rng.choice([1, 1, 1, 1, 2, 3]))
            years = rng.choices([rng.uniform(0.05, 3), rng.uniform(3, 10), rng.uniform(10, 20)], [3, 4, 3])[0]
        elif roll < 0.62:  # still active in the master but no recent price (matured, merged, stalled)
            kind, end = "stale", today - timedelta(days=rng.randint(10, 8 * 365))
            years = rng.uniform(0.1, 10)
        else:
            kind, end = "inactive", today - timedelta(days=rng.randint(400, 15 * 365))
            years = rng.uniform(0.2, 12)
        start = max(date(2006, 4, 1), end - timedelta(days=int(years * 365)))
        amc = f"Invented AMC {family % 45:02}"
        base = f"Invented {category.split(' - ')[-1]} {family:05}"
        for plan in ("direct", "regular"):
            for option in ("growth", "idcw_payout"):
                sid = uuid.UUID(int=rng.getrandbits(128), version=4)
                suffix = " Index" if "Index" in category and family % 3 else ""
                name = f"{base}{suffix} - {plan.title()} Plan - {'Growth' if option == 'growth' else 'IDCW'}"
                schemes.append((str(sid), str(100000 + len(schemes)), f"INF{len(schemes):09d}", name, amc,
                                category, plan, kind != "inactive", option, f"fam{family:05}{plan}",
                                name.lower(), base))
                # Regular plans of some funds start later; idcw shares the growth span.
                spans.append((str(sid), start if plan == "direct" or family % 5 else start + timedelta(days=200),
                              end, equity, kind))
    if existing:
        # Same seed, same invented schemes: resume after the (slow) price load if it already ran.
        cur.execute("SELECT count(*) FROM schemes WHERE id = ANY(%s::uuid[])", ([s[0] for s in schemes],))
        if cur.fetchone()[0] != len(schemes):
            print("refusing: schemes holds other data", file=sys.stderr)
            return 2
        print("resuming after the price load", flush=True)
    else:
        load_schemes_and_prices(conn, cur, schemes, spans)
    cur.execute("SELECT count(*) FROM scheme_ter")
    if not cur.fetchone()[0]:
        reference_tables(conn, cur, rng, spans, today)
    legacy_income_pool(conn, cur, random.Random(args.seed + 1), today, args.legacy_funds)
    return 0


def legacy_income_pool(conn, cur, rng, today, count):
    """One very large pool like staging's legacy "Income" category with no plan type (thousands of
    old series, mostly ended years ago, each on its own last date, some weekly-priced): the shape
    whose single statement exhausted /dev/shm on staging on 15 Dec 2026. Added once; idempotent."""
    cur.execute("SELECT count(*) FROM schemes WHERE sebi_category = 'Income' AND plan_type IS NULL")
    if cur.fetchone()[0]:
        print("legacy Income pool already present", flush=True)
        return
    schemes, spans = [], []
    for i in range(count):
        sid = str(uuid.UUID(int=rng.getrandbits(128), version=4))
        live = rng.random() < 0.25
        end = today - timedelta(days=rng.choice([1, 1, 2])) if live else \
            date(2008, 1, 1) + timedelta(days=rng.randint(0, (today - date(2008, 1, 1)).days - 10))
        start = max(date(2006, 4, 1), end - timedelta(days=int(365 * rng.uniform(0.3, 10))))
        option = rng.choice(["growth", "growth", "idcw_payout", "idcw_reinvest", "bonus"])
        name = f"Invented Legacy Income Plan {i:05} - {option.replace('_', ' ').title()}"
        schemes.append((sid, f"L{i:06}", f"INFL{i:08d}", name, f"Invented AMC {i % 45:02}", "Income", True,
                        option, f"legacy{i:05}", name.lower(), name))
        spans.append((sid, start, end, rng.random() < 0.3))
    execute_values(cur, """INSERT INTO schemes (id, amfi_code, isin, name, amc_name, sebi_category, is_active,
        option_kind, family_key, search_key, base_name, source) VALUES %s""", schemes,
                   template="(%s::uuid,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'amfi')", page_size=2000)
    cur.execute("CREATE TEMP TABLE legacy_span (scheme_id uuid, start date, finish date, weekly bool)")
    execute_values(cur, "INSERT INTO legacy_span VALUES %s", spans, page_size=5000)
    cur.execute("""
        INSERT INTO nav_history (scheme_id, date, nav)
        SELECT s.scheme_id, d::date, round((10 * exp(0.0002 * (d::date - s.start)
                     + 0.01 * sin((d::date - s.start) / 17.0)))::numeric, 4)
        FROM legacy_span s, generate_series(s.start, s.finish, interval '1 day') d
        WHERE extract(isodow FROM d) < 6 AND (NOT s.weekly OR extract(isodow FROM d) = 3 OR d::date = s.finish)
    """)
    print("legacy Income funds", count, "nav rows", cur.rowcount, flush=True)
    conn.commit()
    conn.autocommit = True
    cur.execute("VACUUM ANALYZE schemes")
    cur.execute("ANALYZE nav_history")
    conn.autocommit = False


def load_schemes_and_prices(conn, cur, schemes, spans):
    execute_values(cur, """INSERT INTO schemes (id, amfi_code, isin, name, amc_name, sebi_category, plan_type,
        is_active, option_kind, family_key, search_key, base_name, source)
        VALUES %s""", schemes, template="(%s::uuid,%s,%s,%s,%s,%s,%s::schemeplantype,%s,%s,%s,%s,%s,'amfi')",
                   page_size=2000)
    cur.execute("CREATE TEMP TABLE span (scheme_id uuid, start date, finish date, equity bool, kind text)")
    execute_values(cur, "INSERT INTO span VALUES %s", spans, page_size=5000)
    conn.commit()
    print("schemes", len(schemes), flush=True)

    # Business-day prices; a deterministic wobble so returns, drawdowns and betas are non-trivial.
    cur.execute("SET work_mem = '256MB'")
    cur.execute("""
        INSERT INTO nav_history (scheme_id, date, nav)
        SELECT s.scheme_id, d::date,
               round((10 * exp(0.00045 * (d::date - s.start)
                     + 0.06 * sin((d::date - s.start) / 23.0 + ('x' || substr(s.scheme_id::text, 1, 6))::bit(24)::int)
                     + 0.02 * sin((d::date - s.start) / 3.1)))::numeric, 4)
        FROM span s, generate_series(s.start, s.finish, interval '1 day') d
        WHERE extract(isodow FROM d) < 6
    """)
    print("nav rows", cur.rowcount, flush=True)
    conn.commit()


def reference_tables(conn, cur, rng, spans, today):

    active = [s for s in spans if s[4] != "inactive"]
    ter, aaum, managers, valuations, scores = [], [], [], [], []
    for sid, start, end, equity, kind in active:
        for m in range(12):
            period = date(today.year, today.month, 1) - timedelta(days=30 * m)
            period = period.replace(day=1)
            if period >= start.replace(day=1):
                ter.append((sid, period, round(rng.uniform(0.1, 2.4), 2)))
        for q in range(4):
            period = date(2026, 9, 30) - timedelta(days=91 * q)
            aaum.append((sid, period, round(rng.uniform(5e6, 5e10), 2)))
        for p in range(3):
            period = (date(today.year, today.month, 1) - timedelta(days=31 * (p + 1))).replace(day=1)
            for seq in range(2):
                managers.append((str(uuid.uuid4()), sid, f"Manager {sid[:3]}{seq}", seq,
                                 date(2015 + seq, 4, 1), period, "EXACT"))
        if equity:
            for m in range(6):
                period = (date(today.year, today.month, 1) - timedelta(days=31 * (m + 1))).replace(day=1)
                for metric in ("pe", "pb"):
                    valuations.append((str(uuid.uuid4()), sid, period, metric, round(rng.uniform(5, 60), 4),
                                       "trailing", "factsheet", "invented.pdf", 1, today))
    execute_values(cur, "INSERT INTO scheme_ter (scheme_id, reference_period, ter_value) VALUES %s "
                        "ON CONFLICT DO NOTHING", ter, page_size=5000)
    execute_values(cur, "INSERT INTO scheme_aaum (scheme_id, reference_period, aaum_value) VALUES %s "
                        "ON CONFLICT DO NOTHING", aaum, page_size=5000)
    execute_values(cur, """INSERT INTO scheme_fund_managers (id, scheme_id, manager_name, sequence_order,
        managing_since, reference_period, match_method) VALUES %s ON CONFLICT DO NOTHING""", managers, page_size=5000)
    execute_values(cur, """INSERT INTO scheme_reported_valuation (id, scheme_id, reference_period, metric, value,
        basis, method, source_file, page, parsed_at) VALUES %s ON CONFLICT DO NOTHING""", valuations, page_size=5000)
    print("ter", len(ter), "aaum", len(aaum), "managers", len(managers), "valuations", len(valuations), flush=True)

    stocks = [(f"INE{i:09d}", f"Invented Stock {i}") for i in range(2000)]
    execute_values(cur, """INSERT INTO stock_master (isin, name, sector, pe_ratio, pb_ratio, as_of_date, source)
        VALUES %s""", [(isin, name, "Invented", rng.uniform(5, 80), rng.uniform(0.5, 12), today, "invented")
                       for isin, name in stocks])
    caps = [(str(uuid.uuid4()), isin, i + 1, "LARGE" if i < 100 else "MID" if i < 250 else "SMALL", eff, eff)
            for i, (isin, _) in enumerate(stocks) for eff in (date(2026, 1, 1), date(2026, 7, 1))]
    execute_values(cur, """INSERT INTO market_cap_classifications (id, isin, rank, bucket, effective_date, source_period)
        VALUES %s""", caps, template="(%s,%s,%s,%s::marketcapbucket,%s,%s)", page_size=5000)
    batches, holdings = [], []
    for sid, start, end, equity, kind in active:
        if not equity or rng.random() < 0.15:
            continue
        for m in range(3):
            as_of = (date(today.year, today.month, 1) - timedelta(days=1 + 31 * m))
            batch = str(uuid.uuid4())
            batches.append((batch, sid, as_of, "Invented AMC", "written"))
            if m == 0:
                picks = rng.sample(range(2000), 50)
                for isin_index in picks:
                    holdings.append((str(uuid.uuid4()), batch, f"Invented Stock {isin_index}", stocks[isin_index][0],
                                     "equity_domestic", round(rng.uniform(1e5, 1e9), 2), round(rng.uniform(0.2, 4), 3)))
    execute_values(cur, """INSERT INTO disclosure_batches (id, scheme_id, as_of_date, amc_name, status) VALUES %s""",
                   batches, template="(%s,%s,%s,%s,%s::disclosurebatchstatus)", page_size=5000)
    execute_values(cur, """INSERT INTO scheme_holdings (id, batch_id, instrument_name, isin, asset_type, market_value,
        pct_to_nav) VALUES %s""", holdings, template="(%s,%s,%s,%s,%s::assettype,%s,%s)", page_size=5000)
    print("batches", len(batches), "holdings", len(holdings), flush=True)

    published = [s for s in active if s[3]][: len(active) // 2]
    for sid, *_ in published:
        scores.append((sid, date(2026, 12, 1), "100", "direct", "Equity Scheme - Large Cap Fund", "FULL",
                       *(round(rng.uniform(0, 100), 6) for _ in range(9)), "Good", rng.randint(1, 50), 50,
                       "PUBLISHED", "v2"))
    # sebi_category/plan_type are read back from schemes so the job's scheme+category filter matches.
    execute_values(cur, """INSERT INTO fund_score_v2 (scheme_id, as_of, amfi_code, plan_type, sebi_category, tier,
        p_median, p_hit, p_capture, p_ir, p_sortino, s_pe, p_ter, score, median, band, rank, peer_count, status,
        methodology_version) VALUES %s""", scores, page_size=5000)
    cur.execute("""UPDATE fund_score_v2 f SET sebi_category = s.sebi_category, plan_type = s.plan_type::text
                   FROM schemes s WHERE s.id = f.scheme_id""")

    cur.execute("""
        INSERT INTO benchmark_index_history (index_name, date, return_type, value)
        SELECT k, d::date, 'tri'::benchmarkreturntype,
               round((1000 * exp(0.0005 * (d::date - date '2006-01-01') + 0.05 * sin((d::date - date '2006-01-01') / 29.0)))::numeric, 6)
        FROM unnest(%s::text[]) k, generate_series(date '2006-01-01', %s::date, interval '1 day') d
        WHERE extract(isodow FROM d) < 6
    """, (INDICES, today))
    cur.execute("""
        INSERT INTO benchmark_index_history (index_name, date, return_type, value)
        SELECT 'tbill_91d', d::date, 'price'::benchmarkreturntype, 6.5
        FROM generate_series(date '2006-01-01', %s::date, interval '7 day') d
    """, (today,))
    cur.execute("""INSERT INTO app_settings (key, value, effective_from, set_by, approved_by, reason)
                   VALUES ('explore.gap_repair_done', 'true', '2020-01-01', 'perf', 'perf', 'synthetic')""")
    conn.commit()
    conn.autocommit = True
    cur.execute("VACUUM ANALYZE")
    cur.execute("SELECT count(*), count(DISTINCT scheme_id) FROM nav_history")
    print("nav_history rows/schemes", cur.fetchone())


if __name__ == "__main__":
    sys.exit(main())
