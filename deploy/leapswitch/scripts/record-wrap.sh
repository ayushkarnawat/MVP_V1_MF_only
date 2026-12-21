#!/bin/sh
set -u
if [ "$#" -lt 2 ]; then
    echo 'usage: record-wrap.sh <job-name> <command...>' >&2
    exit 2
fi
script_dir=$(CDPATH= cd "$(dirname "$0")" && pwd) || exit 1
cd "$script_dir/.." || exit 1
. "$script_dir/lib-record.sh"
job_name="$1"
shift
# One run per job at a time (host-stats every 15 minutes must not pile up behind a slow Docker).
take_job_lock "$job_name" || exit 0
exec_id=$(record_start "$job_name") || exec_id=""
output=$("$@" 2>&1)
status=$?
printf '%s\n' "$output"
if [ -n "$exec_id" ]; then
    printf '%s' "$output" | record_end "$exec_id" "$status"
fi
# Local state survives a backend/database outage and resets after recovery.
alert_failure=true
if [ "$job_name" = "host-stats" ]; then
    failure_marker="$script_dir/../.host-stats-failed"
    if [ "$status" -eq 0 ]; then
        rmdir "$failure_marker" 2>/dev/null || :
    elif ! mkdir "$failure_marker" 2>/dev/null; then
        alert_failure=false
    fi
fi
if [ "$status" -ne 0 ] && [ "$alert_failure" = true ]; then
    printf '%s' "$output" | docker compose run --rm -T backend python scripts/send_job_failure_alert.py "$job_name" "$status"
fi
exit "$status"
