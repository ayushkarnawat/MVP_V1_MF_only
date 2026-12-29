#!/usr/bin/env bash
# Compare gallery screens of one front-end lane with the approved measurements. Run in Git Bash on Windows.
#   Docs/orchestration/mira-reference/gallery-check.sh <name> [<name> ...]
#   MIRA_LANE=ag-mira-2 Docs/orchestration/mira-reference/gallery-check.sh m3 m4      (default lane: ag-mira-1)
# Copies the lane to its WSL mirror (through wave-fe-check.sh), starts Vite there on port 5199, runs check_look.py
# once per name, prints one line each (details of the wrong ones go to $MIRA_OUT), and stops Vite.
# Exit code: the number of screens that are not exact.
set -uo pipefail
[ $# -gt 0 ] || { echo "usage: gallery-check.sh <name> ..." >&2; exit 2; }
HERE="$(cd "$(dirname "$0")" && pwd)"
LANE="${MIRA_LANE:-ag-mira-1}"
OUT="${MIRA_OUT:-$(mktemp -d)}"; mkdir -p "$OUT"
export MSYS_NO_PATHCONV=1
wsl_path() { echo "$1" | sed -E 's#^/([a-zA-Z])/#/mnt/\L\1/#'; }

# Linting one file is the quickest mode that refreshes the mirror. Types, tests and lint are separate checks.
if [ -z "${MIRA_SKIP_SYNC:-}" ]; then
  wsl.exe -d Ubuntu -- env UNIFOLIO_WT_ROOT=/mnt/c/Users/Dell/lanes UNIFOLIO_AG_ROOT=/mnt/c/Users/Dell \
    bash "$(wsl_path "$HERE")/../wave-fe-check.sh" "$LANE" lint src/main.tsx >"$OUT/sync.txt" 2>&1 \
    || { echo "mirror not refreshed: $(tail -n 2 "$OUT/sync.txt")" >&2; exit 2; }
fi

wsl.exe -d Ubuntu -- bash -c "cd ~/cr6-fe-$LANE && PATH=\$HOME/.nvm/versions/node/v20.20.2/bin:/usr/bin:/bin exec npx --no-install vite --host 0.0.0.0 --port 5199 --strictPort" >"$OUT/vite.txt" 2>&1 &
VITE=$!
# strictPort: only this lane's Vite can own 5199. The pattern is bracketed so pkill does not match its own shell.
stop() { wsl.exe -d Ubuntu -- bash -c "pkill -f '[v]ite --host 0.0.0.0 --port 5199'" >/dev/null 2>&1; wait "$VITE" 2>/dev/null; }
trap stop EXIT
for _ in $(seq 40); do
  kill -0 "$VITE" 2>/dev/null || { echo "Vite stopped: $(tail -n 3 "$OUT/vite.txt")" >&2; exit 2; }
  curl -s -o /dev/null "http://localhost:5199/" && break
  sleep 0.5
done

# Three browsers at a time: this laptop has 7.7 GB of memory.
CHECK="$(cygpath -m "$HERE/check_look.py")"
i=0
for name in "$@"; do
  python -X utf8 "$CHECK" "$name" "http://localhost:5199/__mira?case=$name" >"$OUT/$name.txt" 2>&1 &
  pids[i]=$!
  i=$((i+1)); [ $((i % 3)) -eq 0 ] && wait "${pids[@]: -3}"
done
wait "${pids[@]}"
bad=0
for name in "$@"; do
  last="$(tr -d "\r" <"$OUT/$name.txt" | grep -v "^ *$" | tail -n 1)"
  if [ "$last" = "0 differences" ]; then echo "$name: 0 differences"; else bad=$((bad+1)); echo "$name: ${last:0:140}  ($OUT/$name.txt)"; fi
done
echo "$(( $# - bad )) of $# exact"
exit "$bad"
