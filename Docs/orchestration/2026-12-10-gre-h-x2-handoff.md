# Handoff: gre-h-x2 (H-X2: consent and sources support)
**Status:** OPEN (round 3). **Plan:** backend plan, "Task H-X2: Consent and sources support" (tests listed there); rules `2026-12-10-gre-common-rules.md`; spec 12.E.1, 12.E.2, section 10 (section 12 wins).
**Work in:** `C:\Users\Dell\lanes\unifolio-gre-f2`, branch `batch/gre-h-x2` (cut from `batch/gre`). Worker: Codex. No shell, no git.
**Read first:** `ui-common-rules-codex.md`, `wave-common-rules.md`, the common rules, the plan section, and what H-F2 built (settings, flags, `ConsentPurpose.ASSET_TRACKING`, `get_asset_user`, source_watch hosts) plus the existing consent and `privacy.delete_for_user` code.
## Task queue
That one task, tests first. API endpoint tests: write them, do not run them (Claude runs TestClient). Withdrawal deletes asset tables only and keeps the account. Consent text comes from the admin-published version (reuse the existing mechanism; do not hard-code copy). Report line: CODEX REPORT: H-X2.
