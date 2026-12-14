# Explore orchestrator handoff 6 (8 Dec 2026, late) — to the other account

Read this, then handoff 5, decisions.md (items 1-17), and Docs/orchestration/2026-12-08-explore-final-opus-review-briefs.md.

## 1. State
- batch/x4 at 5e66e920 (lane C:\Users\Dell\lanes\unifolio-explore-x4) holds the whole Explore build. Merged today: X3-RT3, X3-9b compare rows, fix-fe (G1 CLEAR), fix-be (migration 0083, ledger row added), integration passes 1 and 2, methodology gated on score switch, VariantRows, watchlist "Compare selected", H4-17 glance tiles (Codex backend + Antigravity), H4-18 growth chart and returns table (Codex backend + Antigravity).
- Integration gates X1-X4 static checks PASS on 35a86645 (306 backend gate tests, 294 FE gate tests, tsc clean, no float, no hard-coded strings/colours, flags default off, 10 routes, 9 tabs ready).
- Explore FE suite on 5e66e920: 1304 passed, **1 failing**: src/features/explore/components/ScenarioTable.test.tsx "mounts scenarios as the first card of the Performance panel". Stale: H4-18 mount test M2 (owner decision 14, mockup S14) puts Growth then Returns above ScenarioTable. Fix the old test to expect ScenarioTable after ReturnsTable; this is the first thing to do.
- Backend for H4-17/H4-18 passed in their lanes (111 and 88). Not yet run on x4 after merge: tests/services/explore/test_glance.py test_growth.py test_returns_table.py test_overview.py, tests/api/test_explore_growth.py test_explore_overview.py test_real_app_router_wiring.py — run them once.
- No migrations beyond 0083. Next Alembic number 0084.

## 2. Do next, in order
1. Fix the ScenarioTable stale test; run the affected backend tests above; commit on batch/x4.
2. Tag explore-rc on batch/x4 (git tag explore-rc).
3. Final Opus review (owner decision 16): launch R1-R4 from the briefs file in parallel (Opus, background, read-only). Update the status note: H4-17/H4-18 are now merged, include them in scope.
4. Triage per the briefs' section: verify each finding by reading code; CONFIRMED -> Codex handoffs (backend, front end) or Sonnet fixers, red test first; NOT A BUG / OWNER DECISION -> list for the owner.
5. After fixes: ONE full backend run and ONE full front-end run (decision 17), then re-tag explore-rc.
6. Owner reads the final methodology text (backend/app/content/explore_score_methodology.md) once.
7. Only when the owner asks: staging guide + final commit + copy-paste prompt for the manager's Claude. Include: Postgres-only tests (test_x4_valuation_tables_pg.py, test_explore_watchlist_pg.py, test_metrics_job_pg.py, test_x1_nav_topup_pg.py, J2 + trigram); migrations 0081-0083 before code; search-column backfill; X1-8 gap repair then explore.gap_repair_done; J1/J2/J4 and valuation-monthly crontab lines; J2 timing/memory, category page <300 ms, cold fund page, held-set timing; P/E backfill dry run, 36-month holdings backfill, 30-name sample, private-window checks; npm run build; hand spot-checks (X1 ten-household overlap, X2 20-fund + seven-group mapping). Bastion start/stop and terminal labels per memory rules.

## 3. Carry-overs (not bugs, keep listed)
- ScoreCard: malformed change value shows "unchanged" (should render nothing). Low.
- Stock-name links render "Coming soon" until explore-stock route is live; verify on x4.
- Watchlist star not in search rows (listbox options cannot hold a second control).
- OverlapChip has no integration mount in its packet (X1-19).
- 3 oxlint only-export-components warnings (RowLimitedData, MonthPicker, SearchGroups).
- Growth chart: no category line (no stored series; legend says "Not available yet.").
- Handoff 4 section 4 and handoff 5 carry-overs still apply.

## 4. Lanes and rules
- Lanes C:\Users\Dell\lanes\unifolio-explore-*, clones C:\Users\Dell\ag-explore-*: never discard uncommitted work. h4-17/h4-18 lanes and ag clones are fully committed and merged.
- Same standing rules as handoff 5 section 6 (git.exe retry wrapper, one pytest at a time, affected tests only, Sonnet subagents in background, Opus only for the final review, commits end with Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>, never commit the owner's untracked workbooks/PDFs, grep conflict markers before committing merges).
- Docs flow: write in wt/docs (leapswitch-redesign), push; copy to lanes/unifolio-explore-candidate and merge into batch/x4 when code needs them.
