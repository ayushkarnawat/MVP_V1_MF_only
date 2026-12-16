# Fix packet a1-fix1: make your run-1 work pass the checks

**Worker:** Antigravity (frontend only). **Folder:** `C:SERSDELLG-Q-A1`. **Branch:** `batch/q-a1-scorer-ui` (reuse the folder; your run-1 files are committed). Rules as in the run-1 packet.
Claude ran the checks you could not. The results are in `qa-check/test.log` and `qa-check/types.log` inside your folder (read them with your file tools; they are not part of the repo). Fix only what fails below. Run no shell commands. Do not touch `backend/**`, and never edit an existing guard test to make it pass: fix your code or your own new test.

**Fixtures:** the contract fixtures are now inside the front end at `frontend/src/test/fixtures/qa-fixes/` (the check mirror only contains `frontend/`, so imports from `Docs/` fail). Import them as `@/test/fixtures/qa-fixes/<file>.json`.

## Failures to fix
1. `ScoreCard.qf.test.tsx` fails to load because it imports the fixtures from `Docs/`: use the new fixture path above.
2. Type errors in `ScoreCard.tsx` (see `types.log`): `state` and `reason` do not exist on the `ContractAScoreCard | FundScore` union. Narrow with a small type guard (live payload has `bars`, the contract shape has `parts`) instead of reading the fields directly. Also fix the two errors in `ScoreCard.qf.test.tsx` (the cast at line ~100 and indexing the copy object with `NotScoredReason` at line ~108): type the copy maps as `Record<NotScoredReason, string>`.
3. Existing test `ScoreCard.test.tsx` "omits the rank when score_as_of is missing" now fails because the rank line renders without a date. The mockup does not change that rule: keep the old behaviour (render the rank line only when `score_as_of` is present).
After fixing, list in your report anything else in `types.log` you could not resolve.
