#!/bin/sh
# Runs one scheduled job via `docker compose run`, emailing failures and
# successful runs with warning lines through the existing SES provider instead of a new
# notification channel (backend/scripts/send_job_failure_alert.py) -- the
# cron equivalent of AWS's CloudWatch-alarm-on-log-pattern alerts, since
# CloudPe has no managed alarm/alert service.
#
# Usage: run-job.sh <job-name> <python-args...>
# Example: run-job.sh nav-daily scripts/jobs/refresh_nav_daily.py
set -u
cd "$(dirname "$0")/.." || exit 1

job_name="$1"
shift

. "./scripts/lib-record.sh"
exec_id=$(record_start "$job_name") || exec_id=""
output=$(docker compose run --rm -T backend python "$@" 2>&1)
status=$?
printf '%s\n' "$output"

if [ -n "$exec_id" ]; then
	printf '%s' "$output" | record_end "$exec_id" "$status"
fi

if [ "$status" -ne 0 ]; then
	printf '%s' "$output" | docker compose run --rm -T backend python scripts/send_job_failure_alert.py "$job_name" "$status"
else
	warnings=$(printf '%s\n' "$output" | grep -E '[A-Z_]+_ALERT( |$)|SOURCE_MOVED' | head -n 50 | cut -c1-400)
	if [ -n "$warnings" ]; then
		printf '%s\n' "$warnings" | docker compose run --rm -T backend python scripts/send_job_failure_alert.py "$job_name" ATTENTION
	fi
fi

exit "$status"
