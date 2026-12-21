#!/bin/sh
# Read-only. Shows why the page PDF export (Analytics "Export PDF") failed: the server's own
# "export diag" line names the report sections that never finished. Changes nothing.
# Run on the staging VM from the repo folder that holds docker-compose.yml:
#   sudo sh ./deploy/leapswitch/scripts/export-pending-check.sh
# (adjust the path if the script sits elsewhere; it only needs `docker compose` to work in the current folder)
echo "== deployed commit =="; git rev-parse --short HEAD 2>/dev/null; git describe --tags --always 2>/dev/null
echo "== export lines, last 72h (emails masked) =="
docker compose logs --since 72h backend </dev/null 2>&1 \
  | grep -E "export (finished|timing|diag)" \
  | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/***@***/g' | cut -c1-500 | tail -30
echo "== pending sections only =="
docker compose logs --since 72h backend </dev/null 2>&1 | grep -o "pending [a-z0-9_,-]*" | sort | uniq -c
