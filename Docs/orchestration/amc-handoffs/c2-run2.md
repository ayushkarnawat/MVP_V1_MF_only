# Handoff c2-run2: Time limits per job, digest to the whole list

**Worker:** Codex (back end only). **Folder:** `C:\Users\Dell\lanes\unifolio-amc-c2`. **Branch:** `batch/amc-r2-c2` (new branch, same folder). **Base:** c2-run1, merged and committed by Claude.
**Rules, in this order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md` (wins where they differ), `Docs/orchestration/2026-12-22-amc-common-rules-codex.md` (wins over both).
**Task text:** `Docs/superpowers/plans/2026-12-22-amc-pipelines-backend-plan.md`, only `### Task R2-4`. Do not read the rest of the plan or the artifact. Skip the commit step.

**Checked by Claude, so you need not look it up**
- This branch belongs to Release 2 and is not deployed with Release 1.
- `run-job.sh` runs `docker compose run --rm -T backend python "$@"`. Only that one line gets the limit; the three helper runs (record start, record end, alert) stay as they are.
- `run-job.sh` changes into `deploy/leapswitch` first, so the file is `./scripts/job-minutes.txt`.
- Some catalogue jobs are not Python scripts started by `run-job.sh` (backup, host stats). List only jobs whose crontab line uses `$RUN`.
- The script is POSIX `sh`, not bash. Keep `status=$?` directly after the command.
- `send_digest` uses `owner_emails(db)`; replace it with `",".join(alert_recipients(db))`. `alert_recipients` calls `owner_emails`, so import inside the function if a circular import appears.

- `sh` works in your sandbox: write the shell tests like those in `test_run_job_attention_pattern.py`.
- `test_degraded.py` runs without `OPS_ALERT_EMAIL`, so its owners-only expectations stay as they are.

**Neighbouring tests to run:** the three named files and `tests/test_deployment_config.py`.
**Most important to get right:** a job that finishes in time behaves exactly as today, with the same output, recording and exit code.
