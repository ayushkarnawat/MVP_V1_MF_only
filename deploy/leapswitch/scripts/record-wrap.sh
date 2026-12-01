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
exec_id=$(record_start "$job_name") || exec_id=""
output=$("$@" 2>&1)
status=$?
printf '%s\n' "$output"
if [ -n "$exec_id" ]; then
    printf '%s' "$output" | record_end "$exec_id" "$status"
fi
if [ "$status" -ne 0 ]; then
    printf '%s' "$output" | docker compose run --rm -T backend python scripts/send_job_failure_alert.py "$job_name" "$status"
fi
exit "$status"
