# Fix packet a4-fix1: make your run-1 work pass the checks

**Worker:** Antigravity (frontend only). **Folder:** `C:SERSDELLG-Q-A4`. **Branch:** `batch/q-a4-nav-explore-ui` (reuse the folder; your run-1 files are committed). Rules as in the run-1 packet.
Claude ran the checks you could not. The results are in `qa-check/test.log` and `qa-check/types.log` inside your folder (read them with your file tools; they are not part of the repo). Fix only what fails below. Run no shell commands. Do not touch `backend/**`, and never edit an existing guard test to make it pass: fix your code or your own new test.

**Fixtures:** the contract fixtures are now inside the front end at `frontend/src/test/fixtures/qa-fixes/` (the check mirror only contains `frontend/`, so imports from `Docs/` fail). Import them as `@/test/fixtures/qa-fixes/<file>.json`.

## Failures to fix
1. `noPermanentNewBadges.test.ts` has syntax errors (JSX or a regex inside a `.ts` file; see `types.log`). Rename it to `.test.tsx` or rewrite without JSX, keeping the scan logic (it must fail if a badge component is used without a `newUntil` prop).
2. `ImportProvider.test.tsx`, three tests "opens ... as an overlay without changing the route" fail with `SyntaxError: Unexpected token 'a', "a" is not valid JSON`. Something now `JSON.parse`s a plain string (check where the overlay or scope state is read from storage or route state, and what the tests set). Fix the provider or your test so the overlay opens and the route stays unchanged; do not weaken the assertion.
