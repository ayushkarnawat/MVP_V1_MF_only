#!/usr/bin/env bash
# READ-ONLY third diagnosis (17 Dec 2026): the network is healthy, so find which request the print page's data load gets
# refused (or never makes). Run it right AFTER the owner has started one export that failed (a single-member Tax report
# or the Analytics "Export PDF"). Changes nothing. Prints paths, status codes and counts only: no query strings, no tokens,
# no addresses. Usage:  bash scripts/qa-fixes-print-diagnosis3.sh 10    (the number is minutes to look back, default 10)
#   cd /opt/unifolio-redesign/deploy/leapswitch && bash scripts/qa-fixes-print-diagnosis3.sh 10 2>&1 | tee /tmp/qa-fixes-print-diagnosis3.txt
set -u
cd "$(dirname "$0")/.." || exit 1
M="${1:-10}"
h() { printf '\n=== %s ===\n' "$1"; }
DC='sudo docker compose'
LOG=$($DC logs --since "${M}m" backend 2>&1)

h "0. is the backend's access log visible here? (a count, and 4 sample lines with the query part removed)"
echo "$LOG" | grep -c -E 'HTTP/[0-9.]+" [0-9]{3}' | sed 's/^/  access-log lines in the window: /'
echo "$LOG" | grep -E 'HTTP/[0-9.]+" [0-9]{3}' | sed -E 's/\?[^ "]*//' | tail -4 | cut -c1-200

h "1. every request the backend answered in the last ${M} minutes: path and status, counted (ids replaced by {id}, query removed)"
echo "$LOG" | grep -E '"(GET|POST|PUT|DELETE) [^"]+ HTTP/[0-9.]+" [0-9]{3}' | sed -E 's/.*"(GET|POST|PUT|DELETE) ([^" ?]+)[^"]* HTTP\/[0-9.]+" ([0-9]{3}).*/\3 \1 \2/' | sed -E 's#[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}#{id}#g; s#/jobs/[0-9a-f]{32}#/jobs/{job}#g' | sort | uniq -c | sort -rn | head -40

h "2. only the refusals and errors (4xx and 5xx), same format"
echo "$LOG" | grep -E '"(GET|POST|PUT|DELETE) [^"]+ HTTP/[0-9.]+" [45][0-9]{2}' | sed -E 's/.*"(GET|POST|PUT|DELETE) ([^" ?]+)[^"]* HTTP\/[0-9.]+" ([0-9]{3}).*/\3 \1 \2/' | sed -E 's#[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}#{id}#g; s#/jobs/[0-9a-f]{32}#/jobs/{job}#g' | sort | uniq -c | sort -rn | head -20

h "3. the export's own lines and any warning or error text in that window (emails masked, long lines cut)"
echo "$LOG" | grep -i -E "export|print|pass|proof|warn|error|exception|traceback" | grep -v -E '"(GET|POST) [^"]+ HTTP' | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/***@***/g' | tail -30 | cut -c1-260

h "4. has any export reached the data requests at all? Count of document / tax-gains / analytics / holdings requests"
echo "$LOG" | grep -c -E '/reports/jobs/[0-9a-f]{32}/document' | sed 's/^/  document requests: /'
echo "$LOG" | grep -c -E '/tax-gains' | sed 's/^/  tax-gains requests: /'
echo "$LOG" | grep -c -E '/analytics/' | sed 's/^/  analytics requests: /'
echo "$LOG" | grep -c -E '/holdings' | sed 's/^/  holdings requests: /'
echo; echo "DONE. Nothing was changed."
