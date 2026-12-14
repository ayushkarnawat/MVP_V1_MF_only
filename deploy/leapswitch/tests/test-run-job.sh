#!/bin/sh
set -u
here=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
test_root=$(CDPATH= cd "${TMPDIR:-/tmp}" && pwd -P) || exit 1
work=$(mktemp -d "$test_root/unifolio-record-test.XXXXXX") || exit 1
cleanup() {
    case "$work" in "$test_root"/unifolio-record-test.*) rm -rf -- "$work" ;; esac
}
trap cleanup EXIT
mkdir -p "$work/bin"
LOG="$work/events"
END_LOG="$work/end-output"
END_ARGS="$work/end-args"
export LOG END_LOG END_ARGS
cat >"$work/bin/docker" <<'EOF'
#!/bin/sh
case "$*" in
    *"scripts/record_job.py start "*)
        echo start >>"$LOG"
        case "${RECORD_MODE:-ok}" in fail) exit 1 ;; empty) exit 0 ;; esac
        echo 7 ;;
    *"scripts/record_job.py end "*)
        echo end >>"$LOG"
        echo "$*" >"$END_ARGS"
        cat >"$END_LOG"
        [ "${RECORD_MODE:-ok}" = end-fail ] && exit 1 ;;
    *"scripts/send_job_failure_alert.py "*)
        echo alert >>"$LOG"
        cat >/dev/null
        exit 99 ;;
    *)
        echo job >>"$LOG"
        echo 'JOB_SUMMARY {"navs":12}'
        [ -z "${DEBT_LINE:-}" ] || echo "$DEBT_LINE"
        exit "${JOB_EXIT:-0}" ;;
esac
exit 0
EOF
chmod +x "$work/bin/docker"
PATH="$work/bin:$PATH"
export PATH
# Keep job locks inside the disposable directory, never in the host's /run/lock.
lock_dir="$work/locks"
mkdir -p "$lock_dir"
UNIFOLIO_LOCK_DIR="$lock_dir"
export UNIFOLIO_LOCK_DIR
fail=0
check() {
    if [ "$1" = "$2" ]; then echo "ok - $3"; else echo "FAIL - $3"; fail=$((fail + 1)); fi
}
run() {
    : >"$LOG"
    rm -f "$END_LOG" "$END_ARGS"
    sh "$here/scripts/run-job.sh" test-job scripts/test-job.py >"$work/output" 2>&1
    rc=$?
}
RECORD_MODE=ok JOB_EXIT=0
export RECORD_MODE JOB_EXIT
run
check "$rc" 0 'successful job exit preserved'
check "$(tr '\n' ' ' <"$LOG")" 'start job end ' 'recorder surrounds job'
check "$(cat "$END_LOG" 2>/dev/null)" 'JOB_SUMMARY {"navs":12}' 'recorder receives job output'
grep -q -- '--exit-code 0' "$END_ARGS" 2>/dev/null || fail=$((fail + 1))
for DEBT_LINE in 'DEBT_FILE_NO_RATING_COLUMN house=Example' 'PORTFOLIO_DISCLOSURE_ALERT amc=ALL reason=debt_columns detail=DEBT_FOOTER_STOPPED house=Example month=2026-11 share=75' 'BENCHMARK_ALERT TBILL_SERIES_STALE days=12 series=tbill_91d' 'SCORER_V2_ALERT held=2' 'SCORER_V2_ALERT gaps=1' 'ASSET_REMINDER_ALERT failed=1' 'PRICE_INDEX_ALERT missing_previously_loaded_quarter' 'METAL_RATE_LOW_CONFIDENCE date=2026-12-10 inputs=2 spread=0.03'; do
    export DEBT_LINE
    run
    check "$rc" 0 'debt warning preserves successful exit'
    check "$(tr '\n' ' ' <"$LOG")" 'start job end alert ' 'debt warning sends attention email'
done
# The per-house footer-gap line stays in the job record only (10 Dec 2026 review).
DEBT_LINE='PORTFOLIO_DISCLOSURE_ALERT amc=Example reason=debt_footer_gap detail=DEBT_FOOTER_GAP house=Example month=2026-11 share=75 expected=printed'
export DEBT_LINE
run
check "$(tr '\n' ' ' <"$LOG")" 'start job end ' 'footer gap line sends no email'
unset DEBT_LINE
for RECORD_MODE in fail empty; do
    JOB_EXIT=7
    run
    check "$rc" 7 'failed job exit survives recorder and alert failures'
    check "$(tr '\n' ' ' <"$LOG")" 'start job alert ' 'job and failure email run once without an execution id'
done
RECORD_MODE=end-fail JOB_EXIT=0
run
check "$rc" 0 'recorder end failure cannot fail the job'
RECORD_MODE=ok JOB_EXIT=7
run
check "$rc" 7 'recorded failed job retains its exit status'
check "$(tr '\n' ' ' <"$LOG")" 'start job end alert ' 'recorded failure still emails'
grep -q -- '--exit-code 7' "$END_ARGS" 2>/dev/null || fail=$((fail + 1))
: >"$LOG"
sh "$here/scripts/record-wrap.sh" backup sh -c 'echo host-output; exit 3' >"$work/output" 2>&1
rc=$?
check "$rc" 3 'host command exit preserved'
check "$(cat "$END_LOG" 2>/dev/null)" host-output 'host command output recorded'
check "$(tr '\n' ' ' <"$LOG")" 'start end alert ' 'host command recorded without a container job'

# Per-job lock: a second run of the same job while the first still holds the lock is skipped, exits 0,
# and records nothing; another job name is not blocked; the lock is free again after the run.
if command -v flock >/dev/null 2>&1; then
    RECORD_MODE=ok JOB_EXIT=0
    flock "$lock_dir/unifolio-test-job.lock" sleep 3 &
    holder=$!
    sleep 1
    run
    check "$rc" 0 'locked run exits 0'
    check "$(cat "$LOG")" '' 'locked run neither records nor runs the job'
    grep -q 'skipped, the previous run still holds' "$work/output" || { echo 'FAIL - skip message'; fail=$((fail + 1)); }
    : >"$LOG"
    sh "$here/scripts/run-job.sh" other-job scripts/test-job.py >"$work/output" 2>&1
    check "$?" 0 'a different job is not blocked by that lock'
    check "$(tr '\n' ' ' <"$LOG")" 'start job end ' 'the different job ran and was recorded'
    : >"$LOG"
    sh "$here/scripts/record-wrap.sh" test-job sh -c 'echo wrapped' >"$work/output" 2>&1
    check "$?" 0 'record-wrap also skips while the job lock is held'
    check "$(cat "$LOG")" '' 'record-wrap skip records nothing'
    # flock keeps the lock in its sleeping child, so wait for the holder to finish rather than killing it.
    wait "$holder" 2>/dev/null
    run
    check "$(tr '\n' ' ' <"$LOG")" 'start job end ' 'lock released after the holder ends; the next run records'
    sh "$here/scripts/record-wrap.sh" host-stats sh -c 'echo JOB_SUMMARY {}' >"$work/output" 2>&1
    check "$?" 0 'record-wrap takes and releases its own lock'
    flock -n "$lock_dir/unifolio-host-stats.lock" true
    check "$?" 0 'record-wrap lock is free after its run'
else
    echo 'skip - flock not installed; lock tests not run'
fi
[ "$fail" -eq 0 ]
