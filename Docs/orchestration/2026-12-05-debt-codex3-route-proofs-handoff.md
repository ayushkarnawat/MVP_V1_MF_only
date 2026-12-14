# Handoff: debt-codex3-route-proofs (Codex-3: two real-route proofs the wiring audit found missing)
**Status:** OPEN (5 Dec 2026), start after your P5 re-review is delivered. **Parent:** wiring audit of 5 Dec (P4 Task 9 step 4, P5 Task 11 step 2). Rules: `2026-12-04-debt-common-rules.md`, `wave-common-rules.md`, `ui-common-rules-codex.md`.
**Lane:** `batch/debt-tbill` · **Folder:** `C:\Users\Dell\lanes\unifolio-debt-tbill` (Claude fast-forwards it to the candidate tip first). **Worker:** Codex-3. **Committer:** Claude.

## Build (tests only; change app code only if a test proves a real bug, and say so)
1. **TDS reaches the XIRR route.** `backend/tests/api/debt_fixture.py` has no TDS rows, and no test under `tests/api` shows a TDS row changing an XIRR the route returns (the P5 change adds TDS to the dividend payout so returns use the gross amount). Add one TDS transaction to the debt fixture household on a dividend of a debt fund (invented numbers, same style as the existing rows), and a route test `tests/api/test_tds_xirr_route.py`: the XIRR (holdings dashboard or Home, whichever route the service test `tests/services/dashboard/test_tds_returns.py` already mirrors) with the TDS row differs from the same route without it, and equals the service-level figure. Do not change any other fixture row; report which wire samples change (Claude regenerates).
2. **`scenario.*` settings through the real Admin POST.** `tests/api/` test that a `POST /admin/api/settings` proposal with a `scenario.<id>.rate_change_pp` key (and one `scenario.<id>.spread_pp.<bucket>` key) is accepted, approved by a second admin (maker and checker, as the existing settings route tests do), and then read back by the scenario result route. Reuse the existing admin settings test helpers.
3. You cannot run TestClient or async tests: write them, run what you can, list the commands Claude must run.

## Report
CODEX REPORT block: files, tests, commands for Claude, DRIFT, questions. No commits.

## Paste-ready prompt
```
You are Codex-3 on the Unifolio debt program. Work only in C:\Users\Dell\lanes\unifolio-debt-tbill on branch batch/debt-tbill. Read, in order: Docs/orchestration/ui-common-rules-codex.md, Docs/orchestration/wave-common-rules.md, Docs/orchestration/2026-12-04-debt-common-rules.md, then your task Docs/orchestration/2026-12-05-debt-codex3-route-proofs-handoff.md. Do only that task. No commits. Finish with the CODEX REPORT block.
```
