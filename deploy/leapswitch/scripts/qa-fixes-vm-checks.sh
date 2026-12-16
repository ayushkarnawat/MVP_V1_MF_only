#!/usr/bin/env bash
# READ-ONLY staging checks for the QA-fixes round (2026-12-16). Changes nothing:
# every SQL runs in a READ ONLY transaction and the only other commands are reads
# (docker compose logs, crontab -l). Output goes to stdout; run it as:
#   cd /opt/unifolio-redesign/deploy/leapswitch && bash scripts/qa-fixes-vm-checks.sh 2>&1 | tee /tmp/qa-fixes-vm-checks.txt
# It never prints .env values or DATABASE_URL. Emails in log lines are masked.
set -u
cd "$(dirname "$0")/.." || exit 1
PSQL='sudo docker compose exec -T postgres sh -c '\''psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=0 -P pager=off'\'''
q() { # run one read-only SQL string
  printf 'BEGIN READ ONLY;\n%s\nROLLBACK;\n' "$1" | sudo docker compose exec -T postgres sh -c 'psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=0 -P pager=off' 2>&1
}
h() { printf '\n=== %s ===\n' "$1"; }

h "0. build and migration"
git rev-parse --short HEAD; git describe --tags --always 2>/dev/null
sudo docker compose run --rm -T backend alembic current </dev/null 2>&1 | tail -1

h "1a. report/export tables that exist"
q "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND (table_name ILIKE '%export%' OR table_name ILIKE '%report%') ORDER BY 1;"
h "1b. columns of those tables"
q "SELECT table_name, string_agg(column_name, ', ' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='public' AND (table_name ILIKE '%export%' OR table_name ILIKE '%report%') GROUP BY 1;"
h "1c. latest 8 rows of every report/export table, with any email-like value masked"
for t in $(q "SELECT table_name FROM information_schema.tables WHERE table_schema='public' AND (table_name ILIKE '%export%' OR table_name ILIKE '%report%');" | grep -E '^ [a-z_]+$' ); do
  echo "-- $t"; q "SELECT regexp_replace(row_to_json(x)::text, '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+', '***@***', 'g') FROM (SELECT * FROM $t ORDER BY 1 DESC LIMIT 8) x;" | grep -v -E '^(BEGIN|ROLLBACK|\(|-+$)' | cut -c1-700
done
h "1d. back-end log lines about reports and exports, last 48h (emails masked)"
sudo docker compose logs --since 48h backend 2>&1 | grep -i -E 'report|export|chrom|playwright|print' | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/***@***/g' | tail -60 | cut -c1-400

h "2. gold rates: 24K, 1 Nov to 14 Dec 2026, plus first and last date and row counts per purity"
q "SELECT purity_code, method, min(rate_date) AS first_date, max(rate_date) AS last_date, count(*) AS days FROM metal_rates WHERE metal ILIKE 'gold' GROUP BY 1,2 ORDER BY 1,2;"
q "SELECT rate_date, purity_code, method, price_per_g, inputs_count, spread_pct FROM metal_rates WHERE metal ILIKE 'gold' AND purity_code ILIKE '24%' AND rate_date BETWEEN '2026-11-01' AND '2026-12-14' ORDER BY rate_date, method;"

h "3. P/E rows"
q "SELECT s.name, p.month, p.pe FROM fund_pe_monthly p JOIN schemes s ON s.id=p.scheme_id WHERE (s.name ILIKE '%Nippon India Small Cap%' OR s.name ILIKE '%Mirae Asset Large%Midcap%' OR s.name ILIKE '%Mirae Asset Large & Midcap%') AND s.name ILIKE '%direct%' ORDER BY s.name, p.month DESC LIMIT 20;"
q "SELECT row_to_json(x) FROM (SELECT * FROM index_pe_monthly ORDER BY 1 DESC LIMIT 6) x;"
q "SELECT count(*) AS fund_pe_rows, max(month) AS fund_pe_latest FROM fund_pe_monthly;"

h "4. SBI Liquid holdings file"
q "SELECT s.name, count(h.*) AS holding_rows FROM schemes s LEFT JOIN scheme_holdings h ON h.scheme_id=s.id WHERE s.name ILIKE '%SBI Liquid%' AND s.name ILIKE '%direct%' GROUP BY 1 ORDER BY 1;"
q "SELECT row_to_json(x) FROM (SELECT h.* FROM scheme_holdings h JOIN schemes s ON s.id=h.scheme_id WHERE s.name ILIKE '%SBI Liquid%' AND s.name ILIKE '%direct%' LIMIT 2) x;"

h "5. real estate: assets, valuations, liabilities (counts and column names; no personal values)"
q "SELECT table_name, string_agg(column_name, ', ' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='public' AND table_name IN ('assets','asset_valuations','asset_liabilities','property_details') GROUP BY 1;"
q "SELECT count(*) AS assets_total FROM assets;"

h "6. news items: rows and how many carry a source link"
q "SELECT row_to_json(x) FROM (SELECT * FROM fund_news_items LIMIT 1) x;"
q "SELECT count(*) AS rows FROM fund_news_items;"

h "8. expense ratios and scorer data"
q "SELECT count(*) AS scheme_ter_rows FROM scheme_ter;"
q "SELECT row_to_json(x) FROM (SELECT * FROM scheme_ter ORDER BY 1 DESC LIMIT 1) x;"
q "SELECT as_of, status, count(*) FROM fund_score_v2 GROUP BY 1,2 ORDER BY 1 DESC, 2;"

h "9. when does the monthly scorer job run? (cron lines that mention score)"
sudo crontab -l 2>/dev/null | grep -i -E 'score' || echo "(no cron line mentions score)"
grep -i -E 'score' crontab.leapswitch || echo "(no score line in crontab.leapswitch)"
q "SELECT job_name, last_success_at FROM job_runs WHERE job_name ILIKE '%score%' ORDER BY 1;"

h "done (read-only; nothing was changed)"
