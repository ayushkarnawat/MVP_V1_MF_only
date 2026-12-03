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
        exit "${JOB_EXIT:-0}" ;;
esac
exit 0
EOF
chmod +x "$work/bin/docker"
PATH="$work/bin:$PATH"
export PATH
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
[ "$fail" -eq 0 ]
