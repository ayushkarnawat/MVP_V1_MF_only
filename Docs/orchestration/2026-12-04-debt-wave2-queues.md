# Debt wave 2: next task per Codex (4 Dec 2026, after P0 Task 6 committed `36194f9f`)
Rules: the Codex's own handoff, `2026-12-04-debt-common-rules.md`, `wave-common-rules.md`. P0 Tasks 1 to 6 are merged into the lanes of P1-be-a, P1-be-b, P2-be and P3-be (and P4-be via P1-be-a). No commits by Codex; Claude runs the gate. One CODEX REPORT after each task.

| Codex | Lane (branch) | Queue, in order |
|---|---|---|
| Codex-1 | `unifolio-debt-p0-be` | P0 Task 6b (guard the X-Ray and Mix seams), Task 7 (arbitrage by class, own slice), Task 8 (Holdings row fields), Task 11 (before and after report) |
| Codex-2 | `unifolio-debt-p2-be` | P2 Tasks 2, 3, 4, 5, 6, 7 (profile builder, kind switch and bond top 10, allocations and reason states, not-scored reason, look-through block, weighting). Also carry the provisional fields the front end now expects: `debt_profile.debt_type {key,label}` (Task 2), `by_maturity` and `credit_funds` per fund on the debt look-through (Task 6). |
| Codex-5 | `unifolio-debt-p3-be` | P3 Task 6 (peer median), then Task 9 (overrides and class log), then Task 10 (Admin back end), then Task 4 and Task 7 |
| Codex-6 | `unifolio-debt-p5-be-a` | P5 Task 2 (side-pocket split): finish it; its earlier block was cross-folio replay and parent-scheme matching: if it is still blocked, report the exact interface you need |
| Codex-7 | `unifolio-debt-p5-be-b` | P5 Task 4 (closed holdings and not-counted list); `segregation_info` stays stubbed behind the plan's interface until Claude wires it |
| Codex-8 | `unifolio-debt-p4-be` | P4 Task 3 (hypothetical engine integration), then Task 4 (parity and `rate_pp`). P0 and P1 (with duration and rating) are merged into your lane. Nothing is shown until the owner approves the Admin rows; the flag stays off. |
| Codex-4 | `unifolio-debt-p5-rt` (new, from `mf-rc2` plus P0 aux) | P5 Task 8 (front end foundation and red tests), written from the response shapes in P5 Task 4 and the packet-facing tests listed in the plan; types, copy, fixtures, red tests only; list any shape you had to assume under "Backend asks" |
