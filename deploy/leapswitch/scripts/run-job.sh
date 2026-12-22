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

# Job-level tokens that email on a successful run. Classification of every *_ALERT token in backend/
# (job-level vs per-item): Docs/orchestration/deploy-guide-standing-lessons.md, lesson 17. A new
# job-level token must be added here, or a successful run that prints it emails nobody.
ATTENTION_PATTERN='NOTIFICATION_ALERT( |$)|ANALYTICS_RECOMPUTE_ALERT( |$)'
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|STOCK_FUNDAMENTALS_ALERT (stock_refresh_incomplete|stock_refresh_failed|index_refresh_incomplete|index_refresh_failed)( |$)'
# Whole-run data problems in stock fundamentals (review, 10 Dec 2026): many stocks without a P/B, no usable BSE
# price file, or only one more than three days old.
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|STOCK_FUNDAMENTALS_ALERT (pb_unavailable_many|bse_file_unusable|bse_file_stale)( |$)'
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|PORTFOLIO_DISCLOSURE_ALERT amc=ALL '
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|FUND_MANAGER_ALERT( |$)|BENCHMARK_ALERT( |$)|FILINGS_BOOK_VALUE_ALERT( |$)|NSE_SYMBOL_FILL_ALERT( |$)'
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|SEBI_REGISTER_SHORT_ALERT( |$)|DIRECTORY_CHANGED_ALERT( |$)|SOURCE_EMPTY_ALERT( |$)'
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|SOURCE_CHECK_ALERT mail_failed( |$)|SOURCE_MOVED'
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|DEBT_FILE_NO_RATING_COLUMN( |$)|TBILL_SERIES_STALE( |$)'
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|EXPLORE_METRICS_ALERT( |$)|FUND_NEWS_ALERT( |$)'
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|SCORER_V2_ALERT( |$)'
# Gold and Real Estate jobs (14 Dec 2026): asset reminders, the NHB price index and the metals rate engine. They
# exit 1 on most of these, but a run that prints one and still exits 0 must email too.
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|ASSET_REMINDER_ALERT( |$)|PRICE_INDEX_ALERT( |$)|METAL_RATE_LOW_CONFIDENCE( |$)'
# RBI SGB notices (15 Dec 2026): a weekly run that skipped a notice it could not read still exits 0.
ATTENTION_PATTERN="$ATTENTION_PATTERN"'|SGB_NOTICE_ALERT( |$)'
# The per-house DEBT_FOOTER_GAP line is deliberately NOT here (job record only); the footer e-mails are the
# DEBT_FOOTER_STOPPED / DEBT_FOOTER_FIRST_SEEN lines, printed as PORTFOLIO_DISCLOSURE_ALERT amc=ALL above.

job_name="$1"
shift

. "./scripts/lib-record.sh"
# One run per job at a time: a slow Docker must not pile up every-minute or every-5-minute runs.
# Taken before recording, so a skipped run leaves no half-open execution row.
take_job_lock "$job_name" || exit 0
exec_id=$(record_start "$job_name") || exec_id=""
minutes=$(awk -v job="$job_name" '$1 == job { print $2; exit }' ./scripts/job-minutes.txt)
minutes=${minutes:-90}
output=$(docker compose run --rm -T backend timeout --kill-after=60 "${minutes}m" python "$@" 2>&1)
status=$?
printf '%s\n' "$output"

if [ -n "$exec_id" ]; then
	printf '%s' "$output" | record_end "$exec_id" "$status"
fi

if [ "$status" -ne 0 ]; then
	printf '%s' "$output" | docker compose run --rm -T backend python scripts/send_job_failure_alert.py "$job_name" "$status"
else
	# Only job-level "needs attention" lines email on a successful run. Per-item lines (one stock's
	# missing P/B, one fund house waiting for a hand import, one changed source that check-sources
	# already emails about itself) stay in the Admin record, which marks the run "attention" for any
	# *_ALERT line (job_recording.py).
	warnings=$(printf '%s\n' "$output" | grep -E "$ATTENTION_PATTERN" | head -n 50 | cut -c1-400)
	if [ -n "$warnings" ]; then
		printf '%s\n' "$warnings" | docker compose run --rm -T backend python scripts/send_job_failure_alert.py "$job_name" ATTENTION
	fi
fi

exit "$status"
