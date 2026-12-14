R="/mnt/c/Users/Dell/Desktop/MVP v1/wt/docs/Docs/orchestration"
O=/tmp/claude-1000/fid; rm -rf /tmp/claude-1000/fid/out; mkdir -p $O/out
wsl.exe -d Ubuntu -- env UNIFOLIO_WT_ROOT=/mnt/c/Users/Dell/lanes bash "$R/wave-fe-check.sh" fe-fid lint src < /dev/null > $O/mirror.log 2>&1
cd ~/cr6-fe-fe-fid || exit 1
(npx --no-install vite --config fidelity/vite.fidelity.config.ts < /dev/null > $O/vite.log 2>&1 &)
~/cr-venv/bin/python - <<'PY'
import time,json,urllib.request
from playwright.sync_api import sync_playwright
for _ in range(120):
    try: urllib.request.urlopen("http://localhost:5199/"); break
    except Exception: time.sleep(1)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); pg.goto("http://localhost:5199/?list=1"); pg.wait_for_timeout(15000)
    open("/tmp/claude-1000/fid/list.txt","w").write(pg.inner_text("body")); b.close()
PY
~/cr-venv/bin/python -c 'import json;print("\n".join(json.loads(open("/tmp/claude-1000/fid/list.txt").read())))' > $O/ids.txt
for id in $(cat $O/ids.txt); do timeout 120 ~/cr-venv/bin/python fidelity/capture.py http://localhost:5199 $O/out --case $id --themes light --sizes 1440x810 < /dev/null >> $O/cap.log 2>&1 || echo "$id" >> $O/failed.txt; done
timeout 300 ~/cr-venv/bin/python fidelity/compare.py $O/out "$R/mf-mockups" --summary > $O/summary.txt 2>&1
pkill -f vite.fidelity.config
echo "cases $(wc -l < $O/ids.txt) failed: $(cat $O/failed.txt 2>/dev/null | tr '\n' ' ')"; head -100 $O/summary.txt
