# Fix packet a3-fix1: make your run-1 work pass the checks

**Worker:** Antigravity (frontend only). **Folder:** `C:SERSDELLG-Q-A3`. **Branch:** `batch/q-a3-mf-pages-ui` (reuse the folder; your run-1 files are committed). Rules as in the run-1 packet.
Claude ran the checks you could not. The results are in `qa-check/test.log` and `qa-check/types.log` inside your folder (read them with your file tools; they are not part of the repo). Fix only what fails below. Run no shell commands. Do not touch `backend/**`, and never edit an existing guard test to make it pass: fix your code or your own new test.

**Fixtures:** the contract fixtures are now inside the front end at `frontend/src/test/fixtures/qa-fixes/` (the check mirror only contains `frontend/`, so imports from `Docs/` fail). Import them as `@/test/fixtures/qa-fixes/<file>.json`.

## Failures to fix
1. `SellStep.test.tsx` "03/1 shows FIFO lots..." fails: your button has `data-effect="calculate"`, which is not in the allowed list the guard test enumerates (`select`, `open`, `navigate`, ...). Open that guard test, choose a value from its list that fits, and use it. Do not edit the guard.
2. `useWhatIf.test.tsx` "clears a completed comparison during recalculation and after clearing the sale" (existing, must pass unchanged) now fails. Keep the old rule: once a recalculation has started, the completed comparison is cleared. Implement MF-1 differently: while the user is **typing** and the 600 ms debounce has not fired, leave the current result untouched (no loading flash); Enter or the button runs immediately; typing `1`, `12`, `125` issues one request after the pause. Rewrite your own test `previous_result_stays_while_loading` as `result_stays_while_typing_before_debounce_fires`, and fix its `resolveNext is not a function` error (a bug in the test's deferred helper).

## Decisions on the disagreements you reported (final)
3. **A3-1 wiring:** you may edit `frontend/src/features/mutual-funds/whatif/WhatIfPage.tsx`. It must keep `SellStep` mounted while the status is loading (the flashing section is exactly this unmount), and wire `useWhatIf.runNow` to `SellStep`'s `onCalculate`. Change the amount label to `Amount to sell` as the mockup shows (update `WHAT_IF_COPY.amount` only if no existing test pins the old word; otherwise report).
4. **A3-2:** you may update `JournalPage.worthNoting.test.tsx` "hides the strip on the first visit": the requirement is reversed (suggestions show on first visit), so change that assertion to match and keep its name's intent in a new name.
5. **A3-4:** you may create `frontend/src/shell/routes/profile-documents.route.tsx` and `paths.profileDocuments`, and register the Documents tab so it opens inside Profile (not Vault), following how the other profile routes are registered. Keep the direct `/vault/...` fetches only if `guards.test.ts` requires them; otherwise use the existing Vault hooks.
