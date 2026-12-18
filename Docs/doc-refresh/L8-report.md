# Lane L8 report: operations, testing, deferred features, session state, agent docs

Date: 2026-12-18. Code truth: `36a7d8f1` (`qa-fixes-rc2`), Alembic 0099.

## Files created or changed
| File | Change |
|---|---|
| `deploy/leapswitch/README.md` | Rewritten from code-truth `deploy/`: four Caddy site blocks, compose services, script table, VM layout, deploy/migration facts, AWS labelled historical |
| `Docs/Operations-and-Deployment.md` | NEW: environments, hosts/DNS, compose, deploy flow, migrations, secrets (names), cron and monitoring, backups/DR, e-mail/storage, runbook index, tag convention and full tag table with Alembic heads, open ops items |
| `Docs/Testing-Strategy.md` | NEW: pytest layout and markers, Postgres-only tests, synthetic CAS gates and harness, vitest, guard tests, fidelity/look gate, QA process, known gaps, run commands |
| `DEFERRED_FEATURES.md` | Restructured: new section A (current deferred list, priority order), B (built since), C (archive of original notes, based on the newer code-truth copy which had the 11 Dec Gold/RE section) |
| `session.md` | Fully replaced with the 2026-12-18 snapshot (the old file was a stack of stale sessions, top section dated 16 Dec) |
| `Docs/agents/domain.md`, `Docs/agents/issue-tracker.md` | Status headers, read-order updated to the registry, branch/release note |
| `AWS Readiness/*.md` (4), `Docs/2026-09-19-cas-s3-postmark-secrets-infra.md`, `Docs/2026-09-29-aws-staging-cost-analysis-and-reduction-plan.md` | Status: Historical header only |
| `infra/**` | No README exists, nothing changed |

## Code-vs-doc conflicts found
- This worktree's `deploy/leapswitch/README.md` described only two Caddy blocks, no admin site, "11 EventBridge jobs", and a `deploy.sh` flow older than the disk guard; the code now has ~47 cron jobs, `admin.unifolio.in`, the worker sharing the backend image.
- `deploy.sh`'s own comment says migrations are applied "before this deploy step", but the script never runs Alembic; migrations are a manual step in every guide. Documented as such.
- This worktree's `DEFERRED_FEATURES.md` was older than code-truth's (missing the 11 Dec GRE gaps); used code-truth's. Several items there are stale against code: capital gains, PDF export, cap-wise/overlap/look-through, scenario simulator, Scorer V2, Gold/RE snooze, Add Member, deploy hardening H1 to H4, ADR-006 cron (all now built or replaced).
- `AGENTS.md` (not my file) still says the stack is "AWS RDS, ECS Express Mode, EventBridge" and lists placeholder "Setup commands"; code shows LeapSwitch VM, Caddy, cron. `CLAUDE.md` Session State section is a long stack of dated paragraphs, latest entry 8 Dec and an Oct 2026 AWS description; it should be reduced to a pointer to `session.md`. Needs the owner's lane/agent.
- `CLAUDE.md`/`AGENTS.md` read-order cites `/Docs/Database-Schema-Unifolio.md` etc.; real paths are `Docs/PRDs/...`.
- `.github/workflows/ci.yml` `backend-postgres` sets no `TEST_DATABASE_URL`, so the Postgres-only tests skip in CI.
- `Docs/orchestration/leapswitch-staging-plan` still says worker 5 GB / 5 slots in places; compose has 3 GB / 3 slots (16 Oct 2026 change). Comments in `check-memory.sh` also say 5 GB. Not edited (orchestration is append-only).

## Could not verify
- Whether a live MF Central client call is wired (flag, quota, admin page, mocks exist).
- Whether any AWS resource still exists or runs; whether Route 53 still holds the zone.
- Whether Vault/CAS storage on staging uses the bucket or `local`.
- Outcome of the 10 Nov and later fund-manager monthly runs; whether the real exports pass on staging after rc2 (QA round 3 Part B pending); a deploy record for `qa-fixes-rc2` is not in the repo.
- Restore-test outcome (Phase 6 of the staging plan) and RTO.
- Exact meaning of tags `xr-rc`, `qa-rc`, `qa4-rc`, `qa5-rc` (described from the deploy record name; per-tag split not re-derived).
- Production host names: none exist.
- Several Gold/RE gap items in `DEFERRED_FEATURES.md` A3 #26 were carried from the 11 Dec list with only the snooze item re-checked.

## Open questions for the owner
1. Should CI pass `TEST_DATABASE_URL` and gain a front-end job?
2. Is AWS staging fully decommissioned? (Affects the Historical labels and cost.)
3. Confirm the 10 Nov+ fund-manager run results and the long-term access decision.
4. Should old estimated Chain gold costs be recomputed?

## Stale items noticed outside my files
- `CLAUDE.md` Session State (see above) and `AGENTS.md` stack/setup lines.
- `Docs/orchestration/2026-11-19-combined-qa-checklist.md` Debt and Scorer sections were placeholders as of 4 Dec; not re-checked.
- Repo root `scripts/staging-state.sh` and `clean-staging-db.sh` belong to the AWS path; no header (not in my list).
- `backend/unifolio_dev.db` is checked into the code-truth tree listing (a dev SQLite file); confirm it is ignored by git.
