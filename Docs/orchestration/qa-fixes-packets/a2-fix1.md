# Fix packet a2-fix1: make your run-1 work pass the checks

**Worker:** Antigravity (frontend only). **Folder:** `C:SERSDELLG-Q-A2`. **Branch:** `batch/q-a2-home-gold-ui` (reuse the folder; your run-1 files are committed). Rules as in the run-1 packet.
Claude ran the checks you could not. The results are in `qa-check/test.log` and `qa-check/types.log` inside your folder (read them with your file tools; they are not part of the repo). Fix only what fails below. Run no shell commands. Do not touch `backend/**`, and never edit an existing guard test to make it pass: fix your code or your own new test.

**Fixtures:** the contract fixtures are now inside the front end at `frontend/src/test/fixtures/qa-fixes/` (the check mirror only contains `frontend/`, so imports from `Docs/` fail). Import them as `@/test/fixtures/qa-fixes/<file>.json`.

## Failures to fix
1. `HomeWealthA2.test.tsx` imports `contract-b-wealth.json?raw` from `Docs/`: use the new fixture path (a normal JSON import is fine; `?raw` is not needed).
2. Existing test `DataSourcesPage.test.tsx` (W8) fails with "Found multiple elements with the text: PIN directory": your new first-column label repeats the source name. Change the first-column label wording so it differs from the source name (for example the kind of data it supplies); do not edit the existing test.
