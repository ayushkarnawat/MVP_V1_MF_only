#!/usr/bin/env bash
# READ-ONLY diagnosis of why every PDF export fails on staging (error_code print_error, stage "building").
# Changes nothing: it only reads logs and env names, makes GET requests, and opens a throw-away headless browser
# inside the running backend container. Never prints secret values. Run:
#   cd /opt/unifolio-redesign/deploy/leapswitch && bash scripts/qa-fixes-print-diagnosis.sh 2>&1 | tee /tmp/qa-fixes-print-diagnosis.txt
set -u
cd "$(dirname "$0")/.." || exit 1
h() { printf '\n=== %s ===\n' "$1"; }
DC='sudo docker compose'

h "1. the two origins the export uses (values are web addresses, not secrets) and the secret's length"
$DC exec -T backend sh -c 'echo "FRONTEND_BASE_URL=$FRONTEND_BASE_URL"; echo "EXPORT_API_ORIGIN=$EXPORT_API_ORIGIN"; echo "EXPORT_PASS_SECRET length=${#EXPORT_PASS_SECRET}"' 2>&1

h "2. the export's own log lines, last 3 days (the 'blocked_requests' number is the key clue)"
$DC logs --since 72h backend 2>&1 | grep -E "export finished|export timing|export " | sed -E 's/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/***@***/g' | tail -25 | cut -c1-300

h "3. any error or traceback near an export, last 3 days"
$DC logs --since 72h backend 2>&1 | grep -i -E "playwright|chromium|browserType|target closed|net::|print_error|Traceback" | tail -20 | cut -c1-300

h "4. memory space for the browser (/dev/shm) inside the backend container. Docker's default is 64MB"
$DC exec -T backend df -h /dev/shm 2>&1

h "5. can the backend container reach the two origins itself?"
$DC exec -T backend sh -c 'for u in "$FRONTEND_BASE_URL/print/document" "$EXPORT_API_ORIGIN/health"; do printf "%s -> " "$u"; python - "$u" <<PY
import sys, urllib.request
try:
    r = urllib.request.urlopen(sys.argv[1], timeout=10); print(r.status)
except Exception as e:
    print("FAIL", type(e).__name__, str(e)[:120])
PY
done' 2>&1

h "6. does the API allow the front end's origin (CORS)? Expect an access-control-allow-origin line"
$DC exec -T backend sh -c 'python - <<PY
import os, urllib.request
req = urllib.request.Request(os.environ["EXPORT_API_ORIGIN"].rstrip("/") + "/health", headers={"Origin": os.environ["FRONTEND_BASE_URL"].rstrip("/")})
try:
    r = urllib.request.urlopen(req, timeout=10); print(r.status, {k: v for k, v in r.headers.items() if k.lower().startswith("access-control")})
except Exception as e:
    print("FAIL", type(e).__name__, str(e)[:120])
PY' 2>&1

h "7. which API address is baked into the deployed front end? (must equal EXPORT_API_ORIGIN above)"
$DC exec -T caddy sh -c 'for d in /srv/frontend-redesign /srv/frontend; do [ -d "$d" ] && { echo "-- $d"; grep -rhoE "https://[A-Za-z0-9.-]+unifolio\.in[A-Za-z0-9/_.-]*" "$d/assets" 2>/dev/null | sort | uniq -c | sort -rn | head -8; }; done' 2>&1

h "8. throw-away headless browser inside the backend container: open the print page and report what it does"
$DC exec -T backend python - <<'PY' 2>&1
import asyncio, os
from playwright.async_api import async_playwright
async def main():
    url = os.environ["FRONTEND_BASE_URL"].rstrip("/") + "/print/document"
    async with async_playwright() as p:
        try:
            b = await p.chromium.launch()
        except Exception as e:
            print("LAUNCH FAILED:", type(e).__name__, str(e)[:300]); return
        print("chromium launched OK, version", b.version)
        pg = await b.new_page()
        failed, console = [], []
        pg.on("requestfailed", lambda r: failed.append((r.url[:110], r.failure)))
        pg.on("console", lambda m: console.append((m.type, m.text[:160])) if m.type == "error" else None)
        try:
            await pg.goto(url, timeout=30000)
            await pg.wait_for_timeout(4000)
            print("page title:", await pg.title())
            print("print-error flag:", await pg.evaluate("document.documentElement.dataset.printError"))
        except Exception as e:
            print("GOTO FAILED:", type(e).__name__, str(e)[:300])
        print("failed requests:", failed[:8])
        print("console errors:", console[:8])
        await b.close()
asyncio.run(main())
PY
echo; echo "DONE. Nothing was changed."
