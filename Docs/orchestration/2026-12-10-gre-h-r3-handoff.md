# Handoff: gre-h-r3 (H-R3: property services, with carry-forward fixes)
**Status:** OPEN (round 3). **Plan:** backend plan, "Task H-R3: Property services" (tests listed there); rules `2026-12-10-gre-common-rules.md`; lane board "Carry-forward items" (read the H-R3 bullet); spec section 12 wins.
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-r2`, branch `batch/gre-h-r3` (cut from `batch/gre` after H-R5b is merged). Worker: Codex. No shell, no git.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan section, `backend/app/services/real_estate/` (H-R1, H-R2, H-R5), `backend/app/services/assets/` (H-F3).
## Task queue
That task, tests first. Plus these carry-forwards, each with a test:
1. NHB label "NHB RESIDEX City · Mon YYYY" names the quarter the estimate date falls in (16 May to 30 Jun 2025 reads Jun 2025, not Sep 2025).
2. Link ratio read from `app_settings` key `re.nhb_link_ratio_by2018_to_by2024` (add it to `KNOWN_SETTING_KEYS` if absent, with the current value as default).
3. `_latest` in the price-index code must respect `on`; show the `revised` flag in `ValueView`.
4. Loader stores the full city payload once per city and vintage, not on every quarter row; `main()` passes `expected_quarter`.
5. `duplicates.find` (moved here from H-R1): same PIN, type and price within 10 percent across two members.
6. Rented-yield eligibility and rent month-end rule are already fixed in H-R5b: reuse, do not re-implement.
## What the plan leaves to you
Decide and report. If a loader change needs a migration, name it `XXXX_gre_<what>.py` (Claude numbers it). `Decimal` only. Report line: CODEX REPORT: H-R3.
