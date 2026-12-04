#!/bin/sh
set -eu
# Invoked through record-wrap.sh host-stats by the deployment crontab.
disk_pct=$(df -P / | awk 'NR==2 {gsub(/%/, "", $5); print $5}')
memory_pct=$(awk '/MemTotal:/ {total=$2} /MemAvailable:/ {available=$2} END {if (total>0) printf "%.0f", (total-available)*100/total; else exit 1}' /proc/meminfo)
script_dir=$(CDPATH= cd "$(dirname "$0")" && pwd)
repo_dir=$(CDPATH= cd "$script_dir/../../.." && pwd -P)
# Cron runs this as root on a checkout owned by another user: without safe.directory git refuses with
# "dubious ownership" (hidden by 2>/dev/null) and the version was recorded as null. Passed with -c so no
# global git config is needed; it trusts this one path only.
version=$(git -c safe.directory="$repo_dir" -C "$repo_dir" rev-parse --short HEAD 2>/dev/null || true)
cd "$script_dir/.."
docker compose run --rm -T backend python -c '
import json, sys
from sqlalchemy import text
from app.db.session import SessionLocal
with SessionLocal() as db:
    migration = ",".join(db.scalars(text("SELECT version_num FROM alembic_version")))
print("JOB_SUMMARY " + json.dumps(dict(disk_pct=int(sys.argv[1]), memory_pct=int(sys.argv[2]), version=sys.argv[3] or None, migration=migration)))
' "$disk_pct" "$memory_pct" "$version"
