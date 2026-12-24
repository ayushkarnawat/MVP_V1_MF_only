#!/usr/bin/env bash
# Checks the Caddyfile with a real Caddy, a stub API and three small static folders. Touches nothing outside a temp folder.
#   bash deploy/leapswitch/test_caddyfile.sh                     (uses `caddy` from PATH)
#   CADDY=/path/to/caddy bash deploy/leapswitch/test_caddyfile.sh [another Caddyfile]
# Ports used on 127.0.0.1: 18081 staging, 18082 API, 18083 redesign, 18084 admin, 18090 stub API.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; file="${1:-$here/Caddyfile}"; caddy="${CADDY:-caddy}"
command -v "$caddy" >/dev/null || { echo "No Caddy found. Set CADDY=/path/to/caddy."; exit 2; }
t="$(mktemp -d)"; pids=(); trap 'kill "${pids[@]}" 2>/dev/null; rm -rf "$t"' EXIT
export XDG_DATA_HOME="$t/data" XDG_CONFIG_HOME="$t/config"
for s in frontend frontend-redesign frontend-admin; do
  mkdir -p "$t/srv/$s/assets"
  echo "<!doctype html><title>$s page</title>" | tee "$t/srv/$s/index.html" > "$t/srv/$s/admin.html"
  python3 -c "print('var a=1;'*2000)" > "$t/srv/$s/assets/index-abc123.js"
done
cat > "$t/api.py" <<'P'
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
JSON = json.dumps({"rows": [{"name": f"Invented Fund {i}", "value": "100.00"} for i in range(3000)]}).encode()
PDF = b"%PDF-1.7\n" + bytes(range(256)) * 400
class H(BaseHTTPRequestHandler):
    def do_GET(s):
        pdf = s.path.endswith(".pdf"); b = PDF if pdf else JSON
        s.send_response(200); s.send_header("Content-Type", "application/pdf" if pdf else "application/json"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
open("json.ref", "wb").write(JSON); open("pdf.ref", "wb").write(PDF)
ThreadingHTTPServer(("127.0.0.1", 18090), H).serve_forever()
P
sed -e "s#/srv/#$t/srv/#g" -e 's#backend:8000#127.0.0.1:18090#g' -e 's#^admin\.unifolio\.in {#http://127.0.0.1:18084 {#' "$file" > "$t/Caddyfile"
export LS_FRONTEND_DOMAIN=http://127.0.0.1:18081 LS_API_DOMAIN=http://127.0.0.1:18082 LS_REDESIGN_DOMAIN=http://127.0.0.1:18083
printf '{\n\tadmin off\n}\n' | cat - "$t/Caddyfile" > "$t/Caddyfile.test"
"$caddy" validate --adapter caddyfile --config "$t/Caddyfile.test" > "$t/validate.log" 2>&1 || { tail -5 "$t/validate.log"; echo "FAIL validate"; exit 1; }
(cd "$t" && exec python3 api.py) & pids+=($!)
"$caddy" run --adapter caddyfile --config "$t/Caddyfile.test" > "$t/run.log" 2>&1 & pids+=($!)
for _ in $(seq 40); do curl -s -o /dev/null http://127.0.0.1:18084/ && curl -s -o /dev/null http://127.0.0.1:18082/x && break; sleep .25; done
bad=0; ok() { if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1: expected '$3', got '$2'"; bad=1; fi; }
head_of() { curl -s -D - -o /dev/null -H 'Accept-Encoding: gzip' "$2" | tr -d '\r' | awk -F': ' -v k="$1" 'tolower($1)==k {print $2}'; }
code() { curl -s -o /dev/null -w '%{http_code}' "$1"; }
api=http://127.0.0.1:18082
ok "API reply is compressed" "$(head_of content-encoding $api/household)" gzip
curl -s --compressed $api/household | cmp -s - "$t/json.ref"; ok "API reply is the same once opened" $? 0
curl -s --compressed $api/report.pdf | cmp -s - "$t/pdf.ref"; ok "PDF is the same, byte for byte" $? 0
ok "PDF is not compressed" "$(head_of content-encoding $api/report.pdf)" ""
ok "Admin API reply is compressed" "$(head_of content-encoding http://127.0.0.1:18084/admin/api/today)" gzip
for site in staging:18081 redesign:18083 admin:18084; do
  n=${site%:*}; u=http://127.0.0.1:${site#*:}
  ok "$n: app file answers" "$(code $u/assets/index-abc123.js)" 200
  ok "$n: app file is kept" "$(head_of cache-control $u/assets/index-abc123.js)" "public, max-age=31536000, immutable"
  ok "$n: app file is compressed" "$(head_of content-encoding $u/assets/index-abc123.js)" gzip
  ok "$n: missing app file is 404" "$(code $u/assets/missing-000.js)" 404
  ok "$n: missing app file is not kept" "$(head_of cache-control $u/assets/missing-000.js)" ""
  for path in / /portfolio/mutual-funds; do
    ok "$n: $path answers" "$(code $u$path)" 200
    ok "$n: $path is checked on every visit" "$(head_of cache-control $u$path)" no-cache
  done
  ok "$n: security header stays" "$(head_of x-content-type-options $u/assets/index-abc123.js)" nosniff
done
[ $bad = 0 ] && echo "All checks passed."; exit $bad
