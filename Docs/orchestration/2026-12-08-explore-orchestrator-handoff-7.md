# Explore orchestrator handoff 7 (8 Dec 2026, late): finish line

Read after handoff 6. The owner asked for the staging guide and the manager prompt to be finished in this usage window. State:

- `explore-rc` tag exists at `668d81c8` on `batch/x4` (first cut, before the Opus fixes). The final tag must be re-cut after the fixes below merge.
- The final Opus review ran (R1 to R4); triage and the eight owner decisions (all recommendations accepted) are in `Docs/orchestration/2026-12-08-explore-opus-review-triage.md` and `decisions.md` item 18.
- Three Sonnet fixers work in lanes (each commits on its own branch): `C:\Users\Dell\lanes\unifolio-explore-fixbe2` (`batch/fix-be2`: backend items 1 to 8), `...-fixfe-a` (`batch/fix-fe-a`), `...-fixfe-b` (`batch/fix-fe-b`). Check `git log --oneline batch/x4..<branch>` for each; if a branch has no commit, the fixer did not finish: read its uncommitted diff (`git status`) before deciding.
- The staging guide draft is `Docs/orchestration/2026-12-08-staging-deploy-guide-explore.md` (written by a Sonnet agent; 16 `CHECK:` items and 7 `TO BE FILLED` markers; ends with the manager prompt block).

## Do next
1. Merge the three fix branches into `batch/x4` (`--no-ff`, grep for conflict markers before committing; FE-A and FE-B both touch FundFactsBand/ExploreFundPage/CompareTray areas, expect small conflicts). Never commit a merge in a loop.
2. ONE full backend run (`cd backend; python -m pytest -p no:cacheprovider -q`, background, long) and ONE full front-end run (`wave-fe-check.sh ex-x4 test`, background). Known: the `dataDates.test.ts` "as of" scan fails on `exploreCopy.ts`: add `features/explore/exploreCopy.ts` and `exploreCopy.test.ts` to `SCAN_ALLOWLIST` with a comment (mockup wording approved by the owner) unless the owner says otherwise. Known Postgres-only failures stay for the manager.
3. Re-cut the tag: `git tag -f explore-rc` on the final `batch/x4` commit, push (`git push -f origin explore-rc`), and fill the guide's `TO BE FILLED` markers (commit hash, full-run counts, review outcome, fixes). Resolve the guide's CHECK items you can from the repo; leave the rest as manager checks.
4. Commit the guide and push; give the owner the manager prompt (the guide's last section) as one copy-paste block, and ask the owner to read the methodology text once (`backend/app/content/explore_score_methodology.md`).
5. Update the delegation log.
