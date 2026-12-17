#!/usr/bin/env bash
# READ-ONLY follow-up (17 Dec 2026): the first diagnosis showed the backend container timing out when it calls its own
# public API address, and exports waiting the full 60 seconds for data. This script times that path several ways to
# find where the delay is. Changes nothing. Run:
#   cd /opt/unifolio-redesign/deploy/leapswitch && bash scripts/qa-fixes-print-diagnosis2.sh 2>&1 | tee /tmp/qa-fixes-print-diagnosis2.txt
set -u
cd "$(dirname "$0")/.." || exit 1
h() { printf '\n=== %s ===\n' "$1"; }
DC='sudo docker compose'
PYT='import sys,time,urllib.request
u=sys.argv[1]
for i in range(6):
    t=time.time()
    try:
        r=urllib.request.urlopen(u,timeout=15); s=r.status
    except Exception as e:
        s=type(e).__name__
    print(f"  try {i+1}: {s} in {time.time()-t:.2f}s")'

h "1. public API address /health, from INSIDE the backend container, 6 tries (what the print browser has to use)"
$DC exec -T backend python -c "$PYT" https://ls-staging-api.unifolio.in/health 2>&1
h "2. same, public FRONT END address, 6 tries"
$DC exec -T backend python -c "$PYT" https://ls-redesign.unifolio.in/print/document 2>&1
h "3. the backend talking to itself directly (no proxy), 6 tries"
$DC exec -T backend python -c "$PYT" http://localhost:8000/health 2>&1
h "4. which address does the public API name resolve to inside the container, and can it connect to port 443?"
$DC exec -T backend python -c '
import socket,time
for host in ("ls-staging-api.unifolio.in","ls-redesign.unifolio.in"):
    try:
        ip=socket.gethostbyname(host); t=time.time(); s=socket.create_connection((ip,443),timeout=8); s.close(); print(f"  {host} -> {ip}: connect ok in {time.time()-t:.2f}s")
    except Exception as e:
        print(f"  {host}: {type(e).__name__} {e}")' 2>&1
h "5. the web server (caddy) talking to the backend, 6 tries"
$DC exec -T caddy sh -c 'for i in 1 2 3 4 5 6; do s=$(date +%s.%N); c=$(wget -q -O /dev/null -T 15 --server-response http://backend:8000/health 2>&1 | head -1); e=$(date +%s.%N); echo "  try $i: ${c:-no answer} ($(echo "$e - $s" | bc 2>/dev/null || echo ?)s)"; done' 2>&1
h "6. web server log lines for /health and /reports in the last 6 hours (status and duration only, no addresses)"
$DC logs --since 6h caddy 2>&1 | grep -E '"uri":"/(health|reports)' | sed -E 's/"remote_ip":"[^"]*"//; s/"client_ip":"[^"]*"//' | grep -o -E '"(uri|status|duration)":[^,}]*' | paste - - - 2>/dev/null | tail -25
h "7. how busy is the backend: processes and memory"
$DC exec -T backend sh -c 'ps -eo pid,etime,pcpu,pmem,args | grep -E "uvicorn|chrom" | grep -v grep | cut -c1-150' 2>&1
sudo docker stats --no-stream --format '  {{.Name}}: cpu {{.CPUPerc}} mem {{.MemUsage}}' 2>&1 | head -8
echo; echo "DONE. Nothing was changed."
