#!/bin/sh
# Offline tests for scripts/deploy.sh + scripts/lib-deploy.sh (H1 low-disk
# warning, H2 skip-unchanged-backend, H4 build-before-frontend). Uses a fake
# docker and df on PATH and a throwaway git repo, so it touches no real
# containers or disk. Run: sh deploy/leapswitch/tests/test-deploy.sh
set -u
here=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
pass=0
fail=0

ok() { pass=$((pass + 1)); echo "ok   - $1"; }
bad() { fail=$((fail + 1)); echo "FAIL - $1"; }
has() { grep -q -- "$2" "$1" && ok "$3" || bad "$3"; }
lacks() { grep -q -- "$2" "$1" && bad "$3" || ok "$3"; }

# --- fake binaries -----------------------------------------------------------
[ -x "$here/scripts/run-job.sh" ] && ok "T-bill cron wrapper executable" || bad "T-bill cron wrapper executable"
has "$here/scripts/run-job.sh" "compose run --rm -T backend python" "T-bill wrapper uses run --rm -T"
lacks "$here/scripts/run-job.sh" "compose exec" "T-bill wrapper never uses compose exec"
has "$here/crontab.leapswitch" '\$RUN tbill-series-daily scripts/jobs/tbill_series_daily.py' "T-bill job is scheduled"
has "$here/crontab.leapswitch" '30 7 \* 12 \* \$RUN partition-guard-yearly scripts/jobs/partition_guard.py' "partition guard is scheduled in December"
mkdir -p "$work/bin"
cat >"$work/bin/docker" <<'EOF'
#!/bin/sh
echo "docker $*" >>"$LOG"
case "$*" in
	"compose run --rm -T backend python -") cat >"$LOG.registry-stdin"; exit "${FAKE_REGISTRY_RC:-0}" ;;
	"compose run --rm -T backend python scripts/send_job_failure_alert.py"*) cat >"$LOG.stdin"; exit "${FAKE_MAIL_RC:-0}" ;;
	"compose run --rm -T backend timeout --kill-after=60 "*"m python scripts/jobs/"*) printf '%s\n' "${FAKE_JOB_OUT:-}"; exit "${FAKE_JOB_RC:-0}" ;;
	"image inspect -f {{.Id}} leapswitch-backend:previous") echo "${FAKE_PREVIOUS_IMAGE:-sha256:previmage}"; exit 0 ;;
	"image inspect -f"*)
		[ -n "${FAKE_NO_IMAGE:-}" ] && exit 1
		# After a successful build :latest names the new image, unless the build reproduced the old one.
		if [ -f "$LOG.built" ] && [ -z "${FAKE_SAME_IMAGE:-}" ]; then echo sha256:newimage; else echo sha256:oldimage; fi
		exit 0 ;;
	"image inspect"*) [ -n "${FAKE_NO_IMAGE:-}" ] && exit 1; exit 0 ;;
	"compose build"*) [ -n "${FAKE_BUILD_FAIL:-}" ] && exit 1; : >"$LOG.built"; exit 0 ;;
	"compose ps -q backend") [ -n "${FAKE_RUNNING_IMAGE:-}" ] && echo cid123; exit 0 ;;
	"inspect -f {{.Image}} cid123") echo "$FAKE_RUNNING_IMAGE"; exit 0 ;;
esac
exit 0
EOF
cat >"$work/bin/df" <<'EOF'
#!/bin/sh
echo "Filesystem 1024-blocks Used Available Capacity Mounted"
echo "/dev/x 100 1 ${FAKE_AVAIL_KB:-99999999} ${FAKE_PCT:-1}% /"
EOF
cat >"$work/bin/crontab" <<'EOF'
#!/bin/sh
[ "$*" = "-l" ] || exit 2
printf '0 1 * * * /opt/unifolio/job.sh\n'
EOF
chmod +x "$work/bin/docker" "$work/bin/df" "$work/bin/crontab"
# Exercise the real snapshot step entirely inside the disposable test directory.
export UNIFOLIO_CRONTAB_SNAPSHOT="$work/crontab.snapshot"

# --- throwaway repo shaped like the real one ---------------------------------
repo="$work/repo"
mkdir -p "$repo/deploy/leapswitch" "$repo/backend" "$repo/frontend"
cp -r "$here/scripts" "$repo/deploy/leapswitch/scripts"
printf 'LS_API_DOMAIN=x\nGOOGLE_OAUTH_CLIENT_ID=y\n' >"$repo/deploy/leapswitch/.env"
echo a >"$repo/backend/app.py"
echo a >"$repo/frontend/index.html"
(
	cd "$repo" && git init -q && git config user.email t@t && git config user.name t &&
		git add -A && git commit -q -m init
)

state="$work/state"
run() { # run <name> [args...]; leaves exit code in $rc and output in $LOG
	name=$1
	shift
	LOG="$work/$name.log"
	: >"$LOG"
	rm -f "$LOG.built"
	export LOG
	PATH="$work/bin:$PATH" DEPLOY_STATE_DIR="$state" \
		sh "$repo/deploy/leapswitch/scripts/deploy.sh" "$@" </dev/null >>"$LOG" 2>&1
	rc=$?
}
head_sha() { (cd "$repo" && git rev-parse HEAD); }

# 1. no state file -> builds, builds BEFORE the frontend, records HEAD
unset FAKE_BUILD_FAIL FAKE_NO_IMAGE FAKE_AVAIL_KB
rm -rf "$state"
run first
[ "$rc" = 0 ] && ok "first deploy succeeds" || bad "first deploy succeeds (rc=$rc)"
has "$work/first.log" "backend: building" "no state file -> builds"
b=$(grep -n "compose build" "$work/first.log" | head -1 | cut -d: -f1)
f=$(grep -n "docker run" "$work/first.log" | head -1 | cut -d: -f1)
[ -n "$b" ] && [ -n "$f" ] && [ "$b" -lt "$f" ] && ok "backend built before the frontend goes live" || bad "build order"
has "$work/first.log" "tag sha256:oldimage leapswitch-backend:previous" "old image tagged :previous"
has "$work/first.log" "npm ci && npm run build && npm run build:admin" "frontend deploy also builds the admin bundle"
has "$work/first.log" "builder prune --keep-storage 3GB -f" "cache capped after a build"
[ "$(cat "$state/last-backend-commit")" = "$(head_sha)" ] && ok "HEAD recorded" || bad "HEAD recorded"

# 2. backend unchanged -> skip, :previous untouched, no prune
run unchanged
[ "$rc" = 0 ] && ok "unchanged deploy succeeds" || bad "unchanged deploy succeeds (rc=$rc)"
has "$work/unchanged.log" "skipping the rebuild" "unchanged backend -> skip"
lacks "$work/unchanged.log" "compose build" "no compose build when unchanged"
lacks "$work/unchanged.log" "leapswitch-backend:previous" ":previous not overwritten when skipping"
has "$work/unchanged.log" "docker run" "frontend still built when backend skipped"

# 3. frontend-only change still skips the backend
echo b >"$repo/frontend/index.html"
(cd "$repo" && git commit -q -am fe)
run feonly
lacks "$work/feonly.log" "compose build" "frontend-only commit -> backend skipped"

# 4. committed backend change -> builds
echo b >"$repo/backend/app.py"
(cd "$repo" && git commit -q -am be)
run bechange
has "$work/bechange.log" "backend/ differs" "committed backend change -> builds"

# 5. uncommitted and untracked backend edits -> build
run clean
lacks "$work/clean.log" "compose build" "clean tree again -> skip"
echo c >>"$repo/backend/app.py"
run dirty
has "$work/dirty.log" "compose build" "uncommitted backend edit -> builds"
(cd "$repo" && git checkout -q -- backend)
echo n >"$repo/backend/new.py"
run untracked
has "$work/untracked.log" "compose build" "untracked backend file -> builds"
rm "$repo/backend/new.py"

# 6. forced rebuild, missing image, unknown recorded commit
run forced --rebuild-backend
has "$work/forced.log" "compose build" "--rebuild-backend builds"
FAKE_NO_IMAGE=1 run noimage
has "$work/noimage.log" "compose build" "missing :latest image -> builds"
unset FAKE_NO_IMAGE
echo deadbeefdeadbeefdeadbeefdeadbeefdeadbeef >"$state/last-backend-commit"
run badsha
has "$work/badsha.log" "compose build" "unknown recorded commit -> builds"

# 7. low disk (H1)
echo 1 >"$repo/backend/app.py"
(cd "$repo" && git commit -q -am be2)
FAKE_AVAIL_KB=$((5 * 1024 * 1024)) run lowdisk
[ "$rc" = 1 ] && ok "5 GB free + backend rebuild -> stops without a terminal" || bad "low disk stops (rc=$rc)"
has "$work/lowdisk.log" "WARNING: a backend rebuild needs about 10 GB" "warning names the need and the free space"
lacks "$work/lowdisk.log" "compose build" "nothing built after the warning stop"
lacks "$work/lowdisk.log" "docker run" "frontend untouched after the warning stop"
FAKE_AVAIL_KB=$((5 * 1024 * 1024)) run lowforce --force
[ "$rc" = 0 ] && ok "--force continues past the warning" || bad "--force continues (rc=$rc)"
has "$work/lowforce.log" "compose build" "--force still builds"
# Backend now recorded as deployed, so a frontend-only deploy needs only 1 GB
FAKE_AVAIL_KB=$((5 * 1024 * 1024)) run fe5gb
[ "$rc" = 0 ] && ok "frontend-only deploy fine with 5 GB free" || bad "fe-only 5 GB (rc=$rc)"
FAKE_AVAIL_KB=$((500 * 1024)) run fe500mb
[ "$rc" = 1 ] && ok "frontend-only deploy warns under 1 GB" || bad "fe-only 500 MB (rc=$rc)"

# 8. failed build (H4): frontend untouched, :latest restored, state not advanced
echo 2 >"$repo/backend/app.py"
(cd "$repo" && git commit -q -am be3)
before=$(cat "$state/last-backend-commit")
FAKE_BUILD_FAIL=1 run buildfail
[ "$rc" = 1 ] && ok "failed build exits non-zero" || bad "failed build rc=$rc"
lacks "$work/buildfail.log" "docker run" "failed build never reaches the frontend"
lacks "$work/buildfail.log" "compose up" "failed build never restarts containers"
has "$work/buildfail.log" "tag sha256:oldimage leapswitch-backend:latest" ":latest pointed back at the running image"
[ "$(cat "$state/last-backend-commit")" = "$before" ] && ok "state not advanced by a failed build" || bad "state advanced on failure"

# 8b. :previous comes from the RUNNING container, not from a hand-built :latest (MF release rollback defect)
echo 3 >"$repo/backend/app.py"
(cd "$repo" && git commit -q -am be4)
FAKE_RUNNING_IMAGE=sha256:running run prebuilt
has "$work/prebuilt.log" "tag sha256:running leapswitch-backend:previous" ":previous is the running image"
lacks "$work/prebuilt.log" "tag sha256:oldimage leapswitch-backend:previous" ":previous is not the hand-built :latest"
has "$work/prebuilt.log" "is not the image the backend is running" "a pre-built :latest is called out"
FAKE_RUNNING_IMAGE=sha256:oldimage FAKE_SAME_IMAGE=1 run sameimage --rebuild-backend
lacks "$work/sameimage.log" "tag sha256:oldimage leapswitch-backend:previous" ":previous untouched when the build reproduces the running image"
has "$work/sameimage.log" "previous left as it was" "says :previous was left alone"
FAKE_RUNNING_IMAGE=sha256:running FAKE_BUILD_FAIL=1 run prebuiltfail --rebuild-backend
has "$work/prebuiltfail.log" "tag sha256:running leapswitch-backend:latest" "failed build points :latest back at the running image"

# 8c. rollback.sh refuses a rollback that would change nothing
rb() { # rb <name>; output in $work/<name>.log
	LOG="$work/$1.log"
	: >"$LOG"
	export LOG
	PATH="$work/bin:$PATH" sh "$repo/deploy/leapswitch/scripts/rollback.sh" </dev/null >>"$LOG" 2>&1
	rc=$?
}
FAKE_RUNNING_IMAGE=sha256:previmage rb rbnoop
[ "$rc" = 1 ] && ok "rollback refuses when :previous is already running" || bad "rollback no-op refused (rc=$rc)"
lacks "$work/rbnoop.log" "tag leapswitch-backend:previous leapswitch-backend:latest" "no-op rollback changes no tag"
FAKE_RUNNING_IMAGE=sha256:newimage rb rbok
[ "$rc" = 0 ] && ok "rollback to a different image succeeds" || bad "rollback rc=$rc"
has "$work/rbok.log" "tag leapswitch-backend:previous leapswitch-backend:latest" "rollback retags :latest"
has "$work/rbok.log" "compose up -d" "rollback restarts the stack"

# 9. disk alert (check-disk.sh)
chk() { # chk <name> [args]; output in $work/<name>.log
	name=$1
	shift
	LOG="$work/$name.log"
	: >"$LOG"
	export LOG
	PATH="$work/bin:$PATH" sh "$repo/deploy/leapswitch/scripts/check-disk.sh" "$@" </dev/null >>"$LOG" 2>&1
	rc=$?
}
FAKE_PCT=79 chk disk79
[ "$rc" = 0 ] && lacks "$work/disk79.log" "send_job_failure_alert" "79% used -> no alert"
FAKE_PCT=80 chk disk80
has "$work/disk80.log" "send_job_failure_alert.py disk-usage 80" "80% used -> alert with the percent as the code"
FAKE_PCT=93 chk disk93 90
has "$work/disk93.log" "disk-usage 93" "custom threshold 90, 93% used -> alert"
FAKE_PCT=85 chk disk85 90
lacks "$work/disk85.log" "send_job_failure_alert" "custom threshold 90, 85% used -> no alert"

# 10. warning email (run-job.sh)
job() {
	LOG="$work/$1.log"
	: >"$LOG"
	export LOG
	mkdir -p "$work/locks"
	UNIFOLIO_LOCK_DIR="$work/locks" PATH="$work/bin:$PATH" sh "$repo/deploy/leapswitch/scripts/run-job.sh" filings-book-value scripts/jobs/refresh_filings_book_value.py >>"$LOG" 2>&1
	rc=$?
}
FAKE_JOB_OUT="all fine" job cleanrun
lacks "$work/cleanrun.log" "send_job_failure_alert" "clean run -> no email"
FAKE_JOB_OUT="WARNING:app.services.analytics.filings_book_value:FILINGS_BOOK_VALUE_ALERT many_stocks_skipped skipped=9" job alertrun
has "$work/alertrun.log" "send_job_failure_alert.py filings-book-value ATTENTION" "run with a job-level _ALERT line -> one ATTENTION email"
has "$work/alertrun.log.stdin" "FILINGS_BOOK_VALUE_ALERT many_stocks_skipped" "the alert line is in the email body"
FAKE_JOB_OUT="SOURCE_MOVED source=nse from=a to=b" job movedrun
has "$work/movedrun.log" "ATTENTION" "SOURCE_MOVED line -> ATTENTION email"
FAKE_JOB_OUT="BENCHMARK_ALERT TBILL_SERIES_STALE days=11 series=tbill_91d Source: RBI" job tbillstale
has "$work/tbillstale.log" "ATTENTION" "stale T-bill series -> ATTENTION email"
has "$work/tbillstale.log.stdin" "TBILL_SERIES_STALE days=11" "T-bill age included in email"
FAKE_JOB_OUT="boom" FAKE_JOB_RC=1 job failrun
has "$work/failrun.log" "send_job_failure_alert.py filings-book-value 1" "failed run -> failure email"
lacks "$work/failrun.log" "ATTENTION" "failed run -> no second email"
[ "$rc" = 1 ] && ok "failed job keeps its exit code" || bad "failed job exit code"
FAKE_JOB_OUT="$(printf 'NOTIFICATION_ALERT failed=2\nANALYTICS_RECOMPUTE_ALERT failed_households=1')" job tworun
[ "$(grep -c 'send_job_failure_alert' "$work/tworun.log")" = 1 ] && ok "two alert lines -> still one email" || bad "one email"
FAKE_JOB_OUT="ordinary output
NOTIFICATION_ALERT $(printf '%0500d' 0)
$(seq 1 60 | sed 's/.*/BENCHMARK_ALERT index=x reason=fetch_failed/')" job cappedrun
lacks "$work/cappedrun.log.stdin" "ordinary output" "attention input has matching lines only"
[ "$(wc -l <"$work/cappedrun.log.stdin")" -eq 50 ] && ok "attention input capped at 50 lines" || bad "attention line cap"
[ "$(awk 'length > 400 {n++} END {print n+0}' "$work/cappedrun.log.stdin")" -eq 0 ] && ok "attention lines capped at 400 characters" || bad "attention character cap"
FAKE_JOB_OUT="NOTIFICATION_ALERT failed=1" FAKE_MAIL_RC=1 job mailfail
[ "$rc" = 0 ] && ok "attention send failure keeps job exit zero" || bad "attention changes job exit"

# 10b. routine per-item lines do not email; the job-level lines of the same families still do
for line in \
	"WARNING:app.services.analytics.stock_fundamentals_client:STOCK_FUNDAMENTALS_ALERT pb_unavailable isin=INE000000000" \
	"WARNING:x:PORTFOLIO_DISCLOSURE_ALERT amc=ICICI Prudential Mutual Fund reason=manual_upload_pending detail=waiting=3" \
	"WARNING:x:PORTFOLIO_DISCLOSURE_ALERT kind=market_cap period=2026-06 reason=unverified_period" \
	"SOURCE_CHECK_ALERT source=amfi reason=moved" \
	"MISSED_RUN_EMAIL_ALERT send_failed error=RuntimeError recorded=3" \
	"SOMETHING_NEW_ALERT x"; do
	FAKE_JOB_OUT="$line" job routine
	lacks "$work/routine.log" "send_job_failure_alert" "no email for: $line"
done
for line in \
	"WARNING:x:STOCK_FUNDAMENTALS_ALERT stock_refresh_incomplete" \
	"WARNING:x:STOCK_FUNDAMENTALS_ALERT bse_file_unusable reason=HTTPError" \
	"ERROR:x:STOCK_FUNDAMENTALS_ALERT index_refresh_failed" \
	"WARNING:x:PORTFOLIO_DISCLOSURE_ALERT amc=ALL reason=manual_upload_pending detail=HDFC=2" \
	"WARNING:x:PORTFOLIO_DISCLOSURE_ALERT amc=ALL reason=monthly_zero_batch_summary detail=a" \
	"WARNING:x:SOURCE_CHECK_ALERT mail_failed error=ClientError" \
	"WARNING:x:FUND_MANAGER_ALERT amc=HDFC Mutual Fund reason=blocked detail=403" \
	"NOTIFICATION_ALERT failed=4" \
	"ANALYTICS_RECOMPUTE_ALERT failed_households=2" \
	"WARNING:x:NSE_SYMBOL_FILL_ALERT fetch_failed HTTPError" \
	"SEBI_REGISTER_SHORT_ALERT kind=ia count=1 last=900" \
	"DIRECTORY_CHANGED_ALERT count=3" \
	"SOURCE_EMPTY_ALERT source=amfi_directory"; do
	FAKE_JOB_OUT="$line" job joblevel
	has "$work/joblevel.log" "ATTENTION" "email for: $line"
done

echo
echo "$pass passed, $fail failed"
[ "$fail" = 0 ]
