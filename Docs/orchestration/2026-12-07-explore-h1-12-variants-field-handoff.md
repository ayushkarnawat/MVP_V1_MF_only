# Handoff: explore-h1-12-variants-field (H1-12: list a fund's variants on the fund page summary; backend)
**Status:** OPEN (7 Dec 2026, round 5). **Parent:** needed by Antigravity card X1-20 (`Docs/orchestration/2026-12-07-explore-x1-20-variants-packet.md`), added after the card was drafted: no endpoint listed a fund's sibling variants. Program rules `Docs/orchestration/2026-12-07-explore-common-rules.md` (read all of it, including the status words and "small deviations are yours to decide").
**Work in:** `C:\Users\Dell\lanes\unifolio-explore-x1-variants` (new worktree, branch `batch/x1-variants`, cut from `batch/x1`). Never in the main checkout.
**Worker:** Codex. **Reviewer and committer:** Claude.
**Read first, in order:** `Docs/orchestration/ui-common-rules-codex.md`, `Docs/orchestration/wave-common-rules.md`, the Explore common rules, then `backend/app/services/fund_page/summary.py` (the not-held branch and the held branch), `backend/app/services/explore/normalise.py` and `held.py`, and the golden `backend/tests/golden/fund_page/summary_not_held.json`.

## Your task queue
One task: add a `variants` list to the fund page summary payload (both the held and the not-held branch).

## Decisions already made (so you do not stop to ask)
- Shape, one entry per live scheme that shares the fund's `family_key` (including the fund itself): `{ "scheme_id": str, "plan": "direct" | "regular", "option": "growth" | "idcw_payout" | "idcw_reinvest" | "bonus" | "other", "held": bool }`, ordered Direct before Regular, then Growth first, then by `scheme_id` for a stable order. Map `option` from the stored `option_kind` column (X1-1); a null becomes `"other"`. `plan` from the stored plan type.
- `held` uses `held_by` / `held_scheme_ids` (`app/services/explore/held.py`) for the viewing household, one query for the whole family (never one per variant). Not-held branch: all `false`, no member names.
- A fund with a null `family_key`: `variants` has just the fund itself.
- Only live schemes (`is_live` rule the search uses; reuse its filter). Read-only: no insert, no commit.
- **Both goldens change** (`summary_not_held.json` and the held summary golden, if one exists; find it under `backend/tests/golden/`). Update them with hand-computed literals for an invented family of four variants plus one fund with no family. State under "For Claude to run:" which front-end fixture copies must be re-copied byte for byte (the individual-fund fixtures folder); Claude does that, you do not touch `frontend/`.
- The summary response model and the front end's guard: add the field to the response model; do not make it required in a way that breaks the existing portfolio fund page (the front end ignores unknown fields).
- Tests: `test_variants_lists_family_in_order`, `test_variants_held_flag_per_variant`, `test_variants_none_when_no_family_key`, `test_variants_exclude_inactive`, `test_not_held_variants_carry_no_member_names`, plus the updated golden test. The existing summary tests stay green.

## Report
End with the CODEX REPORT block (status words DONE / PARTIAL / BLOCKED; "For Claude to run:"; "Decisions"; Postgres-only tests for the ledger; drift found). A missing document or a wrong path is yours to work around and report, not a reason to stop.
