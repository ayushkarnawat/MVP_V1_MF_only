# Session state: 2027-01-02 (current-state snapshot)

**Status:** Current. **Last verified against code:** 2027-01-02 (`leapswitch-redesign` = tag `mira-rc1`, Alembic head **0111**; staging still runs `lt-sips-rr-rc1`, **0104**).

This file is overwritten each session. It says **where things stand now**, not how we got here. The permanent record is
`log.md` (append-only), `decisions.md` (product and technical decisions), `backend.md` / `database.md` (backend and schema changes),
`Docs/orchestration/delegation-log.md` (per-task worker history) and the dated records in `Docs/orchestration/`.
The earlier session narratives that used to sit in this file (Sept to mid Dec 2026) live in `log.md` and the dated
orchestration records. Read this file, then `CLAUDE.md` and `AGENTS.md`, before re-deriving anything from the code.

## 1. One-paragraph state

The web app is feature complete for the current scope and **deployed to the one staging environment** (LeapSwitch VM,
`ls-redesign.unifolio.in`, admin at `admin.unifolio.in`) at tag **`lt-sips-rr-rc1`** (`27b3e3a5`); the QA round 3 base was `qa-fixes-rc2` (`36a7d8f1dae94b14ff848be238dd5c7fedda85e8`,
deployed by the manager on 18 Dec 2026, no migration in that release; since 21 Dec that code is merged into `leapswitch-redesign`). QA round 3 is under way:
the automated half is done and passed; the owner's 45-minute manual list (M-01 to M-23) is the open gate.
No production environment exists.

**24 Dec 2026, staging:** the three AMC releases (`amc-all-rc1` = `dbb3e70d`, Alembic **0102**) are on staging and checked (the owner's word, 24 Dec; the deploy report is not in the repo).

**28 Dec 2026, staging runs `lt-sips-rr-rc1`** (`27b3e3a5`, Alembic **0104**): load times, stopped SIPs and Rule Radar (the owner's word, and the live files match the tag; the deploy report is not in the repo). **QA round 4:** automated part done, five findings, none from this release's code (`Docs/orchestration/2026-12-28-qa-round4-report.md`); the owner's manual list is done except Rule radar (R-01 to R-12); two issues found (sign-up says "Coming soon" for Gold and Real estate; the PDF's "At a glance" overlaps), **recorded, not to be fixed until the owner says so**. Open: R-01 to R-12 and the manager's server check (`qa-round4/server_check.sql`).

**26 Dec 2026, Rule Radar:** all seven runs merged, two Opus reviews done and fixed (details in `Docs/orchestration/delegation-log.md`). Open: whether the seven regulator pages open from the VM, now step B6 of the guide and no reason to wait (a page that refuses is skipped, and later switched off in `services/reg_watch/sources.py`); by hand on 1 January look at the fund size job in Admin, Jobs; on 4 January add AMFI's large, mid and small cap list (small code change).

**2 Jan 2027, Mira AI: built, not deployed.** All 54 packages are merged, switched off by the flag `mira`. Done: one Opus review of the whole build with its repairs, the security review with its repairs, the complete back-end run on 2 January (16,272 passed in the app, 6,913 in Mira; 43 clock failures pass on a UTC clock, one test cannot pass with Windows paths) and the complete front-end run. **Next: the manager's Claude deploys tag `mira-rc1` with `Docs/orchestration/2027-01-02-staging-deploy-guide-mira.md`** (0104 to 0111, nine cron jobs, three containers that stay stopped). Then testers only.
- **The checker and the language model stay off** until the exam on the server (guide, Part F) meets the marks and the owner says yes. Until then Mira asks back on most free questions: the fixed rules alone answered 197 of 1,000 exam questions, 65.5% of them right.
- **Never run yet:** the Postgres-only tests of Mira (guide, A4), anything against the real language model with the app around it, voice, the app on staging.
- **Open for others:** the lawyer's answers (`mira-lawyer-pack.md`; no customers before that), the owner sends the folder `C:\Users\Dell\mira-data\checker` to the manager.
- State in detail: `Docs/orchestration/2026-12-29-mira-execution-handoff.md`.

## 2. What is built (modules)

Product: a mutual-fund-led wealth platform for Indian households. Stack: React + Vite SPA (plus a separate Admin SPA), FastAPI
monolith, PostgreSQL (SQLite for local dev), Docker Compose on one VM, plain cron for jobs. See `Docs/PRDs/TDD-Unifolio.md`.

| Area | Built | PRD / doc |
|---|---|---|
| Sign-up, sign-in (phone, email, Google), onboarding, consent, auth address guard | Yes (phone OTP still stub) | PRD-02, PRD-05 |
| CAS import (CAMS and KFintech PDFs), PAN-based member detection, opening balances, MF Central route behind a flag | Yes | PRD-01 |
| Holdings dashboard, Mutual Funds pages, individual fund page | Yes | PRD-03, PRD-06 |
| Analytics (returns, XIRR, risk, allocation, look-through, overlap, benchmarks, scenarios) | Yes | PRD-04 |
| Fund Scorer V2 (monthly; V1 retired) | Yes | PRD-11 |
| Gold (physical, SGB, funds; rate engine) and Real Estate (valuation rules, loans, reminders) | Yes | PRD-07, PRD-08 |
| Explore (search, lists, screener, compare, watchlist, fit) and Debt Explorer | Yes | PRD-09, PRD-10 |
| Vault (documents, consent, withdrawal), Tax (gains, rules admin), Journal | Yes | PRD-12, 13, 14 |
| Admin console (jobs, today, quality, sources, users, audit, tax rules, scorer review, settings) | Yes | PRD-15 |
| PDF export and reports (headless Chromium, signed read-only pass, run in background) | Yes | PRD-16 |
| Reminders, notifications, folio health, contacts | Yes | PRD-17 |
| Home, net worth, navigation shell, profile and household (Head of Family change), planning (scenarios, what-if) | Yes | PRD-18 to PRD-21 |
| Responsive/mobile web layer (`frontend/src/mobile`) | Yes (web only) | `Docs/Frontend-Architecture.md` |

Not built: see `DEFERRED_FEATURES.md` section A (SMS provider, GA4, Connected Accounts, final legal texts, production environment, and more).

## 3. Code and release state

- **Code truth:** branch `leapswitch-redesign` (the one working line). Tag `lt-sips-rr-rc1` = `27b3e3a5` (26 Dec 2026) is what staging runs, Alembic **0104**; the branch head is also **0104** (only docs added since the tag).
  Before it: `amc-all-rc1` = `dbb3e70d` (0102), `qa3-rc1` = `305578e4` (0100).
  Earlier in the QA round: `qa-fixes-rc1` = `8492aff0` (migrations 0098 admin reminders, 0099 Maharashtra stamp-duty rule source), `staging-rc8` = `f2dde553` (0097).
- **Branch clean-up (21 Dec 2026, owner approved):** `release/qa-fixes-2` was merged into `leapswitch-redesign` (merge `f2fd9624`; only docs conflicted; the app code, front end and migrations are byte-identical to `qa-fixes-rc2`), then deleted. GitHub now has exactly five branches: `leapswitch-redesign` (working line, LeapSwitch VM), `feat/enhanced-ui` (AWS staging, frozen), `feat/leapswitch-staging` (old `ls-staging` link, frozen), `main` and `production` (unchanged since 26 Sep; not moved until the AWS move). Thirteen merged branches deleted on GitHub (unique files from `ui-round-2` and `batch/mf-m0` were first copied in, `94fd353a`); all local lane branches, all extra worktrees (Windows, `.claude/worktrees`, WSL), the five Aug-Sep stashes and about 19 GB of WSL test copies removed (WSL home keeps `~/cr6-fe` and `~/qa-venv`). Tags untouched. Full backup of every ref and stash from before: `D:\git-backups\2026-12-21\`. Rule: `AGENTS.md` "Branches and environments". The VM checkout stays on its local `leapswitch-redesign` at the deployed tag; each deploy fetches a tag from the trunk (never `git pull` there).
- **Tag history and meaning:** `Docs/Operations-and-Deployment.md` section 11.
- **Test state (recorded for `qa-fixes-rc2`; for the tag on staging see `Docs/orchestration/2026-12-28-qa-round4-report.md`):** backend 7,161 passed (+2,055 on the final fixes), Postgres-only 117 of 117, front end 10,378 tests, types and lint clean, both bundles build.
  Known gaps: five front-end contract tests fail on a clean checkout (test-only); CI does not run the Postgres-only tests. `Docs/Testing-Strategy.md`.

## 4. What is deployed where

| Environment | State |
|---|---|
| Staging (LeapSwitch VM `unifolio-staging-1`, `ls-redesign.unifolio.in`, `ls-staging-api.unifolio.in`, `admin.unifolio.in`) | `lt-sips-rr-rc1`, Alembic 0104 (read on the VM, 29 Dec 2026). Before it `amc-all-rc1`, `qa3-rc1`, `nov-amc-rc1` and `qa-fixes-rc2`. As recorded on 22 Dec: health 200 on API, app and admin; no tracebacks. First admin Owner exists. Flags `gold` and `real_estate` ON; `explore.score_visible` and the five `explore.rank_visible.*` TRUE; Vault consent and asset consent published. |
| Old link `ls-staging.unifolio.in` | Returns 404 (owner decision) |
| Earlier AWS staging | Historical; state of leftover resources unverified |
| Production | Not built |

Latest records: guide `Docs/orchestration/2026-12-26-staging-deploy-guide-lt-sips-rr.md`, QA `2026-12-28-qa-round4-report.md`. Earlier: guide `2026-12-17-staging-deploy-guide-qa-round2.md`; record `2026-12-17-staging-deploy-record-qa-fixes.md`;
QA `2026-12-17-qa-round2-report.md`, `2026-12-18-qa-round3-report.md`. A deploy record for `qa-fixes-rc2` itself is **not in the repo** (the QA round 3 report quotes the manager's result).

## 5. Open items (owner, manager, engineering)

**Owner**
1. Run the QA round 3 manual list M-01 to M-23 (`Docs/orchestration/2026-12-18-qa-round3-report.md`, Part B). The PDF export no longer blocks it: a whole-family Analytics export finished on staging on 28 Dec (`status=ready`, 28 s, 3.2 MB). Its "At a glance" page overlaps (QA round 4, M2a). The Tax report (M-03) has no recorded pass.
2. Decide old estimated Chain gold costs: leave or recompute once (M-20, F3).
3. Answers waiting: 12 CA and 10 owner questions (`2026-12-16-questions-for-owner-and-ca.md`); publish the Explore fit consent text; protect the secrets file (`2026-12-16-secrets-protection-step-by-step.md`).
4. Confirm the fate of the fund-manager monthly import (outcome of the 10 Nov run and later) and the long-term access decision.

**Engineering (next release)**
5. Expense-ratio pull: AMFI answers 429 to the VM; fetch one page at a time with a pause and retry; then rebuild Scorer rankings (D3).
6. Fix the five front-end contract tests and the home fixtures; make CI run the Postgres-only tests.
7. Chain gold month line (F4) and Parag Parikh rank display (F6) to be confirmed in manual QA.
8. Holdings-history backfill: dry runs done for 52 houses; no committed run. Results: `Docs/orchestration/2026-12-16-holdings-backfill-dry-run-results.md`.
9. Items listed in `DEFERRED_FEATURES.md` section A.

**Found 21 Dec, fixed in `qa3-rc1` and on staging (checked on the VM 29 Dec, read-only)**
- Analytics "Export PDF" timing out on `analytics-scores`: **fixed**. The 28 Dec family export finished with no section left pending. The web-font stylesheet (`/css2`) is still blocked in each export; it does not stop the PDF.
- Explore "Fund at a glance" failing with `x must belong to the peer set`: **fixed** (`a5954e80`). No such error in the last 7 days of back-end logs. Funds without a stored expense ratio now lose only the placement, not the whole card.
- Lifetime return of -17.9%: **fix deployed** (the three workers' caches now share a data version). The three read-only checks gave about +9.3% a year for account `e1e8c6ed`. **Not yet recorded:** the owner reloading Performance several times and seeing the same number each time.

**Manager**
10. Confirm the 06:45 IST Explore metrics run and the 07:00 gold run on `qa-fixes-rc2`; SBI Liquid holdings (no November disclosure loaded); gold 24K rate gaps (25 dates listed in the 17 Dec record); two skipped RBI notices.
11. Disk: 9.1 GB free on 29 Dec (29 GB disk, 68% used). A back-end deploy needs about 10 GB free, so free space or ask LeapSwitch for a larger volume before the next one.

## 6. Where to look

| I need | Read |
|---|---|
| Documentation index | `Docs/README.md` |
| How the system is hosted, deployed, backed up | `Docs/Operations-and-Deployment.md`, `deploy/leapswitch/README.md` |
| How it is tested | `Docs/Testing-Strategy.md` |
| What is not built | `DEFERRED_FEATURES.md` |
| Why a decision was taken | `decisions.md`, `Docs/PRDs/ADR-Technical-Stack-Decisions.md` |
| Everything that is left, as of 16 Dec | `Docs/orchestration/2026-12-15-everything-left.md` (updated 16 Dec) |
| The history of one area | `log.md`, `backend.md`, `database.md`, `Docs/orchestration/` dated records |
| Orchestration handoffs (how work was split across agents) | `Docs/orchestration/delegation-log.md`, `2026-12-08-explore-orchestrator-handoff-7.md` (latest numbered handoff) |

## 7. Working rules that still apply

Money is `Decimal`. Test first. When a document conflicts with the code or another document, stop and say so (`CLAUDE.md`).
Staging work: SSH by host name from WSL, one command at a time, never delete `/opt/unifolio`, no `clean-db.sh`, `restore.sh` or `rollback.sh` without the owner's yes.
Small docs or script fixes go straight to `leapswitch-redesign`; releases go through tags and a deploy guide.
