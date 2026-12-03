#!/bin/sh

record_start() {
    docker compose run --rm -T backend python scripts/record_job.py start "$1" --triggered-by "${2:-cron}" 2>/dev/null
}

record_end() {
    case "$1" in ''|*[!0-9]*) return 0 ;; esac
    docker compose run --rm -T backend python scripts/record_job.py end "$1" --exit-code "$2" >/dev/null 2>&1 || :
}
