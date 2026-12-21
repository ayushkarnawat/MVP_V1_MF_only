#!/bin/sh

record_start() {
    docker compose run --rm -T backend python scripts/record_job.py start "$1" --triggered-by "${2:-cron}" 2>/dev/null
}

# Non-blocking per-job lock (flock -n on /run/lock/unifolio-<job>.lock), held on file descriptor 9 for
# the rest of the calling script and inherited by the docker clients it starts, so it is released only
# when the whole run (recording and alert email included) is over. Returns 1 only when another run of
# the same job still holds it; the caller then exits 0 without recording, and the watcher reports the
# skipped slot as a missed run. Fails open (runs unlocked) where flock or a writable lock directory is
# missing, so a host without util-linux keeps today's behaviour. UNIFOLIO_LOCK_DIR overrides the
# directory (tests).
take_job_lock() {
    case "$1" in ''|*[!A-Za-z0-9_-]*) return 0 ;; esac
    command -v flock >/dev/null 2>&1 || return 0
    lock_dir=${UNIFOLIO_LOCK_DIR:-/run/lock}
    { [ -d "$lock_dir" ] && [ -w "$lock_dir" ]; } || return 0
    lock_file="$lock_dir/unifolio-$1.lock"
    # exec with a failing redirection would end the whole script, so check writability first.
    if [ -e "$lock_file" ] && [ ! -w "$lock_file" ]; then return 0; fi
    exec 9>>"$lock_file"
    if ! flock -n 9; then
        echo "$1: skipped, the previous run still holds $lock_file" >&2
        return 1
    fi
    return 0
}

record_end() {
    case "$1" in ''|*[!0-9]*) return 0 ;; esac
    docker compose run --rm -T backend python scripts/record_job.py end "$1" --exit-code "$2" >/dev/null 2>&1 || :
}
