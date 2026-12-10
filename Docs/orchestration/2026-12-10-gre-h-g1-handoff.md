# Handoff: gre-h-g1 (H-G1: gold rate engine)
**Status:** OPEN (10 Dec 2026, round 1). **Parent plan:** `Docs/superpowers/plans/2026-12-10-gold-real-estate-backend-plan.md` Task H-G1; program rules `Docs/orchestration/2026-12-10-gre-common-rules.md`; lane board `Docs/orchestration/2026-12-10-gre-lane-board.md`.
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-g1` (new worktree, branch `batch/gre-g1`, cut from `batch/gre`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude (orchestrator).
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, `Docs/orchestration/2026-12-10-gre-common-rules.md` (last bullets: no skills, no sandbox git, decide and report), the plan task named above, then spec sections 3, 4.2a, 4.2b, 4.3, 10, 12.B.1, 12.B.2, 12.B.8, 12.F.8 of `Docs/gold-real-estate/specs/2026-11-23-gold-real-estate-data-model-and-engines.md` (section 12 wins).

## Your task queue
Task H-G1 only (all its steps and tests as written in the plan).

## What the plan leaves to you (decisions made here)
- Files you own: `backend/app/models/metals.py` (`MetalRate`, `MetalRateAnchor`, `GoldEtfBacking`, `MetalRateCalibration`; **not** `SgbSeries` or `SchemeCorporateAction`, which later lanes add to the same file), `backend/app/services/metals/{__init__,provider,anchors,calibration,quality,rate_engine}.py`, migration `XXXX_gre_metals.py`, tests under `backend/tests/services/metals/`.
- Threshold values come from settings with these defaults (H-F2 adds the keys in parallel; until it merges read them through a small `MetalsConfig` dataclass in `quality.py` that takes a `get_setting` callable, defaults in code): `gold.min_clean_etfs=3`, `gold.unit_break_factor=3`, `gold.median_outlier_pct=3`, `gold.spread_alert_pct=0.30`, `gold.anchor_warn_days=45`, `gold.anchor_low_confidence_days=60`, `gold.anchor_stop_days=120`, purity factors 0.916 / 0.750 / 0.585.
- Parser: `anchors.parse_notice(html)` works on saved RBI HTML strings only (no network in tests). Put 4 saved notice fixtures under `backend/tests/fixtures/gre/rbi_notices/` (a 3-day window, a 5-day weekly window, a notice with two prices on one due date, and a notice with changed wording that must raise `NoticeFormatError`). Use the real RBI wording you find in `Docs/gold-real-estate/research/2026-12-10-spike-0c-v2-verification.md` and `research/data/`; if no real HTML is saved there, write minimal synthetic HTML that follows the described wording and say so in the report. Do not fetch from the network.
- Discovery of notice URLs reuses `backend/app/services/analytics/rbi_release_discovery.py` (read it; do not copy it). The loader job itself is H-G2; here only parsing, storage functions and the engine.
- `daily_rate(db, on, purity="24k")` reads NAVs from `nav_history` for gold ETF schemes. An ETF is "eligible" if its scheme is flagged as a gold ETF: find how Gold ETF schemes are identified in the schema (category name containing "Gold ETF" or the `schemes` category column); put the selection in one function `eligible_etf_scheme_ids(db) -> list[UUID]` with its own test and report how you identified them.
- Opus gate 2 reviews this lane; every Review Focus item 2 case needs a named test.

## Report
End with the CODEX REPORT block from `wave-common-rules.md`: files changed, tests written and run (or BLOCKED with the one-line error), `For Claude to run:` (Postgres-only and TestClient tests), `Decisions`, open questions, drift found. Do not commit; Claude reviews and merges.
