# CLAUDE.md — Unifolio (MF MVP)

## What this project is

Unifolio is a mutual fund portfolio tracking and wealth-management platform for the
Indian market — a genuinely superior, free-core alternative to Mprofit. This build
covers the MF-only MVP: CAS import, onboarding, a main holdings dashboard, and an
analytics dashboard.

Setup commands, doc read-order, non-negotiables, and architecture: see `AGENTS.md` —
that file is the single source of truth for both Claude Code and Codex, read it first,
every session, before this one. Don't re-add any of that content here; edit `AGENTS.md`
and let this file point to it, so nothing drifts out of sync between agents.

## Working style

- Ask before assuming on anything the docs mark as an open question or "needs your
  input" — check `/Docs` for unresolved items before guessing.
- When a PRD, ADR, or the schema seems to conflict with what you're about to build, stop
  and say so — don't silently resolve the conflict in either direction.
- Explain non-obvious decisions inline as code comments where the *why* isn't in the
  docs (e.g., a specific edge case handled a specific way) — don't restate what's already
  in `/Docs`.

## Skill Observation

At the start of any task-oriented session — any interaction where you will
use tools and produce deliverables — invoke the task-observer skill before
beginning work. This ensures skill improvement opportunities are captured
throughout the session.

When loading any skill, check the observation log for OPEN observations
tagged to that skill. Apply their insights to the current work, even if
the skill file hasn't been updated yet. This enables immediate application
of observations before they're permanently integrated during the weekly
review.

## Model Orchestration

When delegating non-trivial implementation, refactor, boilerplate, or
research/lookup work — or dispatching parallelizable independent
subtasks that would otherwise mean multiple Claude subagents — invoke
the model-orchestration skill first. It governs the Claude
(orchestrator) / Codex (default worker) split, the mandatory per-task
handoff doc, and the mandatory adversarial-review gate before any
Codex-implemented change is considered done. Full design:
`Docs/superpowers/specs/2026-08-12-model-orchestration-skill-design.md`.

## Agent skills

### Issue tracker

GitHub Issues on `ayushkarnawat/MVP_V1_MF_only`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Domain docs

Not the generic `CONTEXT.md`/`docs/adr/` layout — points at this repo's existing `/Docs`
system (schema, TDD, ADRs, PRDs, dated specs under `Docs/superpowers/`, `session.md`)
instead. See `docs/agents/domain.md`.

## Session State

*(Updated 2026-11-18. This section is a one-line current-status pointer, not a log —
do not append session narrative here again. Full current status: `session.md` at repo
root, overwritten each session. Full permanent history: `log.md` (append-only, never
trimmed), `backend.md`/`database.md` (backend/schema changes only), `decisions.md`
(product/technical decisions). Full per-task Codex-delegation history:
`Docs/orchestration/delegation-log.md`. Deferred/not-yet-built features:
`DEFERRED_FEATURES.md`.)*

**Latest (2026-12-11):** the Gold and Real Estate build is complete and review-frozen on local branch `batch/gre` (Alembic 0096, tag `gre-rc` to come, never pushed, nothing deployed); third Opus review and the staging deploy wait. Read `session.md` and `Docs/orchestration/2026-12-10-gre-lane-board.md`; staging guide draft `Docs/orchestration/2026-12-11-staging-deploy-guide-gre.md`.

**Latest (2026-12-08, evening, account switch):** read `Docs/orchestration/2026-12-08-explore-orchestrator-handoff-5.md` first (after handoffs 3 and 4): all Antigravity cards are merged into `batch/x4`, Codex review findings are listed unverified, H3-RT3 red tests wait to be merged, integration wiring and the "as of" scan decision are next.

**Latest (2026-12-08, Explore build):** read `Docs/orchestration/2026-12-08-explore-orchestrator-handoff-3.md` after the 7 Dec handoff: it holds the state after J2, the X1 cards, the X0-to-X4 merge chain, the six finished Codex lanes to review, and the next dispatches.

**Latest (2026-12-07, Explore build, orchestrator moved to a second Claude account):** read `Docs/orchestration/2026-12-07-explore-orchestrator-handoff-new-account.md` first: it holds the lane map, status of every task, the standing owner rules and the ordered "Do next" list. X1 front-end cards 15, 17, 19 and the X2 and X3 backend lanes are merged; J2 fixes, X1-18/20/21 builds and the X3-7 and X4 handoffs are in flight or still to write; nothing is deployed.

**Latest (2026-12-04):** **The MF new features release is on staging** (tag `mf-rc` = `35da28c884027f082fe28af05de0ff69f9d2e971`, Alembic 0069, all on the LeapSwitch VM behind `ls-redesign.unifolio.in`; new admin site `admin.unifolio.in`; Vault bucket on LeapSwitch storage; first admin Owner created). Open: the owner publishes the Vault consent text, six Postgres-only test failures to fix, the one QA round after Debt Explorer and Scorer. Record `Docs/orchestration/2026-12-04-staging-deploy-record-mf-release.md`; detail `session.md`.

**Earlier (2026-11-24):** **M3 is on staging** (tag `m3-rc` = `9f776a34`); **M4 (Batch I PDF export + Batch H part 2 floating checklist) is built, security-reviewed and frozen** (tag `m4-rc` = `355cc8a1f117210f3ec2a73a06e0ee33dac54951`, pushed; Alembic stays 0054; two new required settings `EXPORT_PASS_SECRET` and `EXPORT_API_ORIGIN`) and the manager's Claude is running its staging deploy from `Docs/orchestration/2026-11-24-staging-deploy-guide-m4.md` (the pipeline has never run end to end outside tests: step 9 is its first real check). Next: the manager's deploy record, the owner's real export, the one combined QA round (`Docs/orchestration/2026-11-19-combined-qa-checklist.md`, M1 to M4 written) and the M3-plus-M4 stakeholder message (draft `2026-11-24-m3-m4-stakeholder-message-draft.md`, send only after M4 passes). Detail: `session.md`.

**Earlier (2026-11-23):** orchestration moved to a second Claude account (same strategy: Claude orchestrates, Codex backend, Gemini in Antigravity frontend). Handoff: `Docs/orchestration/2026-11-23-orchestrator-handoff-new-claude-account.md`; M3 lane plan `Docs/orchestration/2026-11-20-m3-lane-plan.md`.

**Earlier (2026-11-20, late):** **M2 is complete on staging**: part 2 (Batch D: benchmark checklist and legend, the graph on the Mutual Funds Overview, the day's-change pop-up) is deployed (tag `m2b-rc` = `a4a948cb`; Alembic stays 0054; record `Docs/orchestration/2026-11-20-staging-deploy-record-m2b.md`). The owner sends one combined M2 stakeholder message (draft `Docs/orchestration/2026-11-20-m2-stakeholder-message-draft.md`). Next: M3 (Batches K, F, E).

**Earlier (2026-11-20):** **M2 part 1 is DEPLOYED to staging** (tag `m2-rc` = `f1f7e5d4` on `leapswitch-redesign`; Alembic stays 0054; Batch A's approved number fixes, D-2, D-3, D-8 and the tutorial pop-up; stored results rebuilt after a one-off price job). Guide `Docs/orchestration/2026-11-20-staging-deploy-guide-m2.md`, record `2026-11-20-staging-deploy-record-m2.md`. M2 part 2 (the rest of Batch D: D-4 to D-7, D-9 to D-14) is next: D-4 and D-9 handoffs wait for Codex; detail in `session.md`.

**Earlier (2026-11-19):** **M1 is DEPLOYED to staging** (`ls-redesign.unifolio.in`, tag `m1-rc` = `75c3ef23` on `leapswitch-redesign`, pushed; Batch B sign-up and sign-in, Batch C holdings hygiene, the Batch L audit script; Alembic **0054** on the VM; `AUTH_GUARD_SECRET` set; the guard's cleanup cron line installed; stored results rebuilt). Run from `Docs/orchestration/2026-11-18-staging-deploy-guide-m1.md`; record and honest list of what differed: `Docs/orchestration/2026-11-19-staging-deploy-record-m1.md`. Open: the owner's private-window checks of step 9 and the old link's sign-in with a real code, the first Batch L run, M2 (waits for the owner's Batch A fix review), Codex RK-3 triage and CA-3; detail in `session.md`.

**Earlier (2026-11-18):** the 17 Nov release program (waves 1 to 5, milestones M1 to M4, then one QA round and production; plans in `Docs/superpowers/plans/2026-11-17-batch-*.md`, map in `Docs/orchestration/2026-11-17-wave-0-handoff-for-managers-claude.md`) is under way: wave 1 lanes set up on `batch/b-journey`, `batch/c-hygiene`, `batch/a-numbers`, `batch/l-audit` (worktrees `D:\unifolio-<lane>`), first Codex handoff written (B-1 and B-3), nothing built or deployed. The workbooks are the design; the colour palette PDF is the colour source (`Docs/orchestration/2026-11-18-palette-reference-for-workers.md`). Detail: `session.md`'s top section and `Docs/orchestration/2026-11-18-wave-1-lane-plan.md`.

**⚠ PRIORITY 1 — status not confirmed since the 10 Nov 2026 06:00 IST run date passed (outcome of that `fund-managers-monthly` run is not recorded in this checkout; ask the owner before calling it open or closed):** fund-manager factsheet access gaps. 10 fund houses (689 live funds) need a monthly hand import and 5 (33 funds) have no factsheet; no alert exists for a skipped month; AWS-blocking of the 40 "automatic" ones is only partly answered (the 28 Oct run from the LeapSwitch VM processed 34 of 40; HDFC 403 and JM 406 still blocked); HDFC's passive file is untested; the long-term fix (ask AMCs / license vendor data) is undecided. **When asked what's left, start here:** `DEFERRED_FEATURES.md`'s top section (to-do list in order) and `Docs/orchestration/subproject1-execution/a04-factsheet-access-gaps.html`.

**Latest (2026-11-03, evening):** the 13 change requests release (Runs 1 to 7, Head of Family with contact-change safeguard, 79-index benchmark registry, 60 percent valuation rule, book value from NSE filings) is **DEPLOYED to staging** from `release/change-requests` (pushed to origin; worktree `D:/unifolio-release`; commit `0dfd1261`; Alembic head 0052 on the VM; `FRONTEND_BASE_URL` is now `https://ls-redesign.unifolio.in`). `leapswitch-redesign` is frozen shared history; UI round 2 continues on `ui-round-2` and merges the release in (`Docs/orchestration/2026-11-03-prompt-for-ui-round-2-after-release.md`). Open: the manual QA (`2026-11-03-manual-qa-checklist.md`), the CA Excel, the owner's O6 and O7 confirmation, the ten hand-import houses, Priority 1 (10 Nov). Evidence and the honest list of slips: `Docs/orchestration/2026-11-03-staging-deploy-record-change-requests.md`; open items: `2026-11-03-post-staging-work.md`; detail: `session.md`, ADR-007, `decisions.md` 3 Nov.

**Latest (2026-11-04, evening):** the auth visual fidelity pass (sign-up and log-in redesign matched to the owner's PDFs, one-viewport fit at 1280x600 and larger, sharper sketches, the designer's own person drawing as a transparent PNG, Performance card declutter, `%` instead of `pts` on the category card and the Home chip) is **merged into `leapswitch-redesign` (`b782be23`) and DEPLOYED to staging, front end only** (no migration; Alembic head stays 0053). Record: `Docs/orchestration/2026-11-04-staging-deploy-record-visual-fix.md`; gate table with the honest differences: `Docs/orchestration/auth-visual-fix/visual-gate.md`. Open: the owner's sign-off, and sign-up 2 to 6 and the log-in code screens checked live with a real code.

**Latest (2026-11-04):** UI round 2 (the UI changes and the six life goals) is built on `ui-round-2` and tagged `ui-s0-done` to `ui-s6-done`; Alembic head is **0053** on that branch (staging still runs `release/change-requests` at 0052). The documentation update (task D.1) is done. Nothing is deployed: the final merge into `leapswitch-redesign` and the staging deploy (`Docs/orchestration/2026-11-04-staging-deploy-guide-ui-round-2.md`, drafted) wait for the owner's explicit go. Parked owner decision: the opening-cost convention for a partly sold opening lot (3 of 88 synthetic gate runs fail, older than this round; `Docs/investigations/2026-11-03-p20-opening-cost-convention-gate-failure.md`). Detail: `session.md`'s top section.

**Latest (2026-10-29):** UI redesign, the Individual Fund release is fully merged into `leapswitch-redesign` (IF-C PR #32, IF-D Overlap tab PR #33, IF-E fund-name links PR #34, BE1 optional `scheme_id` on ledger entries PR #35; Alembic head stays 0046, no migration). Not yet run on staging: the manager runs `Docs/orchestration/2026-10-29-staging-deploy-guide-individual-fund.md` through the manager's own Claude. Owner decisions OD1 to OD4 are in `decisions.md` (the whole-release review was skipped, a recorded risk). Open: that staging run, the 35% vs 18% overlap check on real data, Holdings XIRR B12 / CAL1 B11 sign-offs, IF-E2, optional backend asks, housekeeping deletions awaiting the owner's word. Detail: `session.md`; next orchestrator: `Docs/orchestration/2026-10-29-orchestrator-handoff-7.md`; register C170 to C183, L21 to L23.

**Latest (2026-10-20):** Chandra Tripathi fix (opening-cost guard + XIRR opening-balance disclaimer, backend and frontend) is built and open as PR #8 into `feat/leapswitch-staging`, awaiting manager review; merge only on the user's word. Real-file gate run on `chandra.pdf` 2026-10-20: both fixes confirmed (invested gap 1,082,539 -> 0.91; disclaimer fires for both members). Open: refresh the harness's stale -5.59% drift baseline so the gate can print PASS. Detail: `session.md`'s top section and the Root Cause B plan's "Implementation record".

**Latest (2026-10-16):** LeapSwitch/CloudPe staging migration (`feat/leapswitch-staging`, separate track from the sub-project work below) — Phases 4 and 5 done: app live and healthy at `ls-staging.unifolio.in`/`ls-staging-api.unifolio.in`, all 18 reference/platform tables copied from AWS staging including a corrected full `nav_history` (21.9M rows, 2006–2026), cron schedule installed as root's crontab and live-fire verified (a real test job fired exactly at its scheduled minute, not just `systemctl status`), `deploy/leapswitch/scripts/clean-db.sh` built and tested, DB wiped clean for multi-user testing. A CloudPe-specific gotcha worth knowing before debugging VM access again: an SSH timeout (not "refused") with HTTPS still working is a CloudPe dashboard Security Group IP-allowlist issue, not a VM problem — full diagnosis/fix in the plan doc's new "Troubleshooting" section. Phase 6 (Test) started: ran `fund-managers-monthly`/`portfolio-disclosures-daily`/`stock-fundamentals-daily` from the VM's Indian IP as evidence for the Priority 1 factsheet question above — **inconclusive**, since both jobs only test AMCs already marked automatic in the registry, never touching the 10 AMCs (ICICI, Kotak, HDFC, Axis, Bandhan, Invesco, WhiteOak, ITI, JM Financial, Trust) Priority 1 actually needs answered; a quick curl of those 10 URLs found HDFC/ICICI still blocked the same way as AWS but Bandhan/JM Financial/Axis/Kotak now answering 200/301 — promising, not proof, needs the real resolver code re-run from this IP. AWS restored to its prior state throughout (bastion stopped, nothing else touched). Next: finish Phase 6 (browser-driven signup/upload/analytics checks, restore test, Sub-project 2 QA Part 2). Full detail: `Docs/orchestration/leapswitch-staging-plan.html`.

**Previous (2026-10-10):** Sub-project 1 (A14, A12, A09, A04, A11) built, reviewed and committed; A04 close-out done; real-life synthetic CAS set in the repo (`Docs/CAS Files/synthetic/pdfs/`); A11 close-out done (migration 0038; local backfill + all scenarios computed and checked), next the final Opus review, then staging with `Docs/orchestration/2026-10-10-staging-deploy-guide-subproject-1.md`. Exact next steps: `session.md`.

**Previous (2026-10-08):** Analytics speed fix + stamp duty deployed to staging; blank-AMFI-plan fix deployed; Phase 7 Task 3 (Import Review screen removed) built and reviewed, uncommitted. Next: user reviews the PRD-01 v1.6 diff, commits, then staging (Task 6). Status: `session.md`.

**Previous (2026-10-07):** staging bastion `InsufficientInstanceCapacity` (AZ-wide `t4g`-family
shortage in `ap-south-1a`, confirmed via CloudTrail) fixed by moving the bastion to
`ap-south-1b`; nano→micro alone hadn't fixed it. A 9PM-only stop schedule for the bastion
(no auto-start) was bundled into the same targeted apply. Committed (5 infra files). Still
open: whether to proceed with the separate `scheme_master_daily`/SNS deploy — see
`session.md`'s 2026-10-07 section.

**Previous (2026-10-06):** CAS import fixes Phases 1–6 and Phase 7 prep built and independently reviewed (uncommitted, not deployed); the local gate passed (46 synthetic scenarios × normal/mfapi-blocked + 2 real CAMS statements: every fund matches, zero review items). The Import Review screen stays until after staging (user decision). Left: staging wipe/deploy/scheme-master load, a real KFintech statement and the C1–C14 checklist, then the review-screen removal — see `session.md`'s 2026-10-06 section.

**Previous (2026-10-01):** AWS staging cost-reduction (Scenario A,
`Docs/2026-09-29-aws-staging-cost-analysis-and-reduction-plan.md`) applied and verified
healthy: ECS backend task memory 2048→1024MB, ECR keep-last-10-tagged lifecycle rule, 6
EventBridge night-stop schedules (RDS/backend/`fck-nat` stop at 9PM, start 5AM IST), an
RDS event subscription + SNS ops-alerts topic (2 email subs, `PendingConfirmation`
pending click-through), and a frontend maintenance banner for the stop window. $91.78/mo
→ $68.46/mo (-25%). Also fixed a pre-existing `terraform.tfvars` gap that would have
silently reverted live SES email delivery back to stub mode on this apply, and a bastion
`associate_public_ip_address` false-positive replace (Terraform/AWS quirk: a stopped
instance always reports no public IP, read as drift; fixed via `lifecycle.ignore_changes`
in `infra/modules/networking/main.tf`, zero actual historical drift per CloudTrail).
Scenario B (RDS `small`→`micro`, a further -$10/mo) explicitly held off per user decision
— see `decisions.md`. Full narrative: `log.md`'s 2026-10-01 (cont'd) entry.

**Previous (2026-10-01, consent/onboarding/profile session, merged from a parallel
branch push):** consent, onboarding and profile changes committed on `feat/enhanced-ui`
(no new secret or Terraform change needed; deploy guide:
`Docs/orchestration/2026-10-01-consent-release-deploy-guide.md`) — onboarding privacy
screen removed with name saved at the name step, "All of it." goal shortcut, name/PAN
sourced from the CAS with relationship-only unlock, append-only consent records
(migrations `0021`/`0022`) gating sign-up/upload/CAMS/reactivate, and a 5-section Profile
restructure. Not yet independently re-verified by this doc's author — see `session.md`'s
equivalent section for the open items (`functional_postgres` not run, no browser visual
QA) carried over from that session.

**Previous (2026-10-01, earlier session):** no code changes — DB-access tooling and
investigation only. Staging RDS access via SSM-tunnel + `psql`/DBeaver was set up and
used to repeatedly wipe all user-domain data (reference/platform tables untouched) for
stakeholder-facing fresh-signup rounds; that wipe is now a self-serve script,
`scripts/clean-staging-db.sh`, so this no longer needs a live session each time. A real,
unfixed frontend bug was found: `FamilyImportFlow.tsx`'s confirm handler never checks for
the `member_mismatch` 409 code and has no override-retry UI (unlike `ImportFlow.tsx`,
which does) — every family member's first-ever CAS import after a DB wipe hits a dead
end with no way to proceed. Not yet fixed — see "Still open" below. Also progressed the
10-year CAS statement value-discrepancy investigation: confirmed via grep that no
Unifolio code branches on statement year-span, narrowed the likely cause to the
third-party `casparser` library's page/fund-boundary detection, and wrote a handoff doc,
`Docs/investigations/2026-10-01-cas-10-year-parsing-discrepancy-handoff.md`, so this can
be picked up in a dedicated session with a real test file.

**Previous (2026-09-30):** staging QA fixes (auth sign-up/login checks, multi-select goal, ribbon auto-confirm, L3 popup, duplicate-member fixes, statement period) — confirmed committed (`c404c2f`/`1ace61c`/`3541ef4`/`1cf9f35`/`d52bab6`). CAS member detection (2026-09-29) is also committed.

**Previous (2026-09-24):** CAS import PAN check moved from Confirm-time to upload-time
(`pan_claims.py` replaces `attribution.py`; migration `0016`) — fixes every first import
on a fresh account failing to match a family member. Fully committed
(`11f7dfc`/`b8d88a8`/`b8901e4`/`bdfa2ba`), not uncommitted as this section previously
(incorrectly) said. Full detail: `session.md`'s "Latest" section.

**2026-09-15 → 2026-09-24, previously undocumented in any doc, backfilled this pass:**
real email-OTP delivery went live (Postmark first, then fully replaced by Amazon SES —
Postmark removed entirely, not kept dormant); ADR-004 reopened 2026-09-18 — PAN is now
persisted encrypted per household member and the raw CAS PDF is retained 30 days,
superseding the original "no PAN, ever" decision; cross-account PAN conflicts surface as
a UI popup instead of a silent freeze; a phone-gate collision bug fixed (distinct from
the still-open phone-OTP item below). Full detail: `session.md`'s "previously
undocumented gap" section, `log.md`'s dated entries, `decisions.md`.

**Still open (detail in `session.md`'s "Still open" section):** a dead
`HoldingsTable.tsx` field reference; a non-index-seek-bounded SQLite scan in
`category_ranking.py` (Postgres has been live in staging since 2026-09-09 — worth
revisiting now, not just a hypothetical future follow-up); an ARIA IDREF gap on the SIP
tab switcher (accepted documented limitation); the backend API domain naming decision
(§19/§22 Phase 5). (2026-10-06: the `FamilyImportFlow.tsx` `member_mismatch` item is
moot — the component was removed in `0fbafe5`; the 10-year CAS value discrepancy is
root-caused and fixed by the CAS import fixes.) (The phone-OTP "unknown number silently
creates an account" item is fixed by the 2026-09-30 staging QA fixes, pending their
staging deploy; see session.md item 9.)

**Resolved, dropped from this list:**
- **2026-10-01**: ADR-006's EventBridge Scheduler + ECS Fargate Terraform was listed here
  as "not yet picked up" — stale. Confirmed live via `aws scheduler list-schedules`: all 7
  batch-job schedules (daily NAV/benchmark, monthly TER, quarterly AAUM, daily account-
  deletion/analytics-recompute/CAS-file-expiry) are `ENABLED` in AWS, applied in an earlier
  session than this doc previously reflected.
- **2026-09-24**: the PAN-attribution-timing bug and the "still uncommitted" tracking
  gap — see "Latest" above.
- **2026-09-18**: the ADR-004 "no PAN persistence" constraint — superseded by design, see
  above.
- **2026-09-07**: NAT-approach/region/domain decisions that were blocking Terraform
  Phase 0/1 planning; Phase 0/1 itself started and Phases 1-3 are now live in AWS
  (2026-09-08/09) — see `session.md`.
- **2026-09-02**: the blocking `db.commit()` inside an `async def` freezing the
  single-worker event loop — fixed commit `bb5225f` (2026-08-27): `commit_off_loop`
  routes every reachable `db.commit()` through `asyncio.to_thread` across all 8 affected
  files, with a regression test.

Knowledge graph (`.ua/knowledge-graph.json`) is stale as of commit `35fedd3` — re-run
`/understand` (incremental) before trusting it. This has not been re-run as part of this
documentation pass; still needs doing.


